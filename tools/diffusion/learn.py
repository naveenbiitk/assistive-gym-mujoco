"""Trains one policy of card 393 from the scripts' recorded runs, in numpy.

    python -m tools.diffusion.learn --runs DIR --kind diffusion --good 200 --seed 0 --out net.npz

``--good``: how many good runs it learns from, the first ones by number; 0 for all. The last 30 people of the recording are never learned from: on them it is measured how far the policy's
orders are from the script's.
"""
import argparse
import json
import time
from pathlib import Path

import numpy as np

from tools.diffusion.net import CLEAN, NOISES, PLAN, TIME, Body, Net, clock, schedule


def runs_of(folder):
    """All good runs: (pair, person, X, A), by person."""
    out = []
    for f in sorted(Path(folder).glob('runs_*.npz'), key=lambda f: int(f.stem.split('_')[1])):
        z = np.load(f)
        out += [(str(z['pair'][i]), int(z['person'][i]), z['X_%d' % i], z['A_%d' % i]) for i in np.flatnonzero(z['good'])]
    return out


class Data:
    def __init__(self, runs, net):
        X, A, self.last, self.by, n = [], [], [], {p: [] for p in net.pairs}, 0
        self.on = np.zeros((len(net.pairs), net.n_act), np.float32)
        for pair, _, x, a in runs:
            q = net.norm[pair]
            y = np.zeros((len(a), net.n_act), np.float32)
            y[:, :a.shape[1]] = (a - q['low']) / (q['high'] - q['low']) * 2 - 1
            X.append(net.scaled(pair, x))
            A.append(np.clip(y, -1, 1))
            self.by[pair].append(np.arange(n, n + len(x)))
            self.last.append(np.full(len(x), n + len(x) - 1))
            n += len(x)
            self.on[net.pairs.index(pair), :a.shape[1]] = 1
        self.X, self.A, self.last, self.n = np.concatenate(X), np.concatenate(A), np.concatenate(self.last), n
        self.by, self.net = {p: np.concatenate(v) for p, v in self.by.items() if v}, net

    def batch(self, rng, size):
        """Every pair the same share. After a run's end its last order goes on."""
        each = size // len(self.by)
        i = np.concatenate([rng.choice(v, each) for v in self.by.values()])
        on = np.concatenate([np.repeat(self.on[self.net.pairs.index(p)][None], each, 0) for p in self.by])
        k = np.minimum(i[:, None] + np.arange(self.net.plan), self.last[i][:, None])
        return self.X[i], self.A[k].reshape(len(i), -1), np.tile(on, self.net.plan)


def norm_of(runs, pairs):
    out = {}
    for p in pairs:
        x, a = (np.concatenate([r[k] for r in runs if r[0] == p]) for k in (2, 3))
        low, high = a.min(0), a.max(0)
        wide = np.maximum(high - low, 0.02)
        out[p] = dict(mean=x.mean(0), std=np.maximum(x.std(0), 1e-3), low=(low + high - wide) / 2, high=(low + high + wide) / 2)
    return out


def loss_of(body, kind, x, y, on, rng, left, back=True, says='noise', bend=0.2):
    """Copying: Huber loss on the orders (straight beyond ``bend``). Diffusion: squared error on the noise that was added, or on the clean plan (``says``)."""
    n = on.sum()
    if kind == 'diffusion':
        k, e = rng.integers(NOISES, size=len(x)), rng.normal(size=y.shape).astype(np.float32)
        a = left[k][:, None]
        z = (np.sqrt(a) * y + np.sqrt(1 - a) * e) * on
        d = (body.forward(np.concatenate([x, clock(k), z], 1), keep=back) - (y if says == 'plan' else e)) * on
        loss, g = float((d * d).sum() / n), 2 * d / n
    else:
        d = (body.forward(x, keep=back) - y) * on
        far = np.abs(d) > bend
        loss, g = float(np.where(far, bend * (np.abs(d) - bend / 2), d * d / 2).sum() / n), np.clip(d, -bend, bend) / n
    if back:
        body.backward(g.astype(np.float32))
    return loss


def measure(net, runs, every=5, do=8):
    """Mean distance of the first orders of a plan from the script's, in shares of each order's range, on runs nobody learned from."""
    rng, far = np.random.default_rng(1), []
    for pair, _, x, a in runs:
        i = np.arange(0, len(x), every)
        m = min(do, net.plan)
        y = a[np.minimum(i[:, None] + np.arange(m), len(a) - 1)]
        q = net.norm[pair]
        far.append((np.abs(net.plans(pair, x[i], rng)[:, :m] - y) / (q['high'] - q['low'])).mean())
    return float(np.mean(far))


