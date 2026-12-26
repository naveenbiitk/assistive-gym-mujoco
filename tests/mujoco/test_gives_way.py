"""The arm that gives way when the cloth pulls (card 451)."""
import numpy as np


def test_the_arm_gives_way_and_the_next_person_has_the_usual_one(monkeypatch):
    from tools.compare import gives_way, sizes, sleeve
    sizes.finer('0.005')
    monkeypatch.setenv('ASSISTIVE_ARM', 'healthy=1')
    monkeypatch.setenv('ASSISTIVE_GIVES', 'held')
    env, _, _ = sleeve.start('Jaco', 'posture-', 446000)
    u = env.unwrapped
    assert gives_way.push(u, 0)[0] < 0.05                               # it neither falls nor swings by itself
    assert all(1 < x < 8 for x in gives_way.push(u, 10))
    monkeypatch.setenv('ASSISTIVE_GIVES', '')
    env, _, _ = sleeve.start('Jaco', 'posture-', 446000)
    assert np.max(gives_way.push(env.unwrapped, 10)) < 0.05
