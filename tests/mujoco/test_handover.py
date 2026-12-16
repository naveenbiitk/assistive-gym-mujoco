"""assistive_mujoco.handover: the SMPL-shaped human and the handover search. No SMPL data: the body here is
made of boxes around a made-up skeleton."""
import dataclasses
import json
import os
import pickle
import sys
import types

import mujoco
import numpy as np
import pytest
import scipy.sparse
from scipy.spatial.transform import Rotation

from conftest import REPO

from assistive_mujoco.core.transforms import multiply_transforms
from assistive_mujoco.handover import smpl
from assistive_mujoco.handover.cmaes import CMAES, minimise
from assistive_mujoco.handover.costs import NEW_OVERLAP, OBJECTS, ArmEvaluator
from assistive_mujoco.handover.optimize import Case, build_scene, optimize, run_batch, save
from assistive_mujoco.handover.robot import REACHED, StretchPlacer
from assistive_mujoco.handover.scene import OPPOSITE, SIDES, HandoverScene
from assistive_mujoco.handover.smpl import JOINTS, PARENTS, BodyShape, SmplPose
from assistive_mujoco.handover.smpl_human import LIMITS_DEG, joint_angles, part_vertices, smpl_human_spec

# (joint, offset from the parent) of the left side and the middle; the right side mirrors it
OFFSETS = {'left_hip': (.09, -.08, 0), 'left_knee': (.02, -.38, 0), 'left_ankle': (0, -.4, 0), 'left_foot': (.02, -.06, .12),
           'spine1': (0, .11, 0), 'spine2': (0, .13, 0), 'spine3': (0, .06, 0), 'neck': (0, .21, 0), 'head': (0, .09, .03),
           'left_collar': (.08, .11, 0), 'left_shoulder': (.11, .04, 0), 'left_elbow': (.26, 0, 0), 'left_wrist': (.25, 0, 0),
           'left_hand': (.08, 0, 0)}


def synthetic_shape() -> BodyShape:
    joints = np.zeros((24, 3))
    for i, name in enumerate(JOINTS[1:], 1):
        off = np.array(OFFSETS[name.replace('right', 'left')]) * ([-1, 1, 1] if name.startswith('right') else [1, 1, 1])
        joints[i] = joints[PARENTS[i]] + off
    vertices, part = [], []
    corners = np.array([[x, y, z] for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)], dtype=float)
    for i in range(24):
        child = next((c for c in range(24) if PARENTS[c] == i), None)
        end = joints[child] if child is not None else joints[i] + 0.6 * (joints[i] - joints[PARENTS[i]])
        half = np.abs(end - joints[i]) / 2 + (0.015 if 'hand' in JOINTS[i] or 'wrist' in JOINTS[i] else 0.035)
        vertices.append((joints[i] + end) / 2 + corners * half)
        part += [i] * 8
    return BodyShape(joints, np.concatenate(vertices), np.array(part))


SUPINE = SmplPose(np.zeros((23, 3)), np.zeros(3), np.zeros(10))


def arms_down(global_orient=(0, 0, 0), **joints) -> SmplPose:
    body = np.zeros((23, 3))
    for side, sign in (('left', -1), ('right', 1)):
        body[JOINTS.index(side + '_collar') - 1, 2] = np.deg2rad(20 * sign)
        body[JOINTS.index(side + '_shoulder') - 1, 2] = np.deg2rad(50 * sign)
    for name, rotvec in joints.items():
        body[JOINTS.index(name) - 1] = rotvec
    return SmplPose(body, np.array(global_orient, dtype=float), np.zeros(10))


@pytest.fixture(scope='module')
def shape():
    return synthetic_shape()


@pytest.fixture
def lying(shape):
    return HandoverScene.smpl(shape, arms_down())


# ------------------------------------------------------------------ files
def model_arrays(n=240):
    rng = np.random.default_rng(0)
    weights = rng.random((n, 24))
    reg = rng.random((24, n)) * (rng.random((24, n)) > 0.8)
    parents = np.array(PARENTS)
    parents[0] = 2 ** 32 - 1     # as in the released files
    return dict(v_template=rng.random((n, 3)), shapedirs=rng.random((n, 3, 10)), J_regressor=reg, weights=weights,
                kintree_table=np.stack([parents, np.arange(24)]).astype(np.int64))


