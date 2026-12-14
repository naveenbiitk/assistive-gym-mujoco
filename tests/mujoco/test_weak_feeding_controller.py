import numpy as np
import pytest

from tools.benchmark_weak_feeding import damped_action, evaluate


def test_damped_controller_bounds_singular_solve():
    jp = np.eye(3, 7)
    zeros = np.zeros_like(jp)
    a = damped_action(jp, zeros, np.ones(3), np.zeros(3), .05)
    assert np.isfinite(a).all()
    assert 0 < np.linalg.norm(a) <= .82 + 1e-12
    assert np.all(a[:3] > 0)
    np.testing.assert_array_equal(a[3:], np.zeros(4))
    np.testing.assert_array_equal(
        damped_action(zeros, zeros, np.ones(3), np.ones(3), .05), np.zeros(7))


@pytest.mark.parametrize('robot', ['Jaco', 'Sawyer'])
def test_original_feeding_task_step_and_seed_repeatability(robot):
    r, = evaluate(robot, 152002, 1)
    s, = evaluate(robot, 152002, 1)
    assert r == s
    assert 0 <= r[2] <= 8
    assert r[1] == int(r[2] >= 6)
    assert np.isfinite(r[:-1]).all()
