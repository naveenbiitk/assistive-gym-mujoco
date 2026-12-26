"""The arm that gives way (card 451): an elbow that bends by itself during the pull bends there too, and the next person gets the usual arm back."""
import os

import numpy as np
import pytest

pytest.importorskip('mujoco')


def bend(u):
    x = u.sim.data.xpos
    a, b = x[u.shoulder_id] - x[u.elbow_id], x[u.wrist_id] - x[u.elbow_id]
    return 180 - np.degrees(np.arccos(a @ b / np.linalg.norm(a) / np.linalg.norm(b)))


@pytest.mark.parametrize('kind', ['', 'held', 'relaxed'])
def test_the_elbow_still_bends_by_itself(monkeypatch, kind):
    from tools.compare import sleeve
    for k, v in dict(ASSISTIVE_FRICTION='true', ASSISTIVE_ARM='healthy=1', ASSISTIVE_GIVES=kind).items():
        monkeypatch.setenv(k, v)
    env, _, _ = sleeve.start('Jaco', 'elbow bends mid-pull', 446006)
    u, before = env.unwrapped, bend(env.unwrapped)
    for _ in range(110):
        env.step(np.zeros(u.action_robot_len, np.float32))
    assert 13 < bend(u) - before < 17
    os.environ['ASSISTIVE_GIVES'] = ''
    sleeve.start('Jaco', 'elbow bends mid-pull', 446006)
    assert 'update_human_targets' not in u.__dict__
