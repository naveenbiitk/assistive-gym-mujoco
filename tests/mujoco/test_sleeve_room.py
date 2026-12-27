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


def on(robot, cond, person):
    from tools.compare import sizes, sleeve
    sizes.choose('sleeve on', 'real')
    return sleeve.start(robot, cond, person)[0].unwrapped


def test_sleeve_on_the_arm_is_held_with_room(real):
    real.setenv('ASSISTIVE_ROOM', 'arm')
    u = on('PR2', 'nominal', 604052)                                    # an arm of 68 mm that lies against the trunk
    assert u.human.apart['change'] and min(np.subtract(room.Gaps(u).at({}), (room.CHAIR, room.TRUNK))) >= -0.001


def test_sleeve_on_the_own_movement_stops_where_the_sleeve_has_room(real):
    u = on('PR2', 'elbow bends mid-pull', 604047)                       # room at the start, none once the arm has come down
    assert u.moves_to is None and u.asked_move == dict(shoulder_x=15, elbow=-15)
    first, usual = u.sim.data.qpos.copy(), room.Gaps(u).at(u.asked_move)
    assert usual[1] < 0
    from tools.tuned_script import run as script
    script._ENVS.clear()
    real.setenv('ASSISTIVE_ROOM', 'arm')
    u = on('PR2', 'elbow bends mid-pull', 604047)
    np.testing.assert_array_equal(u.sim.data.qpos, first)               # the start had room: nothing changes there
    assert 0 <= u.moves_to['shoulder_x'] < 15 and u.moves_to['elbow'] == -15
    assert min(np.subtract(room.Gaps(u).at(u.moves_to), (room.CHAIR, room.TRUNK))) >= -0.001
    u.iteration = 150
    u.update_human_targets()
    h = u.human
    held = dict(zip((j.replace('j_left_', '') for j in h.live_joints), np.degrees(u.sim.data.ctrl[h.actuators] - h.target_angles)))
    assert held['shoulder_x'] == pytest.approx(u.moves_to['shoulder_x'], abs=0.01) and held['elbow'] == pytest.approx(-15, abs=0.01)
