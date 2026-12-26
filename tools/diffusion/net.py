"""One body of network for all learned methods of card 393, in plain numpy: training by hand-written gradients, no torch needed.

Three kinds, all with the same senses, the same data, the same body (residual blocks: layer norm, linear, SiLU, linear):
  one        plain copying: the script's next order
  chunk      plain copying: the script's next 16 orders at once
  diffusion  Diffusion Policy (Chi and others 2023, arXiv 2303.04137): learns to take noise off a plan of 16 orders; a plan starts as pure noise and is cleaned in 16 steps (DDIM, from 100 steps of
             training, cosine schedule). The paper's own networks are a 1D U-Net and a transformer; here the residual body stands in their place.
"""
import json

import numpy as np

PLAN, NOISES, CLEAN, TIME = 16, 100, 16, 32


def schedule(n=NOISES):
    """Share of the signal left after k+1 steps of noise (squared cosine)."""
    f = lambda t: np.cos((t + 0.008) / 1.008 * np.pi / 2) ** 2                                           # noqa: E731
    beta = np.minimum(1 - f(np.arange(1, n + 1) / n) / f(np.arange(n) / n), 0.999)
    return np.cumprod(1 - beta).astype(np.float32)


def clock(k):
    """The step of the noise as 32 waves."""
    w = np.exp(-np.log(10000.0) * np.arange(TIME // 2) / (TIME // 2 - 1))
    a = np.asarray(k, np.float32)[:, None] * w[None].astype(np.float32)
    return np.concatenate([np.sin(a), np.cos(a)], 1).astype(np.float32)


class Body:
    """All weights in one flat row (``w``), each layer looks into it; ``g`` is the same for the gradients."""

    def __init__(self, n_in, width, depth, n_out, rng=None):
        self.shape, self.depth = (n_in, width, depth, n_out), depth
        parts = [('in', (width, n_in)), ('in_b', (width,))]
        for i in range(depth):
            parts += [('n%d' % i, (width,)), ('n%d_b' % i, (width,)), ('a%d' % i, (width, width)), ('a%d_b' % i, (width,)), ('c%d' % i, (width, width)), ('c%d_b' % i, (width,))]
        parts += [('n', (width,)), ('n_b', (width,)), ('out', (n_out, width)), ('out_b', (n_out,))]
        self.where, at = {}, 0
        for name, s in parts:
            self.where[name] = at, s
            at += int(np.prod(s))
        self.w, self.g = np.zeros(at, np.float32), np.zeros(at, np.float32)
        self.look()
        rng = rng or np.random.default_rng(0)
        for name, s in parts:
            if len(s) == 2:                                             # as torch does it
                self.W[name][:] = rng.uniform(-1, 1, s) / np.sqrt(s[1])
            elif not name.endswith('_b'):
                self.W[name][:] = 1

    def look(self):
        self.W = {k: self.w[a:a + int(np.prod(s))].reshape(s) for k, (a, s) in self.where.items()}
        self.G = {k: self.g[a:a + int(np.prod(s))].reshape(s) for k, (a, s) in self.where.items()}

    @staticmethod
    def silu(x):
        s = 1 / (1 + np.exp(-np.clip(x, -30, 30)))
        return x * s, s

    def forward(self, x, keep=False):
        W, K = self.W, {}

        def norm(name, x):
            d = x - x.mean(1, keepdims=True)
            r = 1 / np.sqrt((d * d).mean(1, keepdims=True) + 1e-5)
            z = d * r
            K[name] = z, r
            return z * W[name] + W[name + '_b']
        h = x @ W['in'].T + W['in_b']
        K['in'] = x, h
        h, s = self.silu(h)
        K['in_s'] = s
        for i in range(self.depth):
            n = norm('n%d' % i, h)
            m = n @ W['a%d' % i].T + W['a%d_b' % i]
            y, s = self.silu(m)
            K['b%d' % i] = n, m, s, y
            h = h + y @ W['c%d' % i].T + W['c%d_b' % i]
        n = norm('n', h)
        K['out'] = n
        self.K = K if keep else None
        return n @ W['out'].T + W['out_b']

    def backward(self, e):
        """``e``: the loss's gradient at the output. Fills ``g``."""
        W, G, K = self.W, self.G, self.K

        def unlinear(name, x, e):
            np.matmul(e.T, x, out=G[name])
            G[name + '_b'][:] = e.sum(0)
            return e @ W[name]

        def unnorm(name, e):
            z, r = K[name]
            G[name][:], G[name + '_b'][:] = (e * z).sum(0), e.sum(0)
            e = e * W[name]
            return (e - e.mean(1, keepdims=True) - z * (e * z).mean(1, keepdims=True)) * r

        def unsilu(x, s, e):
            return e * (s + x * s * (1 - s))
        e = unnorm('n', unlinear('out', K['out'], e))
        for i in reversed(range(self.depth)):
            n, m, s, y = K['b%d' % i]
            b = unlinear('c%d' % i, y, e)
            e = e + unnorm('n%d' % i, unlinear('a%d' % i, n, unsilu(m, s, b)))
        x, h = K['in']
        unlinear('in', x, unsilu(h, K['in_s'], e))


class Net:
    """A trained policy: senses and the script's orders each with their own scale for every pair (robot or place of the towel)."""
    _seen = {}

    def __init__(self, about, norm, body):
        self.about, self.norm, self.body, self.kind, self.pairs = about, norm, body, about['kind'], about['pairs']
        self.n_obs, self.n_act, self.plan = about['n_obs'], about['n_act'], about['plan']
        self.left = schedule()

    def save(self, path):
        np.savez(path, about=json.dumps(self.about), w=self.body.w, **{'%s:%s' % (k, p): v for p, d in self.norm.items() for k, v in d.items()})

    @classmethod
    def load(cls, path):
        if path not in cls._seen:
            z = dict(np.load(path, allow_pickle=False))
            about = json.loads(str(z['about']))
            body = Body(*about['shape'])
            body.w = z['w'].astype(np.float32)
            body.look()
            cls._seen.clear()
            cls._seen[path] = cls(about, {p: {k: z['%s:%s' % (k, p)] for k in ('mean', 'std', 'low', 'high')} for p in about['pairs']}, body)
        return cls._seen[path]

    def scaled(self, pair, obs):
        n, x = self.norm[pair], np.zeros((len(obs), self.n_obs + len(self.pairs)), np.float32)
        x[:, :obs.shape[1]] = np.clip((obs - n['mean']) / n['std'], -8, 8)
        x[:, self.n_obs + self.pairs.index(pair)] = 1
        return x

    def orders(self, pair, y):
        n, y = self.norm[pair], y.reshape(len(y), self.plan, self.n_act)
        return n['low'] + (np.clip(y[:, :, :len(n['low'])], -1, 1) + 1) / 2 * (n['high'] - n['low'])

    def plans(self, pair, obs, rng, clean=CLEAN, mean_of=1):
        """The next orders for each row of ``obs``: (n, plan, orders)."""
        x = self.scaled(pair, obs)
        if self.kind != 'diffusion':
            return self.orders(pair, self.body.forward(x))
        n = len(x)
        x = np.repeat(x, mean_of, 0)
        on = np.zeros((self.plan, self.n_act), np.float32)
        on[:, :len(self.norm[pair]['low'])] = 1
        on, y = on.ravel(), rng.normal(size=(len(x), self.plan * self.n_act)).astype(np.float32)
        steps = np.linspace(NOISES - 1, 0, clean).round().astype(int)
        for i, k in enumerate(steps):
            y, a = y * on, self.left[k]
            out = self.body.forward(np.concatenate([x, clock(np.full(len(x), k)), y], 1))
            y0 = np.clip(out if self.about.get('says') == 'plan' else (y - np.sqrt(1 - a) * out) / np.sqrt(a), -1, 1)
            e, b = (y - np.sqrt(a) * y0) / np.sqrt(1 - a), self.left[steps[i + 1]] if i + 1 < clean else 1.0
            y = (np.sqrt(b) * y0 + np.sqrt(1 - b) * e).astype(np.float32)
        return self.orders(pair, y.reshape(n, mean_of, -1).mean(1))
