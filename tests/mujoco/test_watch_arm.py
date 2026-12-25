"""The small solver behind the watcher of the robot's arm (card 426, tools/dressing_path/watch.py)."""
import numpy as np

from tools.dressing_path.watch import smallest


def test_leaves_a_movement_that_is_allowed():
    x0 = np.array([0.1, -0.2, 0.3])
    assert np.allclose(smallest(x0, np.eye(3), np.eye(3), np.full(3, -1.0)), x0)


def test_changes_as_little_as_needed():
    # straight at the person with 0.3, only 0.1 is allowed; the movement along the person stays
    x = smallest(np.array([-0.3, 0.2]), np.eye(2), np.array([[1.0, 0.0]]), np.array([-0.1]))
    assert np.allclose(x, [-0.1, 0.2], atol=1e-5)


def test_the_joint_that_costs_less_gives_way():
    # both joints bring the link nearer; the first one also moves the hand, so it is dear
    x = smallest(np.array([-0.2, -0.2]), np.diag([100.0, 1.0]), np.array([[1.0, 1.0]]), np.array([0.0]))
    assert x.sum() > -1e-5 and abs(x[0] + 0.2) < 0.01 < abs(x[1] + 0.2)


def test_limits_that_cannot_all_be_kept_do_not_blow_up():
    x = smallest(np.zeros(2), np.eye(2), np.array([[1.0, 0.0], [-1.0, 0.0]]), np.array([0.01, 0.01]))
    assert np.isfinite(x).all() and np.abs(x).max() < 1.0
