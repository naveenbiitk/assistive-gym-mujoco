"""Fits a few numbers of the gown to the eight people's recordings, in two ways with the same number of tries (hub card #477).

    REAL_PULLS=... ASSISTIVE_FRICTION=true python -m tools.real_pull.fit (solver|search) TRIES OUTFOLDER name:low:high[:log] ... -- 'fixed=way|...'

``solver``: MuJoCo's own least-squares solver (``mujoco.minimize.least_squares``), the engine under ``mujoco.sysid``. ``mujoco.sysid`` itself cannot be loaded without the package absl-py.
One millionth of a metre changes a cloth run, so slopes are taken over a tenth of each range, not over the solver's own tiny step. ``search``: a plain search, random halves of a shrinking
box round the best so far. One try is one set of numbers on the same eight arms, over the arm and beside it: 16 runs. The kept-back people are never read here.
"""
import csv
import os
import sys
from multiprocessing import Pool

import numpy as np

from tools.real_pull.compare import error
from tools.real_pull.real import GRID, curves
from tools.real_pull.run import one
from tools.real_pull.split import FIT

ARMS = range(8)


def main():
    how, tries, folder = sys.argv[1], int(sys.argv[2]), sys.argv[3]
    cut = sys.argv.index('--') if '--' in sys.argv else len(sys.argv)
    names, low, high, log = [], [], [], []
    for a in sys.argv[4:cut]:
        q = a.split(':')
        names, low, high, log = names + [q[0]], low + [float(q[1])], high + [float(q[2])], log + ['log' in q[3:]]
    fixed = sys.argv[cut + 1] if cut < len(sys.argv) else ''
    lo, hi, log = np.array(low), np.array(high), np.array(log)
    real = {k: np.median(curves(k, FIT), axis=0) for k in ('on', 'beside')}
    os.makedirs(folder, exist_ok=True)
    tried, table = {}, os.path.join(folder, how + '.csv')
    if os.path.exists(table):                                # after a restart: what was tried is not run again
        for r in csv.DictReader(open(table)):
            tried[r['way']] = np.array([float(x) for x in r['curves'].split()])
    os.environ['TRAVEL'] = '0.505'
    pool = Pool(int(os.environ.get('WORKERS', 4)), maxtasksperchild=4)

    def way(u):
        u = np.clip(u, 0, 1)
        x = np.where(log, np.exp(np.log(np.where(log, lo, 1)) + u * np.log(np.where(log, hi, 1) / np.where(log, lo, 1))), lo + u * (hi - lo))
        return '|'.join('%s=%.4g' % (n, a) for n, a in zip(names, x))

    def measure(u):
        """Our median curves, over the arm and beside it, less the recordings'."""
        w = way(u)
        if w not in tried:
            if len(tried) >= tries:
                raise StopIteration
            rows = pool.map(one, [('where=%s|%s|%s' % (k, fixed, w), n) for k in ('on', 'beside') for n in ARMS], chunksize=1)
            c = np.array([[10.0 if x == 'nan' else float(x) for x in r[13:13 + len(GRID)]] for r in rows])
            tried[w] = np.concatenate([np.median(c[:len(ARMS)], axis=0), np.median(c[len(ARMS):], axis=0)])
            new = not os.path.exists(table)
            with open(table, 'a') as f:
                if new:
                    f.write('way,error,curves\n')
                f.write('%s,%.4f,%s\n' % (w, score(tried[w]), ' '.join('%.3f' % x for x in tried[w])))
        return tried[w] - np.concatenate([real['on'], real['beside']])

    def score(c):
        return 0.5 * sum(error(c[i * len(GRID):(i + 1) * len(GRID)], k, FIT) for i, k in enumerate(('on', 'beside')))
    n, start = len(names), np.full(len(names), 0.5)
    try:
        if how == 'solver':
            from mujoco import minimize

            def residual(U):
                return np.stack([measure(u) for u in np.atleast_2d(U.T)], axis=1)

            def slopes(u, r):
                J = np.zeros((len(r), n))
                for i in range(n):
                    e = np.zeros(n)
                    e[i] = 0.1 if u.ravel()[i] <= 0.9 else -0.1
                    J[:, i] = (measure(u.ravel() + e) - r.ravel()) / e[i]
                return J
            while len(tried) < tries:                           # when it has converged, once more from the best so far a little aside
                minimize.least_squares(start, residual, bounds=[np.zeros(n), np.ones(n)], jacobian=slopes, xtol=1e-3, max_iter=tries, verbose=0)
                start = np.random.default_rng(477 + len(tried)).random(n)
        else:
            rng, best, size = np.random.default_rng(477), (np.inf, start), 0.5
            for t in range(tries):
                u = start if t == 0 else rng.random(n) if t < tries // 3 else np.clip(best[1] + size * (rng.random(n) - 0.5), 0, 1)
                measure(u)
                s = score(tried[way(u)])
                if s < best[0]:
                    best = (s, u)
                if t >= tries // 3:
                    size *= 0.95
    except StopIteration:
        pass
    s, w = min((score(c), w) for w, c in tried.items())
    print(how, 'best of', len(tried), ':', w, 'error %.3f' % s)


if __name__ == '__main__':
    main()
