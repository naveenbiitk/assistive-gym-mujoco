"""The body with real legs, feet and buttocks (card #375): measures, masses and physics."""
import mujoco
import numpy as np
import pytest

from assistive_mujoco.envs.human_creation import PREFIX, BodySize, SeatedPoser, add_human, human_spec, params_for
from assistive_mujoco.envs.human_shape import MASS

GENDERS = ('male', 'female')
SIZES = (BodySize(shape='real'), BodySize(shape='real', height_scale=0.9, legs=1.3, trunk=1.25, arms=1.4), BodySize(shape='real', height_scale=1.1, legs=0.75))
LEG = ('j_right_hip_x', 'j_right_hip_y', 'j_right_knee', 'j_right_ankle_x')
STANDING = {'j_right_shoulder_x': 0.6, 'j_left_shoulder_x': -0.6}


def scene(gender, size, joints, pose=None, extra='', gravcomp=1.0, dt=0.002, **more):
    s = mujoco.MjSpec.from_string('<mujoco><option timestep="%g" integrator="implicitfast"/><worldbody><geom name="floor" type="plane" size="3 3 .1"/>%s</worldbody></mujoco>' % (dt, extra))
    add_human(s, gender, joints, pose=pose or {}, size=size, gravcomp=gravcomp, **more)
    return s


def down_force(m, d, geom):
    """Force on ``geom`` from everything it touches, straight up, N."""
    f, up = np.zeros(6), 0.0
    for i in range(d.ncon):
        if geom in d.contact.geom[i]:
            mujoco.mj_contactForce(m, d, i, f)
            up += abs(float((d.contact.frame[i].reshape(3, 3).T @ f[:3])[2]))
    return up


@pytest.mark.parametrize('gender', GENDERS)
@pytest.mark.parametrize('size', SIZES)
def test_masses_and_inertia(gender, size):
    m = human_spec(gender, size).compile()
    p = params_for(gender, size)
    assert m.njnt == 41
    assert m.body_mass.sum() == pytest.approx(p.mass, rel=2e-4)
    for part in ('thigh', 'shin', 'foot'):
        for side in ('right_', 'left_'):
            b = m.body(side + part)
            assert b.mass[0] == pytest.approx(MASS[gender][part] * p.mass, rel=1e-6)
            I = np.sort(b.inertia)
            assert I[0] > 0 and I[2] < I[0] + I[1]                      # a possible solid
    # a leg is a solid between a thin rod and a thick cylinder: swinging inertia of the thigh about its middle
    L = 0.42 * size.height_scale
    I = np.sort(m.body('right_thigh').inertia)[2] / m.body('right_thigh').mass[0]
    assert L ** 2 / 14 < I < L ** 2 / 14 + 0.16 ** 2


@pytest.mark.parametrize('gender', GENDERS)
def test_left_is_the_mirror_of_right(gender):
    m = human_spec(gender, SIZES[0]).compile()
    d = mujoco.MjData(m)
    mujoco.mj_forward(m, d)
    for part in ('thigh', 'shin', 'foot'):
        a, b = d.xipos[m.body('right_' + part).id], d.xipos[m.body('left_' + part).id]
        np.testing.assert_allclose(a, b * [-1, 1, 1], atol=1e-4)


@pytest.mark.parametrize('gender', GENDERS)
def test_joints_are_where_they_were(gender):
    old, new = (human_spec(gender, BodySize(shape=x)).compile() for x in ('tubes', 'real'))
    a, b = mujoco.MjData(old), mujoco.MjData(new)
    mujoco.mj_forward(old, a), mujoco.mj_forward(new, b)
    np.testing.assert_allclose(a.xanchor, b.xanchor, atol=1e-6)
    np.testing.assert_array_equal(old.jnt_range, new.jnt_range)


@pytest.mark.parametrize('gender', GENDERS)
@pytest.mark.parametrize('size', SIZES)
def test_standing_body_does_not_press_on_itself(gender, size):
    m = scene(gender, size, LEG, STANDING).compile()
    d = mujoco.MjData(m)
    mujoco.mj_forward(m, d)
    pairs = [[m.geom(g).name for g in d.contact.geom[i]] for i in range(d.ncon) if d.contact.dist[i] < 0]
    assert not [p for p in pairs if all(x.startswith(PREFIX) for x in p)], pairs


