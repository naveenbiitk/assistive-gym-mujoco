import numpy as np

from tools.benchmark_weak_dressing import damped_action


def test_dressing_cartesian_solve_is_bounded_directional_and_handles_zero_rank():
    jac = np.eye(3, 7)
    scale = .01
    action = damped_action(jac, np.array([.1, -.1, 0]), scale)
    assert 0 < np.linalg.norm(action) <= .95 + 1e-12
    assert action[0] > 0 and action[1] < 0
    np.testing.assert_array_equal(action[2:], np.zeros(5))
    np.testing.assert_array_equal(damped_action(0 * jac, np.ones(3), scale), np.zeros(7))
