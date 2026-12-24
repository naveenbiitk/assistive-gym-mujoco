"""A small network that foretells, for a move, how hard the person will be pressed in the next second and how far the sleeve will get (card 391). Numpy only.

Out, for every move: four quantiles of the largest force in the next 1 s (as log(1 + N)), the chance that it is over 8 and over 10 N, and the way of the sleeve (dm).
Several networks from different starts are asked together (``Many``).
"""
import numpy as np

QUANTILES = (0.5, 0.75, 0.9, 0.95)
OVER = (8.0, 10.0)
N_OUT = len(QUANTILES) + len(OVER) + 1


def goals(F, now, steps=10):
    """From what followed (…, steps, 3: cloth N, robot N, place m) and the place now: log force, over 8 and 10, way in dm."""
    peak = F[..., :steps, :2].sum(-1).max(-1)
    return np.stack([np.log1p(peak), *[(peak > o).astype(float) for o in OVER], 10 * np.clip(F[..., steps - 1, 2] - now, -0.1, 0.2)], -1).astype(np.float32)


def with_move(x, q):
    """One choice: the senses once with each move, and where the robot's own arm would go with it (moves, 2)."""
    return np.concatenate([np.repeat(x[None], len(q), 0), np.eye(len(q), dtype=np.float32), 10 * q], 1)


def relu(x):
    return np.maximum(x, 0)


class Net:
    def __init__(self, n_in, width=128, seed=0):
        g, s = np.random.default_rng(seed), (n_in, width, width, N_OUT)
        self.W = [g.normal(0, np.sqrt(2 / a), (a, b)).astype(np.float32) for a, b in zip(s[:-1], s[1:])]
        self.W[-1] *= 0.1
        self.b = [np.zeros(b, np.float32) for b in s[1:]]
        self.mean, self.std = np.zeros(n_in, np.float32), np.ones(n_in, np.float32)

    def scaled(self, X):
        return np.clip((X - self.mean) / self.std, -6, 6)

    def raw(self, X):
        h = self.scaled(X)
        for W, b in zip(self.W[:-1], self.b[:-1]):
            h = relu(h @ W + b)
        return h @ self.W[-1] + self.b[-1]

    def fit(self, X, Y, epochs=12, batch=512, lr=2e-3, decay=1e-4, seed=0, drop=0.1, keep=0.999):
        g, q = np.random.default_rng(seed), np.array(QUANTILES, np.float32)
        self.mean, self.std = X.mean(0), np.maximum(X.std(0), 1e-3)
        X, P = self.scaled(X).astype(np.float32), self.W + self.b
        m, v, ema, k, total = [np.zeros_like(p) for p in P], [np.zeros_like(p) for p in P], [p.copy() for p in P], 0, epochs * (len(X) // batch)
        for _ in range(epochs):
            for i in np.array_split(g.permutation(len(X)), len(X) // batch):
                x, y, n = X[i], Y[i], len(i)
                H, D = [x], []
                for W, b in zip(self.W[:-1], self.b[:-1]):
                    on = (g.random((n, W.shape[1])) > drop).astype(np.float32) / (1 - drop)
                    h = relu(H[-1] @ W + b)
                    D.append((h > 0) * on)
                    H.append(h * on)
                o = H[-1] @ self.W[-1] + self.b[-1]
                nq, no = len(QUANTILES), len(OVER)
                G = np.empty_like(o)
                G[:, :nq] = np.where(y[:, :1] > o[:, :nq], -q, 1 - q)
                G[:, nq:nq + no] = 0.5 * (1 / (1 + np.exp(-np.clip(o[:, nq:nq + no], -30, 30))) - y[:, 1:1 + no])
                G[:, -1] = np.clip(o[:, -1] - y[:, -1], -0.3, 0.3) * 2
                G /= n
                gw, gb = [None] * 3, [None] * 3
                for L in (2, 1, 0):
                    gw[L], gb[L] = H[L].T @ G, G.sum(0)
                    if L:
                        G = (G @ self.W[L].T) * D[L - 1]
                k += 1
                r = lr * min(1, k / 200) * (0.02 + 0.49 * (1 + np.cos(np.pi * min(1, k / total))))
                a = min(keep, (k + 1) / (k + 10))
                for j, gr in enumerate(gw + gb):
                    m[j] = 0.9 * m[j] + 0.1 * gr
                    v[j] = 0.999 * v[j] + 0.001 * gr * gr
                    P[j] -= r * (m[j] / (1 - 0.9 ** k) / (np.sqrt(v[j] / (1 - 0.999 ** k)) + 1e-8) + (decay * P[j] if j < 3 else 0))
                    ema[j] += (1 - a) * (P[j] - ema[j])
        self.W, self.b = ema[:3], ema[3:]
        return self


class Many:
    def __init__(self, nets):
        self.nets = nets

    def __call__(self, X):
        """dict of force N at each quantile, chance over 8 and 10 N, way in m."""
        O = np.mean([n.raw(X) for n in self.nets], 0)
        nq = len(QUANTILES)
        return dict(force=np.maximum(np.expm1(np.maximum.accumulate(O[:, :nq], 1)), 0), over=1 / (1 + np.exp(-O[:, nq:-1])), way=O[:, -1] / 10)

    def save(self, path):
        np.savez_compressed(path, n=len(self.nets), **{'%s%d_%d' % (k, i, j): a for i, n in enumerate(self.nets) for k, v in (('W', n.W), ('b', n.b), ('s', [n.mean, n.std])) for j, a in enumerate(v)})

    @classmethod
    def load(cls, path):
        z, out = np.load(path), []
        for i in range(int(z['n'])):
            n = Net.__new__(Net)
            n.W, n.b, (n.mean, n.std) = [z['W%d_%d' % (i, j)] for j in range(3)], [z['b%d_%d' % (i, j)] for j in range(3)], [z['s%d_%d' % (i, j)] for j in range(2)]
            out.append(n)
        return cls(out)
