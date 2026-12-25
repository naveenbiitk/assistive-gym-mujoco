"""A planned posture of the robot's arm before it takes a sleeve off, and the gripper watched (hub card #419)."""
import json
import os
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

pytest.importorskip('mujoco')


def scene(robot, person=446000):
    from tools.sleeve_off import run as off
    u = off.scene(robot, 'nominal')
    u.reset(seed=person)
    return u


@pytest.mark.parametrize('robot', ['Panda', 'Baxter'])
def test_the_quick_rooms_are_the_exact_ones(robot):
    from tools.posture.off import QuickArm, error_of
    from tools.posture.plan import Arm
    u, rng = scene(robot), np.random.default_rng(0)
    quick, slow = QuickArm(u, error_of(1)), Arm(u, error_of(1))
    q = u.sim.data.qpos[u.robot_qadr].copy()
    for _ in range(60):
        x = np.clip(q + rng.normal(0, 0.8, len(q)), slow.lo, slow.hi)
        quick.set(x), slow.set(x)
        a, b = quick.room(), slow.room(hand=0.05)
        assert np.allclose(a[:-1], b[:-1]) and (a[-1] > 0) == (b[-1] > 0)


def test_it_plans_where_the_arm_would_touch_and_presses_nobody():
    """In a process of its own: the friction is read when a scene is built, and scenes that earlier tests built stay in memory with the old one."""
    code = 'import json; from tools.posture.off import episode; print(json.dumps(episode("Panda", "bent", "plan", 510053)))'      # a practice person: the script's arm presses with 43 N
    root = Path(__file__).parents[2]
    out = subprocess.run([sys.executable, '-c', code], cwd=root, env=dict(os.environ, ASSISTIVE_FRICTION='true', PYTHONPATH=str(root)), capture_output=True, text=True, timeout=600)
    assert out.returncode == 0, out.stderr
    r = json.loads(out.stdout.splitlines()[-1])
    assert not r['error'] and r['asked'] < 2 and r.get('found') == 1, r
    assert r['room'] > 2 and r['off_robot_n'] == 0 and r['rings_left'] == 0, r


def test_the_common_command_knows_it():
    from tools.compare.others import jobs
    assert len(jobs('sleeve off', ['script', 'posture=plan'], [446000])) == 2


def test_the_hand_counts_from_its_own_distance():
    from tools.posture.plan import cost
    near = np.array([0.08, 0.08, 0.02, 0.02])                           # the gripper 2 cm away
    assert cost(near) == 0 < cost(near, near=0.03)