def test_model_from_npz_and_from_a_chumpy_pickle(tmp_path, monkeypatch):
    arrays = model_arrays()
    np.savez(tmp_path / 'm.npz', **arrays)
    # what the released pickles hold: chumpy arrays and a sparse regressor of scipy's old module
    ch, csc = types.ModuleType('chumpy.ch'), types.ModuleType('scipy.sparse.csc')
    ch.Ch = type('Ch', (), {'__module__': 'chumpy.ch'})
    csc.csc_matrix = type('csc_matrix', (), {'__module__': 'scipy.sparse.csc'})
    monkeypatch.setitem(sys.modules, 'chumpy', types.ModuleType('chumpy'))
    monkeypatch.setitem(sys.modules, 'chumpy.ch', ch)
    monkeypatch.setitem(sys.modules, 'scipy.sparse.csc', csc)
    old = dict(arrays)
    old['shapedirs'] = ch.Ch()
    old['shapedirs'].x = arrays['shapedirs']
    real = scipy.sparse.csc_matrix(arrays['J_regressor'])
    old['J_regressor'] = csc.csc_matrix()
    old['J_regressor'].__dict__.update(data=real.data, indices=real.indices, indptr=real.indptr, _shape=real.shape)
    (tmp_path / 'm.pkl').write_bytes(pickle.dumps(old, protocol=2))
    betas = np.linspace(-1, 1, 10)
    want_v = arrays['v_template'] + np.einsum('nkb,b->nk', arrays['shapedirs'], betas)
    for name in ('m.npz', 'm.pkl'):
        got = smpl.load_model(str(tmp_path / name)).shape(betas)
        np.testing.assert_allclose(got.vertices, want_v)
        np.testing.assert_allclose(got.joints, arrays['J_regressor'] @ want_v)
        np.testing.assert_array_equal(got.part, arrays['weights'].argmax(1))


def test_a_pickle_cannot_run_code(tmp_path):
    class Bad:
        def __reduce__(self):
            return os.system, ('touch %s' % (tmp_path / 'ran'),)
    (tmp_path / 'bad.pkl').write_bytes(pickle.dumps({'v_template': Bad()}))
    with pytest.raises(ValueError, match='not allowed'):
        smpl.load_model(str(tmp_path / 'bad.pkl'))
    assert not (tmp_path / 'ran').exists()


def test_damaged_files_are_value_errors(tmp_path):
    good = pickle.dumps({'body_pose': np.zeros(69), 'global_orient': np.zeros(3), 'betas': np.zeros(10)})
    for data in (good[:-40], b'', pickle.dumps({'betas': np.zeros(10)}), pickle.dumps([1, 2]),
                 pickle.dumps({'body_pose': np.zeros(69), 'global_orient': np.ones(4), 'betas': np.zeros(10)}),
                 pickle.dumps({'body_pose': np.zeros(69), 'global_orient': np.full(3, np.nan), 'betas': np.zeros(10)})):
        (tmp_path / 'p.pkl').write_bytes(data)
        with pytest.raises(ValueError):
            smpl.load_pose(str(tmp_path / 'p.pkl'), camera_frame=False)
    arrays = model_arrays()
    np.savez(tmp_path / 'm.npz', **arrays)
    whole = (tmp_path / 'm.npz').read_bytes()
    np.savez(tmp_path / 'flat.npz', **{**arrays, 'shapedirs': arrays['shapedirs'][:, :, 0]})
    (tmp_path / 'cut.npz').write_bytes(whole[:-100])
    np.savez_compressed(tmp_path / 'm.npz', **arrays)
    damaged = bytearray((tmp_path / 'm.npz').read_bytes())
    damaged[60:400] = b'\xff' * 340                # inside the first array's compressed data
    (tmp_path / 'damaged.npz').write_bytes(damaged)
    for name in ('flat.npz', 'cut.npz', 'damaged.npz'):
        with pytest.raises(ValueError):
            smpl.load_model(str(tmp_path / name))


def test_sparse_matrix_with_indices_outside_is_refused():
    m = smpl._Csc()
    m.__setstate__(dict(data=np.ones(1), indices=np.array([24]), indptr=np.array([0, 1]), _shape=(24, 1)))
    with pytest.raises(ValueError):
        m.value()


