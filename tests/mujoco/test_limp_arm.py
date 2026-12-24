"""The limp arm and the hands that dress it (card #369): the parts whose failure would make its numbers wrong. Whole runs are in tools/limp_arm/RESULTS.md."""
import mujoco
import numpy as np
import pytest

if mujoco.__version__ != '4.2.0':
    pytest.skip('this experiment is for MuJoCo 4.2.0 only', allow_module_level=True)

from tools.limp_arm import slim
from tools.limp_arm.hands import Hands, Hold
from tools.limp_arm.robots import TORQUE, Arms
from tools.limp_arm.run import judge
from tools.limp_arm.scene import GROUPS, STEP, Scene, clip, cross, draw, frame, norm

PERSON = 1000200                                                           # a practice person whose arm hangs beside the chair


def test_people_are_drawn_from_their_number():
    a, b = draw(PERSON), draw(PERSON)
    assert a == b
    assert [draw(1000000 + k)['group'] for k in range(5)] == list(GROUPS)
    assert all(draw(1000001 + 5 * k)['thickness'] > 1.2 for k in range(5))


def test_a_limp_arm_hangs_with_its_own_weight_on_the_shoulder():
    s = Scene(draw(PERSON), cloth=False)
    s.m.opt.disableflags |= mujoco.mjtDisableBit.mjDSBL_CONTACT             # no chair and no lap to lean on
    s.settle(3.0)
    pull = [s.step() and s.now['traction'] for _ in range(200)]
    assert s.raised() < np.radians(10)
    assert np.mean(pull) == pytest.approx(s.arm_weight, rel=0.03)


def test_pressed_things_do_not_creep():
    """Without this pair of settings pressed cloth slides as if it were oiled (card #381)."""
    m = Scene(draw(PERSON)).m
    assert m.opt.cone == mujoco.mjtCone.mjCONE_ELLIPTIC and m.opt.impratio == 100


def test_the_arm_rests_against_the_trunk_and_not_in_it():
    who = draw(1000131)                                                    # thick arms, beside the chair
    deep = []
    for flesh in (0.0, 0.04):
        s = Scene({**who, 'flesh': flesh}, cloth=False)
        s.settle()
        deep.append(-mujoco.mj_geomDistance(s.m, s.d, s.m.geom('human/chest').id, s.gu, 0.3, None))
    assert deep[0] > 0.028 and deep[1] < 0.025


def test_the_sleeve_is_only_on_the_arm_when_the_whole_ring_is_round_it():
    s = Scene(draw(PERSON))
    S, E, W, H = s.arm()
    c = s.sleeve
    U = frame(S - E)

    def ring_at(x):
        points = c.vertices - c.vertices[4 * c.N_AROUND:5 * c.N_AROUND].mean(axis=0)      # the middle ring's middle is the origin
        s.d.qpos[c.qadr] = x + points @ U.T - (c.vertices - c.top + c.REFERENCE)
        mujoco.mj_kinematics(s.m, s.d)
        mujoco.mj_flex(s.m, s.d)
        return s.up()
    assert ring_at(E + 0.6 * (S - E)) == pytest.approx(0.6, abs=0.03)
    assert ring_at(E + 0.6 * (S - E) + 0.2 * U[:, 0]) == -2.0               # beside the arm


def test_the_grip_lifts_no_more_than_it_may():
    s = Hold(draw(PERSON), cloth=False)
    s.guess = s.arm_weight
    s.take()
    s.at = s.arm()[3] + [0, 0, 5.0]                                        # a place it cannot reach
    for _ in range(500):
        s.control()
        mujoco.mj_step(s.m, s.d)
    assert s.hold_force < (s.way['strong'] + 0.3) * s.arm_weight            # the cap, and the damping on top


def test_the_cup_fits_the_hand():
    for r in (0.030, 0.0349, 0.045):
        c = slim.cup(r)
        assert r < c <= r + 0.0061 and slim.opened(c) > 0


def test_the_jaws_only_count_a_hand_they_are_round():
    class Data:
        qpos = np.zeros(2)
    j = object.__new__(slim.Jaws)
    j.adr, d = [0, 1], Data()
    for wide, locked, there in ((0.02, True, True), (0.19, True, False), (-0.3, True, False), (0.02, False, False)):
        j.locked, d.qpos[:] = locked, wide
        assert j.on_hand(d) == there


def test_small_vector_helpers():
    a, b = np.array([1.0, -2.0, 0.5]), np.array([0.3, 0.4, -1.0])
    assert np.allclose(cross(a, b), np.cross(a, b)) and norm(a) == pytest.approx(np.linalg.norm(a))
    assert (clip(3, 0, 1), clip(-3, 0, 1), clip(0.5, 0, 1)) == (1, 0, 0.5)


def test_judging_a_run():
    good = dict(end='0.7', peak='9.9', traction='1.1', raised='80', why='')
    assert judge(good)['good']
    for bad in (dict(end='0.59'), dict(peak='10.1'), dict(traction='1.21'), dict(raised='91'), dict(why='hand not caught')):
        assert not judge({**good, **bad})['good']


@pytest.mark.parametrize('Way', [Hands, Arms])
def test_the_hand_is_taken_and_lifted_gently(Way):
    """The first half of a run: the slim hand catches the hand and frees the arm."""
    class Enough(Exception):
        pass

    def watch(s):
        if s.stage == 'lift the arm' and s.d.time > h.lifted + 3.0:
            raise Enough
        if s.stage != 'lift the arm':
            h.lifted = s.d.time
    h = Way({**draw(PERSON)}, watch=watch, think=0)
    z = h.arm()[3][2]
    with pytest.raises(Enough):
        h.run()
    assert np.linalg.norm(h.arm()[3] - h.slim_at()[0]) < 0.02               # in the cup
    assert h.arm()[3][2] > z + 0.03
    assert h.peak['robot'] < 10 and h.peak['cloth'] < 10
    assert h.peak['traction'] < 1.2 * h.arm_weight
    if Way is Arms:
        assert (np.abs(h.d.ctrl[h.a.act]) <= TORQUE + 1e-9).all() and h.a.tried.max() < 1 and h.b.tried.max() < 1
        assert max(h.a.fast.max(), h.b.fast.max()) < 1                      # no joint faster than KUKA's data sheet allows
    assert h.m.opt.timestep == STEP
