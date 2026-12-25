"""The largest force inside a robot step (card 389): counted when asked for, and nothing about the run changes."""
import numpy as np
import pytest

pytest.importorskip('mujoco')


def drive(every, monkeypatch):
    from assistive_mujoco.envs.dressing import DressingEnv
    from tools.sleeve_off import run as off
    monkeypatch.setattr(DressingEnv, 'EVERY_PHYSICS_STEP', every)
    u, out = off.scene('Jaco', 'nominal'), []
    u.reset(seed=446000)
    rng = np.random.default_rng(0)
    for _ in range(25):
        info = u.step(rng.uniform(-1, 1, u.action_robot_len))[4]
        out.append((info['total_force_on_human_newtons'], info['cloth_force_on_human_newtons'], u.robot_force_newtons, *info['largest_forces_newtons'], *u.sim.data.qpos[u.robot_qadr]))
    return np.array(out)


def test_it_only_looks(monkeypatch):
    end, every = drive(False, monkeypatch), drive(True, monkeypatch)
    assert np.array_equal(end[:, 3:6], end[:, :3])                      # without it: the end of the robot step, as before
    assert np.array_equal(end[:, :3], every[:, :3]) and np.array_equal(end[:, 6:], every[:, 6:])
    assert (every[:, 3:6] >= end[:, :3]).all() and (every[:, 3] > end[:, 0]).any()
