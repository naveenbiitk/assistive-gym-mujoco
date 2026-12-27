"""The base of a robot on the wheelchair goes aside where the person's hand would come down on it, and only there (card 441, tools/sleeve_off/stand.py)."""
import numpy as np

from tools.sleeve_off import run as off
from tools.sleeve_off import stand

LOW, PRESSED, FREE = off.ARMS['low'], 562286, 446046                    # used people: a hand that lay on the Jaco's first link with 27 N, and one with room


def start(person, delta=LOW, robot='Jaco'):
    u, row = off.scene(robot, 'nominal'), {}
    clear = stand.Clear(u, delta, person, row)
    clear.start(lambda: u.reset(seed=person))
    return u, row, clear


def test_the_base_goes_aside_and_comes_back():
    u, row, clear = start(PRESSED)
    b, usual = u.robot.base_id, type(u).robot_base_pose(u.robot)[0]
    assert row['stand_room'] < 0 and 0 < row['stand_moved'] <= 20
    moved = u.sim.model.body_pos[b] - usual
    assert np.allclose(100 * moved, row['stand_moved'] * np.array(stand.WAYS[row['stand_way']]), atol=0.1)
    assert clear.room() >= stand.LEAST                                  # with the posture the robot really starts in
    clear.aside()                                                       # as at a second reset: it does not move twice
    assert np.allclose(u.sim.model.body_pos[b] - usual, moved)
    clear.back()
    assert np.array_equal(u.sim.model.body_pos[b], usual)


def test_nobody_else_starts_differently():
    u = off.scene('Jaco', 'nominal')
    u.reset(seed=FREE)
    before = u.sim.data.qpos.copy(), u.sim.data.ctrl.copy(), u.sim.model.body_pos.copy()
    u, row, _ = start(FREE)
    assert row['stand_moved'] == 0 and row['stand_room'] > 100 * stand.LEAST
    for a, b in zip(before, (u.sim.data.qpos, u.sim.data.ctrl, u.sim.model.body_pos)):
        assert np.array_equal(a, b)


def test_the_posture_it_starts_in_counts():
    """The Panda's second link stands up straight before the robot has taken its start; that is not where it will be."""
    _, row, _ = start(446008, robot='Panda')
    assert row['stand_moved'] == 0 and row['stand_room'] > 5


def test_it_can_be_switched_off(monkeypatch):
    monkeypatch.setenv('ASSISTIVE_STAND', 'fixed')
    u, row, _ = start(PRESSED)
    assert not row and np.array_equal(u.sim.model.body_pos[u.robot.base_id], type(u).robot_base_pose(u.robot)[0])


def test_the_look_at_the_lowered_arm_leaves_the_scene_as_it_was():
    u = off.scene('Jaco', 'nominal')
    u.reset(seed=FREE)
    d = u.sim.data
    before = d.qpos.copy(), d.geom_xpos.copy(), d.geom_xmat.copy()
    stand.room(u, stand.postures(u, LOW), stand.told(FREE), (0.1, 0.0, 0.0))
    assert np.array_equal(before[0], d.qpos)
    assert np.allclose(before[1], d.geom_xpos) and np.allclose(before[2], d.geom_xmat)
