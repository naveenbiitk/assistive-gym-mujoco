"""Foreseeing the force of the sleeve (hub card #391)."""
import numpy as np
import pytest

pytest.importorskip('mujoco')


def scene(person=446003, robot='Panda', cond='posture-'):
    from tools.compare import sleeve
    env, way, _ = sleeve.start(robot, cond, person)
    return env.unwrapped, way


def test_choose_keeps_the_script_until_it_is_risky():
    from tools.foresee.look import choose
    way = np.array([0.02, 0.05, 0.01])
    assert choose(np.array([1.0, 0.0, 0.0]), way, 8.0, careful=True) == 0          # safe: the script's own, though another goes further
    assert choose(np.array([9.0, 1.0, 1.0]), way, 8.0, careful=True) == 1          # risky: the furthest of the safe ones
    assert choose(np.array([9.0, 12.0, 8.5]), way, 8.0, careful=True) == 2         # none is safe: the gentlest


def test_small_controller():
    from tools.foresee.method import by_joints
    q = np.full((8, 2), 0.05)
    assert by_joints(q, 0.02) == 0
    q[0] = 0.01
    q[1, 0] = 0.06
    assert by_joints(q, 0.02) == 1                                      # the most room of those that go on
    q[[1, 2, 3, 4, 7]] = 0.0
    assert by_joints(q, 0.02) == 5                                      # none goes on: it waits


def test_looking_ahead_leaves_no_trace_and_foretells_exactly():
    from tools.foresee.moves import MOVES, Ahead, mover, place
    forces = []
    for look in (False, True):
        u, way = scene()
        t, F = mover(u, way, 446003), []
        for k in range(60):
            if look and k == 45:
                a = Ahead(u, t)
                a.keep()
                ahead = [a.follow(m) for m in range(len(MOVES))]
                t.move = 0
            u.step(np.clip(t.action(), -1, 1))
            F.append((u.cloth_force_newtons, u.robot_force_newtons, place(u, t.wrong)))
        forces.append(np.array(F))
    assert np.array_equal(*forces)
    assert np.array_equal(ahead[0], forces[0][45:55])


def test_network_learns_and_comes_back_from_its_file(tmp_path):
    from tools.foresee.net import Many, Net, goals
    g = np.random.default_rng(0)
    X = g.normal(size=(6000, 6)).astype(np.float32)
    F = np.zeros((6000, 10, 3))
    F[..., 0] = 4 * np.exp(X[:, :1])
    net = Many([Net(6, 32).fit(X, goals(F, np.zeros(6000)), 30, batch=128)])
    assert np.mean((net(X)['over'][:, 1] > 0.5) == (F[:, 0, 0] > 10)) > 0.95
    net.save(tmp_path / 'net.npz')
    assert np.allclose(Many.load(tmp_path / 'net.npz')(X)['force'], net(X)['force'])