@pytest.mark.parametrize('size', [69, 72])
def test_pose_file(tmp_path, size):
    body = np.arange(69) / 100.0
    raw = dict(body_pose=np.concatenate([np.full(size - 69, 9.0), body]), global_orient=np.array([np.pi, 0, 0]),
               betas=np.ones(10))
    path = tmp_path / 'p.pkl'
    path.write_bytes(pickle.dumps(raw))
    pose = smpl.load_pose(str(path))
    np.testing.assert_allclose(pose.body_pose.ravel(), body)
    np.testing.assert_allclose(pose.global_orient, 0, atol=1e-12)    # half a turn in the camera is supine
    np.testing.assert_allclose(smpl.load_pose(str(path), camera_frame=False).global_orient, [np.pi, 0, 0])


# ------------------------------------------------------------------ the human
def test_forward_kinematics_equals_smpls(shape):
    """Every joint's position and turn, against the product of SMPL's rotations."""
    rng = np.random.default_rng(3)
    body = np.zeros((23, 3))
    for i, name in enumerate(JOINTS[1:]):
        lim = np.deg2rad(LIMITS_DEG[name])
        body[i] = Rotation.from_euler('XYZ', rng.uniform(lim[:, 0], lim[:, 1]) * 0.9).as_rotvec()
    root = Rotation.from_rotvec([0.4, -0.9, 0.3])
    s = HandoverScene.smpl(shape, SmplPose(body, root.as_rotvec(), np.zeros(10)), robot=False)
    assert max(s.pose_error.values()) < 1e-6
    R, p = [root], [s.data.xpos[s.body('pelvis')]]
    for i in range(1, 24):
        R.append(R[PARENTS[i]] * Rotation.from_rotvec(body[i - 1]))
        p.append(p[PARENTS[i]] + R[PARENTS[i]].apply(shape.joints[i] - shape.joints[PARENTS[i]]))
    for i, name in enumerate(JOINTS):
        b = s.body(name)
        np.testing.assert_allclose(s.data.xpos[b], p[i], atol=1e-6)
        np.testing.assert_allclose(s.data.xmat[b].reshape(3, 3), R[i].as_matrix(), atol=1e-6)


@pytest.mark.parametrize('side,sign', [('left', -1), ('right', 1)])
def test_elbow_bent_past_90_degrees(side, sign):
    body = np.zeros((23, 3))
    body[JOINTS.index(side + '_elbow') - 1] = [0, np.deg2rad(130 * sign), 0]
    angles, error = joint_angles(body)
    assert np.isclose(angles[side + '_elbow_y'], np.deg2rad(130 * sign))
    assert error[side + '_elbow'] < 1e-6
    body[JOINTS.index(side + '_elbow') - 1] *= -1         # elbows do not bend backwards
    angles, error = joint_angles(body)
    assert np.isclose(abs(angles[side + '_elbow_y']), np.deg2rad(2.8)) and error[side + '_elbow'] > 2.0


@pytest.mark.parametrize('side,sign', [('left', 1), ('right', -1)])
@pytest.mark.parametrize('x,y,z', [(25, -92, -20), (50, -90, -50), (-50, -90, 50), (-50, -90, -50)])
def test_shoulder_at_and_past_90_degrees(side, sign, x, y, z):
    """The shoulder's y range ends at 93.8 degrees: scipy gives the other set of Euler angles past 90, and at
    90 only one of the sets that fit."""
    want = np.deg2rad([x, y * sign, z * sign])
    body = np.zeros((23, 3))
    body[JOINTS.index(side + '_shoulder') - 1] = Rotation.from_euler('XYZ', want).as_rotvec()
    angles, error = joint_angles(body)
    if y != -90:
        np.testing.assert_allclose([angles['%s_shoulder_%s' % (side, a)] for a in 'xyz'], want, atol=1e-9)
    assert error[side + '_shoulder'] < 1e-6


