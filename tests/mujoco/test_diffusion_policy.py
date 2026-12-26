"""The hand-written network of the Diffusion Policy (hub card #393): its gradients are right, it learns two ways of doing a thing, a saved network says the same."""
import numpy as np

from tools.diffusion.learn import loss_of, train
from tools.diffusion.net import TIME, Body, Net, schedule


def test_gradients_against_small_steps():
    rng = np.random.default_rng(0)
    x, y, on = rng.normal(size=(7, 10)), rng.uniform(-1, 1, (7, 12)), (rng.random((7, 12)) > 0.2) * 1.0
    for kind, says in (('chunk', 'plan'), ('diffusion', 'noise'), ('diffusion', 'plan')):
        b = Body(10 + (TIME + 12 if kind == 'diffusion' else 0), 16, 2, 12, rng)
        b.w, b.g = b.w.astype(float), np.zeros(len(b.w))
        b.look()

        def loss(back=False):
            return loss_of(b, kind, x, y, on, np.random.default_rng(3), schedule().astype(float), back, says)
        loss(True)
        g = b.g.copy()
        for i in rng.choice(len(b.w), 60, replace=False):
            was, d = b.w[i], 1e-5
            b.w[i] = was + d
            up = loss()
            b.w[i] = was - d
            assert abs((up - loss()) / (2 * d) - g[i]) < 1e-6
            b.w[i] = was


def two_ways(n=40, steps=30):
    """The same senses, but half of the runs go left and half go right."""
    clock = np.arange(steps, dtype=np.float32)[:, None] / steps
    return [('a', i, clock, np.full((steps, 1), 1.0 if i % 2 else -1.0, np.float32)) for i in range(n)]


def test_diffusion_keeps_both_ways_where_copying_takes_the_middle(tmp_path):
    small = dict(steps=600, width=32, depth=1, size=64, log=lambda *a, **k: None)
    obs, rng = np.full((40, 1), 0.5, np.float32), np.random.default_rng(1)
    copy, net = train(two_ways(), 'chunk', **small), train(two_ways(), 'diffusion', says='plan', **small)
    assert np.abs(copy.plans('a', obs, rng)).mean() < 0.5
    got = net.plans('a', obs, rng)[:, 0, 0]
    assert np.abs(got).mean() > 0.7 and 5 < (got > 0).sum() < 35
    net.save(tmp_path / 'net.npz')
    again = Net.load(str(tmp_path / 'net.npz'))
    a, b = (n.plans('a', obs, np.random.default_rng(2)) for n in (net, again))
    np.testing.assert_allclose(a, b, atol=1e-6)
