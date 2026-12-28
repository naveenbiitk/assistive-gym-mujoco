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


def test_sleeve_on_the_usual_body_has_room_too_and_who_had_it_keeps_the_start(real):
    """Card 531: the usual body's scene is shared, so nothing of one person may stay for the next."""
    from tools.compare import sizes, sleeve
    from tools.tuned_script import run as script
    for k in ('ASSISTIVE_BODY', 'ASSISTIVE_CHEST'):
        real.delenv(k, raising=False)
    real.setenv('ASSISTIVE_SIZES', 'usual')
    assert sizes.chosen() == 'usual'

    def begins(cond, person):
        u = sleeve.start('PR2', cond, person)[0].unwrapped
        return u, u.sim.data.qpos.copy()
    u, first = begins('posture-', 611002)                               # a woman whose arm lies 23.5 mm from the armrest
    assert room.Gaps(u).now()[0] < room.CHAIR
    _, other = begins('nominal', 611012)                                # and one with room
    script._ENVS.clear()
    real.setenv('ASSISTIVE_ROOM', 'arm')
    u, now = begins('posture-', 611002)
    chair, trunk, fore = room.Gaps(u).now()
    assert chair >= room.CHAIR and min(trunk, fore) >= room.TRUNK and not np.array_equal(first, now)
    np.testing.assert_array_equal(begins('nominal', 611012)[1], other)
    u, _ = begins('elbow bends mid-pull', 611007)                       # room at the start, 5 mm once the arm has come down
    assert u.moves_to['shoulder_x'] < 15 and min(np.subtract(room.Gaps(u).at(u.moves_to), (room.CHAIR, room.TRUNK))) >= 0
    u, _ = begins('elbow bends mid-pull', 611017)
    assert u.moves_to is None or u.human.apart['moves'] == u.moves_to   # not the last person's


def test_a_dressed_start_is_what_the_locked_plan_asks_for(monkeypatch):
    from tools.sleeve_off.run import was_on
    fine = dict(prep_n=10.0, rings_on=9, up_moved=0.4, rest_s=2.0, start_mm='30 15 15')
    assert room.faults(fine) == []
    for change, why in ((dict(prep_n=10.01), 'pressed over 10 N'), (dict(rings_on=8), 'a ring is not on'), (dict(up_moved=0.39), 'middle ring too low'), (dict(rest_s=1.9), 'no 2 s of rest'),
                        (dict(start_mm='29.9 15 15'), 'no room to the chair'), (dict(start_mm='30 14.9 15'), 'no room to the trunk'), (dict(start_mm='30 15 14.9'), 'no room to the trunk')):
        assert room.faults(dict(fine, **change)) == [why]
    assert room.faults({}) == ['stopped']
    pressed = dict(up_moved=0.7, start_why='pressed over 10 N')
    monkeypatch.setenv('ASSISTIVE_CLOTH_SKIN', 'arm, shared')
    assert not was_on(pressed) and was_on(dict(up_moved=0.7, start_why='')) and was_on(dict(up_moved=0.4))
    monkeypatch.delenv('ASSISTIVE_CLOTH_SKIN')
    assert was_on(pressed)                                              # the old simulation as it was


def test_every_press_of_the_preparation_counts():
    class Scene:
        def step(self, newtons):
            return None, 0, False, False, dict(largest_forces_newtons=(newtons, 0, 0))
    u = Scene()
    press = room.Press(u)
    u.step(80.0)                                                        # a first try that is given up counts too
    u.step(3.0)
    press.phase = 'arm'
    u.step(5.0)
    assert press.done() == dict(prep_n=80.0, prep_parts='on=80.00 arm=5.00') and 'step' not in u.__dict__


def test_an_ideal_hand_puts_the_sleeve_on_and_the_robot_stays(real):
    """Card 531, the paper's setup on the coarse sleeve. The robot's own shapes touch again afterwards, and the hand that took its place is gone."""
    from tools.sleeve_off import run as off
    from tools.thick_bodies.off import scene_new
    from tools.compare import sizes
    from tools.fair import through_arm                                  # noqa: F401
    from assistive_mujoco.envs.dressing import DressingEnv
    real.setenv('ASSISTIVE_CLOTH_SKIN', 'arm, shared')
    real.setenv('ASSISTIVE_ROOM', 'arm,sleeve')
    real.setattr(DressingEnv, 'EVERY_PHYSICS_STEP', True)
    real.setattr(DressingEnv, 'TIME_STEP', 0.0025)
    real.setattr(DressingEnv, 'N_SUBSTEPS', 40)
    u = scene_new('PR2', sizes.scene('PR2', 'nominal', 612002))
    u.reset(seed=612002)
    hooks, touch, at = list(u.sim.substep_hooks), u.sim.model.geom_contype.copy(), u.sim.data.site_xpos[u.ee_site].copy()
    press = room.Press(u)
    trail, peak, k = room.Dresser(u, 612002).dress()
    seen = press.done()
    from tools.dressing_path.ring import ring_up
    assert ring_up(u)[0] >= 0.65 and off.rings(u) == 9 and k < room.Dresser.STEPS - 1
    assert peak <= seen['prep_n'] <= room.PRESS
    assert list(u.sim.substep_hooks) == hooks and np.array_equal(u.sim.model.geom_contype, touch)
    assert np.linalg.norm(u.sim.data.site_xpos[u.ee_site] - at) < 0.01