def test_the_body_is_symmetric(shape):
    """Mirrored poses give mirrored hands, and every limit has its mirror image."""
    left = [0.3, -0.5, -0.7]
    mirror = lambda v: np.array([v[0], -v[1], -v[2]])     # a rotation vector seen in the mirror x -> -x
    body = np.zeros((23, 3))
    for j in ('collar', 'shoulder', 'wrist'):
        body[JOINTS.index('left_' + j) - 1] = np.array(left) * 0.3
        body[JOINTS.index('right_' + j) - 1] = mirror(left) * 0.3
    s = HandoverScene.smpl(shape, SmplPose(body, np.zeros(3), np.zeros(10)), robot=False)
    assert max(s.pose_error.values()) < 1e-6
    pelvis = s.data.xpos[s.root]
    np.testing.assert_allclose((s.palm('left')[0] - pelvis) * [-1, 1, 1], s.palm('right')[0] - pelvis, atol=1e-5)
    for name, lim in LIMITS_DEG.items():
        if name.startswith('left'):
            (x, y, z), other = lim, LIMITS_DEG[name.replace('left', 'right')]
            assert other == (x, (-y[1], -y[0]), (-z[1], -z[0]))


def test_mass_and_inertia_of_the_parts(shape):
    m = smpl_human_spec(shape).compile()
    i = JOINTS.index('left_elbow')
    v = part_vertices(shape, i)
    size = v.max(0) - v.min(0)
    b = m.body('left_elbow').id
    assert np.isclose(m.body_mass[b], 1000 * size.prod(), rtol=1e-5)
    np.testing.assert_allclose(m.body_ipos[b], (v.max(0) + v.min(0)) / 2, atol=1e-6)
    want = m.body_mass[b] / 12 * (np.sum(size ** 2) - size ** 2)
    np.testing.assert_allclose(np.sort(m.body_inertia[b]), np.sort(want), rtol=1e-4)
    assert np.isclose(smpl_human_spec(shape, mass=70).compile().body_mass.sum(), 70, rtol=1e-5)


def test_lying_person_touches_the_bed_and_faces_up(lying):
    assert lying.front('spine1')[2] > 0.99
    depth = max(p for _, _, p in lying.penetrations(lying.human_geoms, lying.bed_geoms))
    assert 0.015 < depth < 0.0201


# ------------------------------------------------------------------ measures
@pytest.fixture(params=['smpl', 'capsule'])
def evaluator(request, shape):
    s = HandoverScene.smpl(shape, arms_down()) if request.param == 'smpl' else HandoverScene.capsule()
    return ArmEvaluator(s, 'right', 'right', 'cup')


def test_torque_is_the_slope_of_the_energy(evaluator):
    """dU/dq of the arm against the torque measure, with the robot and both free bases in the model."""
    q = evaluator.angles(np.full(len(evaluator.names), 0.4))
    slope = []
    for i in range(len(q)):
        e = []
        for h in (1e-5, -1e-5):
            p = q.copy()
            p[i] += h
            evaluator._pose(p)
            e.append(evaluator._energy())
        slope.append((e[0] - e[1]) / 2e-5)
    evaluator._pose(q)
    want = sum(np.linalg.norm(np.array(slope)[g]) for g in evaluator.groups)
    assert want > 1.0 and np.isclose(evaluator._torque(), want, rtol=1e-5)


def test_manipulability_against_finite_differences(evaluator):
    q = evaluator.angles(np.full(len(evaluator.names), 0.6))
    J = []
    for i in range(len(q)):
        p = []
        for h in (1e-6, -1e-6):
            z = q.copy()
            z[i] += h
            evaluator._pose(z)
            p.append(evaluator.scene.palm('right')[0].copy())
        J.append((p[0] - p[1]) / 2e-6)
    J = np.array(J).T
    evaluator._pose(q)
    assert np.isclose(evaluator._manipulability(), np.sqrt(np.linalg.det(J @ J.T)), rtol=1e-5)


def test_scales_bound_random_poses(evaluator):
    rng = np.random.default_rng(1)
    for _ in range(200):
        evaluator._pose(evaluator.angles(rng.random(len(evaluator.names))))
        assert evaluator._torque() <= 1.02 * evaluator.torque_max
        assert evaluator._manipulability() <= 1.05 * evaluator.manipulability_max
        span = evaluator.energy_max - evaluator.energy_min
        assert -0.02 <= (evaluator._energy() - evaluator.energy_min) / span <= 1.02


