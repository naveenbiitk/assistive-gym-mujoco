"""Hub card 522: room for the sleeve between a lowered arm and the trunk or the wheelchair, and a sleeve that fits the arm."""
import numpy as np
import pytest

from tools.sleeve_off import room


@pytest.fixture
def real(monkeypatch):
    for k, v in dict(ASSISTIVE_SIZES='real', ASSISTIVE_BODY='real', ASSISTIVE_CHEST='measured', ASSISTIVE_FRICTION='true', ASSISTIVE_WRIST='measured').items():
        monkeypatch.setenv(k, v)
    monkeypatch.delenv('ASSISTIVE_ROOM', raising=False)
    from tools.tuned_script import run as script
    script._ENVS.clear()
    yield monkeypatch
    script._ENVS.clear()


def seated(robot, person):
    from tools.compare import sizes, sleeve
    from tools.tuned_script import run as script
    name = sizes.scene(robot, 'nominal', person)
    env, _, _ = sizes.begin(robot, name, sleeve.OURS + '|healthy=1', person, script.HAND)
    return env.unwrapped


def test_without_the_switch_nothing_changes(monkeypatch):
    monkeypatch.delenv('ASSISTIVE_ROOM', raising=False)
    asked = dict(shoulder_x=25)
    assert room.free(None, asked) is asked and room.width(0.07, 0.075) == 1.0
    monkeypatch.setenv('ASSISTIVE_ROOM', 'arms')
    with pytest.raises(AssertionError):
        room.wanted('arm')


@pytest.mark.parametrize('mm, times', [(43, 1.0), (54, 1.0), (56, 1.15), (66, 1.15), (68, 1.3), (95, 1.45)])
def test_the_smallest_sleeve_that_is_wide_enough(monkeypatch, mm, times):
    monkeypatch.setenv('ASSISTIVE_ROOM', 'sleeve')
    assert room.width(mm / 1000, 0.075) == times


def test_a_lowered_arm_stops_where_the_sleeve_has_room(real):
    from tools.sleeve_off.run import ARMS
    real.setenv('ASSISTIVE_ROOM', 'arm')
    u, asked, row = seated('Baxter', 612015), ARMS['bent and low'], {}      # a man with an arm of 5 cm radius: 152 N before the robot comes
    d = u.sim.data
    before = d.qpos.copy(), d.geom_xpos.copy(), u.sim.model.geom_size.copy()
    chair, trunk = room.Gaps(u).at(asked)
    assert trunk < 0.005
    now = room.free(u, asked, row)
    assert now['elbow'] == asked['elbow'] and 0 <= now['shoulder_x'] < asked['shoulder_x'] and 'pecs_y' not in now
    chair, trunk = room.Gaps(u).at(now)
    assert chair >= room.CHAIR and trunk >= room.TRUNK
    for a, b in zip(before, (d.qpos, d.geom_xpos, u.sim.model.geom_size)):
        np.testing.assert_array_equal(a, b)
    assert room.free(u, {}) == {}                                       # the arm as it was held has room: nothing changes


def test_the_sleeve_fits_the_arm_that_the_scene_has(real):
    from tools.compare import sizes
    from tools.tuned_script.run import arm_radius
    real.setenv('ASSISTIVE_ROOM', 'sleeve')
    u = seated('PR2', 612007)
    assert abs(arm_radius(u) - sizes.arm_of(612007)) < 0.001
    assert sizes.fitting(612007) == 1.15 and u.sleeve.CUFF_RADIUS == pytest.approx(1.15 * 0.075)
    from tools.thick_arms.hand import two_grips
    assert two_grips('PR2', sizes.scene('PR2', 'nominal', 612007)).unwrapped.sleeve_class.CUFF_RADIUS == pytest.approx(1.15 * 0.075)