@pytest.mark.parametrize('gender', GENDERS)
def test_a_lifted_leg_is_held_and_falls_when_let_go(gender):
    """The hip's motor needs the torque that the leg's weight says; without it the leg swings like the pendulum it is."""
    spec = scene(gender, SIZES[0], ('j_right_hip_x',), STANDING, gravcomp=0.0)
    spec.body(PREFIX + 'chest').pos = [0, 0, 2.0]
    m = spec.compile()
    d = mujoco.MjData(m)
    act, q = m.actuator(0).id, np.radians(-60)
    d.qpos[0] = q
    mujoco.mj_forward(m, d)
    b = [m.body(PREFIX + 'right_' + x).id for x in ('thigh', 'shin', 'foot')]
    arm = sum(m.body_mass[i] * (d.xipos[i] - d.xanchor[0]) for i in b)
    torque = abs(np.cross(arm, [0, 0, -9.81])[0])
    assert abs(d.qfrc_bias[0]) == pytest.approx(torque, rel=1e-3)
    m.actuator_gainprm[act, 0], m.actuator_biasprm[act, 1:3], m.actuator_forcerange[act] = 4000, [-4000, -400], [-300, 300]
    d.ctrl[0] = q
    for _ in range(1500):
        mujoco.mj_step(m, d)
    assert abs(d.qvel[0]) < 1e-3 and abs(d.actuator_force[0]) == pytest.approx(torque, rel=0.02)
    m.actuator_gainprm[act, 0], m.actuator_biasprm[act, 1:3], m.dof_damping[:], m.dof_frictionloss[:] = 0, 0, 0, 0
    mujoco.mj_resetData(m, d)
    d.qpos[0] = np.radians(-20)
    mujoco.mj_energyPos(m, d)
    m.opt.enableflags |= mujoco.mjtEnableBit.mjENBL_ENERGY
    mujoco.mj_forward(m, d)
    start = d.energy.sum()
    inertia = d.qM[0] if hasattr(d, 'qM') else None
    turns, before = [], d.qvel[0]
    for _ in range(3000):
        mujoco.mj_step(m, d)
        if before < 0 <= d.qvel[0] or before > 0 >= d.qvel[0]:
            turns.append(d.time)
        before = d.qvel[0]
    assert len(turns) >= 3
    assert abs(d.energy.sum() - start) < 0.5
    if inertia:
        period = 2 * np.pi * np.sqrt(inertia / (np.linalg.norm(arm) * 9.81))
        assert 2 * np.diff(turns).mean() == pytest.approx(period, rel=0.05)


@pytest.mark.parametrize('gender', GENDERS)
@pytest.mark.parametrize('size', SIZES)
def test_the_whole_body_lies_down_and_its_weight_is_on_the_floor(gender, size):
    names = tuple(j for j in params_for(gender, size).joint_names())
    spec = scene(gender, size, names, {}, gravcomp=0.0, servos=False, free_base=True, dt=0.001)
    m = spec.compile()
    m.dof_damping[6:] = 4.0
    d = mujoco.MjData(m)
    d.qpos[2], d.qpos[3:7] = 0.25, [np.sqrt(0.5), -np.sqrt(0.5), 0, 0]  # on the back, 10 cm above the floor
    mujoco.mj_forward(m, d)
    for _ in range(6000):
        mujoco.mj_step(m, d)
    assert np.isfinite(d.qpos).all() and d.warning.number.sum() == 0
    assert abs(d.qvel).max() < 0.2
    floor = m.geom('floor').id
    assert down_force(m, d, floor) == pytest.approx(m.body_mass.sum() * 9.81, rel=0.05)
    deepest = min([d.contact.dist[i] for i in range(d.ncon) if floor in d.contact.geom[i]])
    assert deepest > -0.01


@pytest.mark.parametrize('gender', GENDERS)
def test_a_resting_leg_gives_its_weight_to_a_block(gender):
    """The leg, straight and level, lies with calf and heel on a table: the block and the hip share its weight as levers say."""
    spec = scene(gender, SIZES[0], ('j_right_hip_x',), {'j_right_hip_x': 0.0, **STANDING}, gravcomp=0.0,
                 extra='<geom name="block" type="box" size=".1 .03 .05" pos="0 0 0"/>', servos=False)
    chest = spec.body(PREFIX + 'chest')
    chest.pos, chest.quat = [0, 0, 1.0], [np.sqrt(0.5), -np.sqrt(0.5), 0, 0]
    m = spec.compile()
    d = mujoco.MjData(m)
    mujoco.mj_forward(m, d)
    knee_to_ankle = d.xpos[[m.body(PREFIX + 'right_' + x).id for x in ('shin', 'foot')]]
    at = knee_to_ankle[0] + 0.35 * (knee_to_ankle[1] - knee_to_ankle[0])
    spec.geom('block').pos = [at[0], at[1], at[2] - 0.05 - 0.085]
    m = spec.compile()
    d = mujoco.MjData(m)
    m.dof_damping[:] = 5.0
    for _ in range(4000):
        mujoco.mj_step(m, d)
    b = [m.body(PREFIX + 'right_' + x).id for x in ('thigh', 'shin', 'foot')]
    moment = sum(m.body_mass[i] * 9.81 * abs(d.xipos[i][1] - d.xanchor[0][1]) for i in b)
    touch = [d.contact.pos[i][1] for i in range(d.ncon) if m.geom('block').id in d.contact.geom[i]]
    assert touch and abs(d.qvel).max() < 1e-3
    assert down_force(m, d, m.geom('block').id) == pytest.approx(moment / abs(np.mean(touch) - d.xanchor[0][1]), rel=0.08)