def test_evaluation_does_not_depend_on_what_came_before(evaluator):
    rng = np.random.default_rng(2)
    xs = rng.random((6, len(evaluator.names)))
    first = [evaluator.evaluate(x) for x in xs]
    again = [evaluator.evaluate(x) for x in xs[::-1]][::-1]
    assert [e.numbers() for e in first] == [e.numbers() for e in again]
    assert [e.robot.joints for e in first] == [e.robot.joints for e in again]


def test_only_new_or_deeper_overlap_counts():
    excess = ArmEvaluator._excess
    start = {(1, 2): 0.010}
    assert excess({(1, 2): 0.010}, start) == 0.0
    assert excess({(1, 2): 0.010 + 0.9 * NEW_OVERLAP}, start) == 0.0
    assert np.isclose(excess({(1, 2): 0.030}, start), 0.020 - NEW_OVERLAP)
    assert np.isclose(excess({(1, 3): 0.030}, start), 0.030 - NEW_OVERLAP)


def test_arm_in_the_trunk_and_in_the_bed_is_infeasible(shape):
    ev = ArmEvaluator(HandoverScene.smpl(shape, SUPINE, robot=False), 'left', 'left', 'pill', use_robot=False)

    def at(**angles):
        q = dict(zip(ev.names, np.zeros(len(ev.names))), **angles)
        return ev.evaluate((np.array([q[n] for n in ev.names]) - ev.lower) / (ev.upper - ev.lower))
    assert at().feasible
    into_bed = at(left_shoulder_y=ev.upper[ev.names.index('left_shoulder_y')])
    assert into_bed.env_penetration > 0.02 and not into_bed.feasible
    across = at(left_collar_y=-0.75, left_shoulder_y=-0.8, left_elbow_y=-2.5)
    assert across.self_penetration > 0 and not across.feasible


def test_upper_arm_in_the_chest_is_infeasible():
    """They are two joints apart and clear of each other at the start, so any overlap is new."""
    s = HandoverScene.capsule(robot=False)
    ev = ArmEvaluator(s, 'right', 'right', 'pill', use_robot=False)
    chest, upper = s.body_geoms(['chest']), s.body_geoms(['right_upperarm'])
    assert not s.penetrations(chest, upper)
    rng, found = np.random.default_rng(0), 0
    for x in rng.random((200, len(ev.names))):
        e = ev.evaluate(x)
        depth = max((p for _, _, p in s.penetrations(chest, upper)), default=0.0)
        if depth > NEW_OVERLAP:
            found += 1
            assert not e.feasible and e.self_penetration >= depth - NEW_OVERLAP - 1e-9
    assert found


def test_sliding_along_the_mattress_is_no_new_overlap(lying, monkeypatch):
    """The bed is many convex pieces: as deep in the next one is not new, deeper is."""
    ev = ArmEvaluator(lying, 'left', 'left', 'pill', use_robot=False)
    arm, (a, b) = ev.arm_geoms[-1], lying.bed_geoms[:2]

    def depths(piece, depth):
        monkeypatch.setattr(lying, 'penetrations', lambda *args: [(piece, arm, depth)])
        return ev._depths(lying.bed_geoms)
    start = depths(a, 0.018)
    assert ev._excess(depths(b, 0.018), start) == 0.0
    assert np.isclose(ev._excess(depths(b, 0.040), start), 0.022 - NEW_OVERLAP)


def test_gaze_angle(lying):
    ev = ArmEvaluator(lying, 'left', 'left', 'pill', use_robot=False)
    head = lying.data.xpos[lying.body('head')]
    want = np.arccos((lying.palm('left')[0] - head)[2] / np.linalg.norm(lying.palm('left')[0] - head))
    assert np.isclose(ev.gaze_angle(), want, atol=1e-6)


# ------------------------------------------------------------------ which hand, which side
def test_sides(shape):
    def sides(pose):
        return HandoverScene.smpl(shape, pose, robot=False).choose_sides()
    for side, sign in (('left', 1), ('right', -1)):
        # looking to a side: that hand, robot at that shoulder
        looking = arms_down(neck=[0, sign * 0.08, 0], head=[0, sign * 0.08, 0], spine3=[0, sign * 0.5, 0])
        assert sides(looking) == (side, side)
        # lying on a side: the robot in front, the upper arm
        assert sides(arms_down(global_orient=[0, sign * np.pi / 2, 0])) == (OPPOSITE[side], side)
        # on the back: the hand nearer its edge (the other one is bent onto the belly)
        bent = {OPPOSITE[side] + '_elbow': [0, sign * 1.5, 0]}
        assert sides(arms_down(**bent)) == (side, side)


