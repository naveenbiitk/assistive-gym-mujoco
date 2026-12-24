"""The arm, chin and edge finders of card 394 on made-up points; no picture is drawn."""
import numpy as np

from tools.by_sight.arm import FORE, R_FORE, R_HAND, R_UPPER, SEAT, UPPER, Arm
from tools.by_sight.bed import edge, head

EYE = np.array([0.75, -0.75, 1.15])


def bar(a, b, r, n, rng):
    """Points on the side of a round bar that the camera sees."""
    t, w = rng.random(n), rng.uniform(0, 2 * np.pi, n)
    along = (b - a) / np.linalg.norm(b - a)
    u = np.cross(along, [0, 0, 1.0] if abs(along[2]) < 0.9 else [1.0, 0, 0])
    u /= np.linalg.norm(u)
    N = np.cos(w)[:, None] * u + np.sin(w)[:, None] * np.cross(along, u)
    P = a + t[:, None] * (b - a) + r * N
    return P[((EYE - P) * N).sum(1) > 0]


class Agrees:
    """A camera that contradicts nothing."""
    at = EYE, None

    def there(self, Q, slack=0.02):
        return np.zeros(len(Q))


def person(rng, elbow=(0.03, 0.0, 0.01), size=1.05):
    S = SEAT[0] + [0.01, 0, 0.01]
    E = SEAT[1] + elbow
    E = S + size * UPPER * (E - S) / np.linalg.norm(E - S)
    d = np.array([0.1, -1.0, 0.1])
    W = E + size * FORE * d / np.linalg.norm(d)
    hand = W + size * R_HAND * d / np.linalg.norm(d)
    ball = rng.normal(size=(600, 3))
    ball = hand + size * R_HAND * ball / np.linalg.norm(ball, axis=1)[:, None]
    ball = ball[((EYE - ball) * (ball - hand)).sum(1) > 0]
    return np.array([S, E, W]), [bar(S, E, size * R_UPPER, 1200, rng), bar(E, E + 0.88 * (W - E), size * R_FORE, 1200, rng), ball]


def test_the_arm_is_found_and_followed_when_the_elbow_is_hidden():
    rng, arm = np.random.default_rng(0), Arm()
    true, parts = person(rng)
    x = arm.look(np.vstack(parts) + rng.normal(0, 0.002, (sum(map(len, parts)), 3)), np.zeros((0, 3)), Agrees())
    assert np.linalg.norm(x - true, axis=1).max() < 0.02
    for k in range(6):                                                   # then the elbow and all that is near it goes out of sight
        P = np.vstack(parts)
        x = arm.look(P[np.linalg.norm(P - true[1], axis=1) > 0.09], np.zeros((0, 3)), Agrees())
    assert np.linalg.norm(x - true, axis=1).max() < 0.02


def test_nothing_seen_keeps_the_last_arm():
    rng, arm = np.random.default_rng(1), Arm()
    _, parts = person(rng)
    before = arm.look(np.vstack(parts), np.zeros((0, 3)), Agrees())
    after = arm.look(np.zeros((0, 3)), np.zeros((0, 3)), Agrees())
    assert np.linalg.norm(after - before, axis=1).max() < 0.01


def test_chin_line_is_where_the_neck_begins():
    rng = np.random.default_rng(2)
    y = rng.uniform(0.25, 0.68, 6000)
    neck = y < 0.50
    P = np.column_stack([rng.uniform(-0.23, -0.17, 6000), y, np.where(neck, rng.uniform(0.86, 0.92, 6000), rng.uniform(0.86, 0.99, 6000))])
    x, chin, jaw = head(P, 0.4)
    assert jaw and abs(chin - 0.50) < 0.012 and abs(x + 0.14) < 0.02
    assert head(P[:30], 0.4) is None


def test_edge_is_the_furthest_cloth_near_the_hands():
    rng = np.random.default_rng(3)
    Q = np.column_stack([rng.uniform(-0.3, 0.0, 4000), rng.uniform(-0.5, 0.30, 4000), np.full(4000, 1.0)])
    X, Y = edge(Q, -0.2, -0.1, hands=0.33)
    assert len(X) >= 5 and np.abs(Y - 0.32).max() < 0.02                  # the camera loses the last 2 cm at an edge
    assert len(edge(Q, -0.2, -0.1, hands=0.6)[0]) == 0                    # nothing within reach of the hands: hidden