@pytest.mark.parametrize('gender', GENDERS)
@pytest.mark.parametrize('size', SIZES)
def test_cloth_rests_on_the_leg_and_does_not_go_through(gender, size):
    n = 15
    v = ' '.join('%.4f %.4f 0' % ((i / (n - 1) - .5) * .4, (j / (n - 1) - .5) * .24) for j in range(n) for i in range(n))
    f = ' '.join('%d %d %d %d %d %d' % (k, k + 1, k + n + 1, k, k + n + 1, k + n) for j in range(n - 1) for i in range(n - 1) for k in [j * n + i])
    spec = scene(gender, size, LEG[:1], {'j_right_hip_x': -1.5, 'j_left_hip_x': -1.5, 'j_right_knee': 1.4, 'j_left_knee': 1.4, **STANDING}, dt=0.002,
                 extra='<flexcomp name="cloth" type="direct" dim="2" pos="0 0 0" point="%s" element="%s" radius=".004" mass=".06"><edge equality="true"/>'
                       '<contact condim="3" selfcollide="none" friction=".5" contype="1" conaffinity="1" solref=".02 1"/></flexcomp>' % (v, f))
    m = spec.compile()
    d = mujoco.MjData(m)
    d.qpos[m.jnt_qposadr[m.joint(PREFIX + 'j_right_hip_x').id]] = -1.5
    d.ctrl[:] = -1.5
    m.actuator_gainprm[:, 0], m.actuator_biasprm[:, 1:3], m.actuator_forcerange[:] = 2000, [-2000, -200], [-300, 300]
    mujoco.mj_forward(m, d)
    knee = d.xpos[m.body(PREFIX + 'right_shin').id]
    middle = 0.35 * d.xanchor[m.joint(PREFIX + 'j_right_hip_x').id] + 0.65 * knee       # clear of a thick person's belly
    middle[0] = 0
    for k, b in enumerate(m.flex_vertbodyid):
        for a in range(3):
            d.qpos[m.jnt_qposadr[m.body_jntadr[b] + a]] = [middle[0], middle[1], middle[2] + 0.17][a]
    mujoco.mj_forward(m, d)
    for _ in range(1500):
        mujoco.mj_step(m, d)
    legs = [m.geom(PREFIX + x).id for x in ('right_thigh', 'left_thigh', 'right_shin', 'left_shin')]
    on = [i for i in range(d.ncon) if (d.contact.flex[i] >= 0).any() and np.isin(d.contact.geom[i], legs).any()]
    assert on and np.isfinite(d.qpos).all()
    assert min(d.contact.dist[i] for i in on) > -0.008                  # less than the cloth's own thickness
    assert d.flexvert_xpos[:, 2].max() > middle[2] + 0.05, 'the cloth is not on the thighs any more'


@pytest.mark.parametrize('gender', GENDERS)
def test_sitting_pose_is_the_same(gender):
    joints = ('j_right_elbow',)
    a, b = (scene(gender, BodySize(shape=x), joints).compile() for x in ('tubes', 'real'))
    for m in (a, b):
        SeatedPoser(gender, m, joints, size=BodySize(shape='tubes' if m is a else 'real')).apply(1.0)
    A, B = mujoco.MjData(a), mujoco.MjData(b)
    mujoco.mj_forward(a, A), mujoco.mj_forward(b, B)
    np.testing.assert_allclose(A.xpos, B.xpos, atol=1e-6)


def test_the_two_bodies_never_share_a_key():
    keys = {s.key('male') for s in SIZES + (BodySize(shape='tubes'), BodySize(shape='tubes', height_scale=0.9))}
    assert len(keys) == 5
    assert BodySize(shape='tubes').is_default('male') and not BodySize(shape='real').is_default('male')
    with pytest.raises(ValueError):
        params_for('male', BodySize(shape='tubes', legs=1.2))


def test_neck_and_shoulders_can_grow_less_than_the_belly():
    """Card 418: None leaves the body as it was."""
    def radius(size, body):
        return params_for('male', size).body(body).geoms[0].radius
    thick, shaped = BodySize(shape='real', radius_scale=1.6), BodySize(shape='real', radius_scale=1.6, neck=1.18, shoulders=1.1)
    assert params_for('male', BodySize(shape='real', radius_scale=1.6, neck=1.6, shoulders=1.6)) == params_for('male', thick)
    assert radius(shaped, 'chest') == radius(thick, 'chest')
    assert radius(shaped, 'neck') == pytest.approx(0.06 * 1.18) and radius(shaped, 'left_pecs') == pytest.approx(0.106 * 1.1)
    assert shaped.key('male') != thick.key('male')