class Adam:
    """AdamW (0.9, 0.999), the gradient cut at length 1, and the running mean of the weights; piece by piece, so that everything stays in the processor's cache."""

    def __init__(self, decay, piece=32768):
        self.decay, self.m, self.v, self.k, self.piece = decay, np.zeros_like(decay), np.zeros_like(decay), 0, piece
        self.a, self.b = np.zeros(piece, np.float32), np.zeros(piece, np.float32)

    def step(self, w, g, mean, lr, keep):
        self.k += 1
        cut, up, root = np.float32(min(1.0, 1 / max(1e-12, float(np.sqrt(g @ g))))), np.float32(lr / (1 - 0.9 ** self.k)), np.float32(1 / (1 - 0.999 ** self.k))
        for i in range(0, len(w), self.piece):
            W, G, M, V, E, D = (x[i:i + self.piece] for x in (w, g, self.m, self.v, mean, self.decay))
            a, b = self.a[:len(W)], self.b[:len(W)]
            G *= cut
            M *= np.float32(0.9)
            np.multiply(G, np.float32(0.1), out=a)
            M += a
            G *= G
            V *= np.float32(0.999)
            G *= np.float32(0.001)
            V += G
            np.multiply(V, root, out=a)
            np.sqrt(a, out=a)
            a += np.float32(1e-8)
            np.multiply(M, up, out=b)
            b /= a
            np.multiply(W, D, out=a)
            a *= np.float32(lr)
            b += a
            W -= b
            np.subtract(W, E, out=a)
            a *= np.float32(1 - keep)
            E += a


def train(runs, kind, seed=0, steps=30000, width=512, depth=3, size=512, lr=1e-3, decay=1e-4, keep=0.999, held=None, log=print, look=5000, says='noise', bend=0.2, shake=0.0):
    rng, t = np.random.default_rng([393, seed]), time.time()
    pairs = sorted({r[0] for r in runs})
    n_obs, n_act, plan = max(r[2].shape[1] for r in runs), max(r[3].shape[1] for r in runs), 1 if kind == 'one' else PLAN
    n_in = n_obs + len(pairs) + (TIME + plan * n_act if kind == 'diffusion' else 0)
    shape = (n_in, width, depth, plan * n_act)
    body, left = Body(*shape, rng), schedule()
    about = dict(kind=kind, pairs=pairs, n_obs=n_obs, n_act=n_act, plan=plan, shape=shape, seed=seed, steps=steps, runs=len(runs), size=size, lr=lr, says=says, bend=bend, shake=shake)
    net = Net(about, norm_of(runs, pairs), body)
    data = Data(runs, net)
    w, mean, seen = body.w, body.w.copy(), []
    adam = Adam(np.concatenate([np.full(int(np.prod(s)), len(s) == 2) for _, s in body.where.values()]).astype(np.float32) * decay)
    for k in range(1, steps + 1):
        x, y, on = data.batch(rng, size)
        if shake:
            x[:, :n_obs] += shake * rng.normal(size=(len(x), n_obs)).astype(np.float32)
        seen.append(loss_of(body, kind, x, y, on, rng, left, says=says, bend=bend))
        now = lr * min(1.0, k / 500) * (0.02 + 0.49 * (1 + np.cos(np.pi * k / steps)))
        adam.step(w, body.g, mean, now, min(keep, (k + 1) / (k + 10)))
        if k % look == 0 or k == steps:
            now_w = body.w.copy()
            body.w[:] = mean
            log(json.dumps(dict(kind=kind, runs=len(runs), seed=seed, step=k, loss=round(float(np.mean(seen)), 5), held_back=round(measure(net, held), 5) if held else None, minutes=round((time.time() - t) / 60, 1))), flush=True)
            if k < steps:
                body.w[:] = now_w
            seen = []
    net.about.update(minutes=round((time.time() - t) / 60, 1), moments=data.n, held_back=measure(net, held) if held else None)
    return net


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--runs', required=True)
    p.add_argument('--kind', choices=('one', 'chunk', 'diffusion'), required=True)
    p.add_argument('--good', type=int, default=0)
    p.add_argument('--seed', type=int, default=0)
    p.add_argument('--steps', type=int, default=30000)
    p.add_argument('--width', type=int, default=512)
    p.add_argument('--size', type=int, default=512)
    p.add_argument('--lr', type=float, default=1e-3)
    p.add_argument('--says', choices=('noise', 'plan'), default='noise', help='what the diffusion network predicts')
    p.add_argument('--bend', type=float, default=0.2, help='plain copying: squared error up to here, straight beyond; 9 is squared error only')
    p.add_argument('--shake', type=float, default=0.0, help='noise on the senses while learning, in shares of their spread')
    p.add_argument('--held', type=int, required=True, help='from this person on nobody learns, only the distance is measured')
    p.add_argument('--out', required=True)
    a = p.parse_args()
    runs = runs_of(a.runs)
    held, runs = [r for r in runs if r[1] >= a.held], [r for r in runs if r[1] < a.held]
    if a.good:
        assert len(runs) >= a.good, 'only %d good runs' % len(runs)
        runs = runs[:a.good]
    train(runs, a.kind, a.seed, a.steps, a.width, size=a.size, lr=a.lr, held=held, says=a.says, bend=a.bend, shake=a.shake).save(a.out)


if __name__ == '__main__':
    main()
