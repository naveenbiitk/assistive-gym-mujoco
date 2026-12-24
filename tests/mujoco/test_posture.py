"""Another posture of the robot's arm for the pull of the sleeve (hub card #413)."""
import numpy as np
import pytest

pytest.importorskip('mujoco')


def scene(person, robot, cond, method='posture=plan'):
    from tools.compare import sleeve
    env, way, _ = sleeve.start(robot, cond, person, method)
    u = env.unwrapped
    return u, sleeve.method(method, u, way, person)


def test_cost_of_a_posture():
    from tools.posture.plan import cost
    far = np.array([0.08, 0.08, 0.03, 0.02])
    assert cost(far) == 0
    assert 0 < cost(far - [0.05, 0, 0, 0]) < 1 < cost(far - [0.065, 0, 0, 0]) < cost(far - [0.09, 0, 0, 0])
    assert cost(far - [0, 0, 0, 0.02]) > 20                             # the arm would touch itself or the wheelchair


def test_a_chain_from_the_shoulder_keeps_away_where_the_script_would_touch():
    from tools.posture.method import path_ahead
    u, m = scene(451128, 'Panda', 'posture+')                           # a practice person: the script's arm would press
    q, arm = u.sim.data.qpos[u.robot_qadr].copy(), m.arm
    arm.see()
    H, G, P, now = path_ahead(u, m.t, arm)
    assert now[:, :-2].min() < 0.0 and (np.diff(P) > 0).all()
    H = H[G > 0.5]
    _, before, way, rooms = m.planner.from_the_end(q, H, np.array([0, -1.0, 0]))
    assert rooms[:, :-2].min() > 0.02 and len(way) == len(H)
    assert np.allclose(before[0], q) and np.abs(np.diff(before, axis=0)).max() < 0.6
    for x, h in zip(way, H):
        arm.set(x)
        assert np.linalg.norm(arm.at() - h) < 0.005
    assert np.array_equal(q, u.sim.data.qpos[u.robot_qadr])             # planning moves nothing in the scene


def test_where_the_way_is_free_it_is_the_script():
    runs = []
    for name in ('script', 'posture=plan'):
        u, m = scene(446002, 'PR2', 'posture-', name)
        Q = []
        for _ in range(70):
            u.step(np.clip(m.action(), -1, 1))
            Q.append(u.sim.data.qpos[u.robot_qadr].copy())
        runs.append(np.array(Q))
    assert m.log['plans'] == 0 and np.array_equal(*runs)
