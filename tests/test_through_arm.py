"""The fast sum gives what the slow one gives (card 512)."""
import numpy as np


def test_all_pieces_at_once_is_the_same_as_one_by_one():
    from tools.dressing_path.ring import through as slow
    from tools.fair.through_arm import through as fast
    r, hits = np.random.default_rng(512), 0
    for _ in range(400):
        a = np.linspace(0, 2 * np.pi, 13)[:-1]
        loop = np.stack([0.1 * np.cos(a), 0.1 * np.sin(a), 0 * a], axis=1) + r.normal(scale=0.03, size=(12, 3))
        line = np.cumsum(np.vstack([r.normal(scale=0.05, size=3) - [0, 0, 0.2], r.normal(scale=0.1, size=(3, 3)) + [0, 0, 0.13]]), axis=0)
        (n, at), (m, more) = slow(loop, line), fast(loop, line)
        assert n == m and [k for k, _ in at] == [k for k, _ in more] and np.allclose([t for _, t in at], [t for _, t in more])
        hits += bool(at)
    assert hits > 100