def test_looking_at_the_feet_is_not_looking_to_a_side(shape):
    bent = {'right_elbow': [0, 1.5, 0]}                      # the left hand is nearer its edge
    for tilt in (0.0, -0.01, 0.01):
        pose = arms_down(neck=[0.4, tilt, 0], head=[0.4, 0, 0], spine3=[0.4, 0, 0], **bent)
        s = HandoverScene.smpl(shape, pose, robot=False)
        assert s.choose_sides() == ('left', 'left')
        pose = arms_down(**{j: [0.5, tilt, 0] for j in ('spine2', 'spine3', 'neck', 'head')}, **bent)
        s = HandoverScene.smpl(shape, pose, robot=False)      # looking past the feet, at the bed
        assert s.front('head')[2] < np.cos(np.deg2rad(45)) and s.choose_sides() == ('left', 'left')


def test_the_robot_goes_to_the_side_of_a_given_hand(shape):
    s = HandoverScene.capsule(robot=False)
    for side in SIDES:
        assert s.choose_sides(side) == (side, side)
        r = optimize(s, 'cup', hand=side, use_robot=False, generations=1)
        assert (r.hand, r.robot_side) == (side, side)
        r = optimize(s, 'cup', hand=side, robot_side=OPPOSITE[side], use_robot=False, generations=1)
        assert (r.hand, r.robot_side) == (side, OPPOSITE[side])
    on_left = HandoverScene.smpl(shape, arms_down(global_orient=[0, np.pi / 2, 0]), robot=False)
    nearly_prone = HandoverScene.smpl(shape, arms_down(global_orient=[0, np.deg2rad(160), 0]), robot=False)
    assert nearly_prone.choose_sides()[1] == 'left'
    assert [on_left.choose_sides(h)[1] for h in SIDES] == ['left', 'left']     # in front, whatever the hand


# ------------------------------------------------------------------ the robot
def test_a_clear_placement_beats_a_nearer_one_that_collides(lying, monkeypatch):
    monkeypatch.setattr('assistive_mujoco.handover.robot.GAPS', (0.05, 0.04))
    monkeypatch.setattr('assistive_mujoco.handover.robot.WRIST_YAWS', (0.0,))
    placer = StretchPlacer(lying, 'left')
    home, inward = placer.home[0.0], placer.inward
    target = home + [lying.bed_edge('left') - inward * (0.05 + placer.half_width), 0.0, 0.5]     # arm fully in
    answers = [[(0, 1, 0.005)], []]
    monkeypatch.setattr(lying, 'penetrations', lambda *args: answers.pop(0))
    pose = placer.place(target)
    assert pose.valid and np.isclose(pose.distance, 0.01, atol=1e-4)


@pytest.mark.parametrize('side,sign', [('left', 1), ('right', -1)])
def test_gripper_reaches_a_free_point_exactly(lying, side, sign):
    placer = StretchPlacer(lying, side)
    target = np.array([lying.bed_edge(side) + sign * 0.05, 0.1, 1.05])
    pose = placer.place(target)
    assert pose.valid and pose.distance < 1e-4
    np.testing.assert_allclose(lying.data.site_xpos[placer.ee], target, atol=1e-4)
    m = lying.model
    for name, value in pose.joints.items():
        lo, hi = m.joint('robot/' + name).range
        assert lo - 1e-9 <= value <= hi + 1e-9
    assert sign * (pose.base_pos[0] - lying.bed_edge(side)) > 0.1     # beside the bed, not in it


def test_gripper_cannot_reach_the_ceiling_or_through_the_person(lying):
    placer = StretchPlacer(lying, 'left')
    assert placer.place(np.array([lying.bed_edge('left'), 0.0, 2.5])).distance > REACHED
    inside = placer.place(lying.data.xpos[lying.body('spine2')].copy())
    assert inside.penetration > 0 and not inside.valid


