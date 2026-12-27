"""Sleeve on: the foot of a robot on the wheelchair goes out of the way of an arm that bends further, and only there (card 505, tools/dressing_path/base.py)."""
import numpy as np
import pytest

from tools.compare import sizes, sleeve
from tools.dressing_path import base
from tools.dressing_path.run import ROBOTS, SIX

PRESSED, FREE, PANDA = 562286, 446021, 446003                          # used people: a hand that lay on the Jaco's first link, one with room, and one with a Panda


def begin(person, monkeypatch, asked):
    monkeypatch.setenv('ASSISTIVE_ARM', asked)
    monkeypatch.setenv('ASSISTIVE_SIZES', 'usual')
    env, way, _ = sleeve.start(ROBOTS[person % 5], SIX[person // 5 % 6], person)
    return env.unwrapped, way


def place(u):
    return u.sim.model.body_pos[u.robot.base_id] - type(u).robot_base_pose(u.robot)[0]


def test_the_base_goes_out_of_the_way(monkeypatch):
    u, _ = begin(PRESSED, monkeypatch, '')
    before = place(u)
    u, _ = begin(PRESSED, monkeypatch, 'clear=1')
    r = u.base_row
    assert r['base_room'] < 100 * base.stand.LEAST and r['base_after'] >= 100 * base.stand.ENOUGH - 0.1
    assert np.allclose(100 * (place(u) - before), r['base_moved'] * np.array(base.stand.WAYS[r['base_way']]), atol=0.1)      # on top of what ``fit`` does
    assert base.beside(u, base.foot(u)[1]) >= base.FREE
    u, _ = begin(PRESSED, monkeypatch, '')                              # and the next scene without the check has it back
    assert np.array_equal(place(u), before)


def test_the_control_goes_as_far_the_wrong_way(monkeypatch):
    u, _ = begin(PRESSED, monkeypatch, 'clear=1')
    right = dict(u.base_row)
    u, _ = begin(PRESSED, monkeypatch, 'clear=2')
    assert u.base_row['base_moved'] == right['base_moved'] and u.base_row['base_after'] < 100 * base.stand.LEAST


@pytest.mark.parametrize('person', (FREE, PANDA))
def test_nobody_else_starts_differently(person, monkeypatch):
    u, _ = begin(person, monkeypatch, '')
    before = u.sim.data.qpos.copy(), u.sim.data.ctrl.copy(), u.sim.model.body_pos.copy()
    u, _ = begin(person, monkeypatch, 'clear=1')
    assert u.base_row['base_moved'] == 0
    for a, b in zip(before, (u.sim.data.qpos, u.sim.data.ctrl, u.sim.model.body_pos)):
        assert np.array_equal(a, b)


def test_a_robot_that_stands_beside_the_chair_is_not_asked(monkeypatch):
    u, _ = begin(446000, monkeypatch, 'clear=1')
    assert u.robot.placement != 'wheelchair' and u.base_row == {}