# ------------------------------------------------------------------ the search
def test_cmaes_finds_minima_inside_and_on_the_border():
    target = np.array([0.2, 0.7, 0.5, 0.4, 0.9])
    scale = np.array([1.0, 30.0, 3.0, 100.0, 10.0])
    x, f = minimise(lambda p: float(scale @ (p - target) ** 2), np.full(5, 0.5), np.random.default_rng(0), generations=300,
                    tol=1e-6)
    np.testing.assert_allclose(x, target, atol=1e-3)
    seen = []

    def outside(p):
        seen.append(p)
        return float(np.sum((p - np.array([1.4, -0.3, 0.5])) ** 2))
    x, _ = minimise(outside, np.full(3, 0.5), np.random.default_rng(0), generations=200, tol=1e-5)
    np.testing.assert_allclose(x, [1.0, 0.0, 0.5], atol=1e-2)
    assert np.min(seen) >= 0.0 and np.max(seen) <= 1.0


def test_cmaes_ranks_feasible_samples_first():
    es = CMAES(np.full(2, 0.5), 0.1, np.random.default_rng(0))
    x, _ = es.ask()
    good = np.arange(len(x)) < es.popsize // 2
    es.tell(x, np.where(good, 1e6, 0.0), good)
    np.testing.assert_allclose(es.mean, es.w @ x[good])


def test_cmaes_covariance_stays_valid_on_flat_cost():
    es = CMAES(np.full(4, 0.5), 0.3, np.random.default_rng(0))
    for _ in range(100):
        x, inside = es.ask()
        es.tell(x, np.zeros(len(x)))
    assert np.isfinite(es.mean).all() and np.linalg.eigvalsh(es.C).min() > 0


def robot_geoms(s):
    m = s.model
    return [g for g in range(m.ngeom) if m.body(m.geom_bodyid[g]).name.startswith('robot/')
            and (m.geom_contype[g] or m.geom_conaffinity[g])]


@pytest.mark.parametrize('obj', sorted(OBJECTS))
def test_search_improves_and_keeps_every_constraint(shape, obj):
    s = HandoverScene.smpl(shape, arms_down())
    r = optimize(s, obj, generations=60)
    e = r.evaluation
    assert r.feasible and e.robot.valid and e.self_penetration == 0 and e.env_penetration == 0
    assert (not r.start.feasible) or e.cost < r.start.cost
    assert all(b <= a for a, b in zip(r.history, r.history[1:])) or not r.start.feasible
    for name, q in r.joints.items():
        lo, hi = s.model.joint('human/' + name).range
        assert lo <= q <= hi
        assert s.data.qpos[s.qadr(name)] == q                 # the scene is left in the answer
    palm, normal = s.palm(r.hand)
    np.testing.assert_allclose(s.data.site('robot/end_effector').xpos, palm + OBJECTS[obj].palm_offset * normal, atol=REACHED)


    # measured again from the shapes: the robot is clear of everything, the receiving hand included
    robot = robot_geoms(s)
    assert max((p for _, _, p in s.penetrations(robot, s.human_geoms + s.bed_geoms)), default=0.0) <= 0.0021


@pytest.mark.parametrize('obj', sorted(OBJECTS))
def test_capsule_human_takes_it_without_touching_the_gripper(obj):
    s = HandoverScene.capsule()
    r = optimize(s, obj, generations=60)
    assert r.feasible
    assert max((p for _, _, p in s.penetrations(robot_geoms(s), s.human_geoms)), default=0.0) <= 0.0021


def test_the_returned_scene_is_up_to_date(shape):
    s = HandoverScene.smpl(shape, arms_down())
    optimize(s, 'pill', generations=5)
    before = [getattr(s.data, k).copy() for k in ('xpos', 'subtree_com', 'cinert', 'qfrc_bias')]
    ncon = s.data.ncon
    mujoco.mj_forward(s.model, s.data)
    for k, old in zip(('xpos', 'subtree_com', 'cinert', 'qfrc_bias'), before):
        np.testing.assert_array_equal(getattr(s.data, k), old)
    assert s.data.ncon == ncon


def test_a_costly_feasible_pose_beats_a_cheap_infeasible_one(shape, monkeypatch):
    real = ArmEvaluator.evaluate

    def inverted(self, x):
        ok = bool(x[0] > self.x_start[0] + 0.1)
        return dataclasses.replace(real(self, x), feasible=ok, cost=90.0 + x[1] if ok else 1.0)
    monkeypatch.setattr(ArmEvaluator, 'evaluate', inverted)
    r = optimize(HandoverScene.smpl(shape, arms_down(), robot=False), 'cane', use_robot=False, generations=40)
    assert not r.start.feasible and r.feasible and r.evaluation.cost >= 90.0 and r.restarts == 0


def test_search_ends_when_nothing_is_feasible(shape, monkeypatch):
    monkeypatch.setattr('assistive_mujoco.handover.robot.REACHED', -1.0)
    r = optimize(HandoverScene.smpl(shape, arms_down()), 'cup', generations=70, max_restarts=1)
    assert not r.feasible and r.restarts == 1 and len(r.history) <= 70
    json.dumps(r.to_dict(), allow_nan=False)


def test_saved_poses_relative_to_the_pelvis(shape, tmp_path):
    s = HandoverScene.smpl(shape, arms_down(global_orient=[0.1, 0.3, 0.2]))
    r = optimize(s, 'pill', generations=15)
    save(r.to_dict(), str(tmp_path / 'a' / 'r.json'))
    with open(tmp_path / 'a' / 'r.json') as f:
        saved = json.load(f)
    for name, world in (('hand', s.palm(r.hand)[0]), ('gripper', s.data.site('robot/end_effector').xpos),
                        ('robot_base', np.array(saved['robot']['base_pos']))):
        rel = saved['relative_to_root'][name]
        pos, _ = multiply_transforms(s.data.xpos[s.root], s.data.xquat[s.root], rel['pos'], rel['quat_wxyz'])
        np.testing.assert_allclose(pos, world, atol=1e-9)


def test_batch_gives_the_same_numbers_in_parallel_and_survives_a_bad_file(tmp_path):
    (tmp_path / 'cut.pkl').write_bytes(pickle.dumps({'body_pose': np.zeros(69)})[:-30])
    cases = [Case('a', 'cup', generations=4), Case('b', 'pill', gender='female', generations=4, seed=1),
             Case('c', 'cup', pose_file=str(tmp_path / 'none.pkl'), smpl_model=str(tmp_path / 'none')),
             Case('d', 'cup', pose_file=str(tmp_path / 'cut.pkl'), smpl_model=str(tmp_path / 'none'))]
    serial, parallel = list(run_batch(cases, 1)), list(run_batch(cases, 4))
    assert serial == parallel
    assert [r['case'] for r in serial] == ['a', 'b', 'c', 'd'] and 'error' in serial[2] and 'error' in serial[3]
    for r in serial[:2]:
        assert set(r['start']) == set(r['result']) >= {'bedside', 'robot_distance', 'robot_penetration'}


def test_the_search_seed_does_not_move_the_person():
    a, b, c = (build_scene(Case('x', 'cup', **k)).data.qpos.copy() for k in ({}, {'seed': 1}, {'settle_seed': 1}))
    np.testing.assert_array_equal(a, b)
    assert not np.array_equal(a, c)


def test_command_line(tmp_path):
    import subprocess
    res = subprocess.run([sys.executable, os.path.join(REPO, 'tools', 'optimize_handover.py'), '--object', 'cane', '--generations',
                          '30', '--out', str(tmp_path)], capture_output=True, text=True, timeout=300)
    assert res.returncode == 0, res.stdout + res.stderr
    with open(tmp_path / 'capsule_male_cane.json') as f:
        assert json.load(f)['feasible']


def test_animation_runs_from_the_start_to_the_answer(shape):
    pytest.importorskip('PIL')
    sys.path.insert(0, os.path.join(REPO, 'tools'))
    try:
        import optimize_handover as tool
    finally:
        sys.path.pop(0)
    s = HandoverScene.smpl(shape, arms_down())
    start = s.data.qpos.copy()
    r = optimize(s, 'cup', generations=10)
    answer = s.data.qpos.copy()
    try:
        frames = tool.animation(s, start, r)
    except Exception as e:                       # no OpenGL on this machine
        if 'gl' not in str(e).lower():
            raise
        pytest.skip('no OpenGL: %s' % e)
    assert frames[0].size == (480, 480) and np.asarray(frames[0]).std() > 10
    np.testing.assert_allclose(s.data.qpos, answer, atol=1e-12)


def test_sides_are_named_once():
    assert set(SIDES) == set(OPPOSITE)
