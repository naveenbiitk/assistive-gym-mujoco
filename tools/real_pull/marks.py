"""The one test of card #477: the marks of PLAN.md, on 24 new arms and the four people kept back.

    REAL_PULLS=... python -m tools.real_pull.marks test.csv 'way before the fit' 'way after the fit'
"""
import sys

import numpy as np

from tools.real_pull.compare import both, ours
from tools.real_pull.real import GRID, curves
from tools.real_pull.split import FIT, KEPT


def border():
    """N at 0.50 m of travel that tells a sleeve that goes on from a hand that passes beside it, half way between the nearest two of the fitted people's recordings."""
    return 0.5 * (curves('on', FIT)[:, -1].min() + curves('beside', FIT)[:, -1].max())


def told(q, line):
    return int((q['on'][:, -1] > line).sum()), int((q['beside'][:, -1] <= line).sum())


def main():
    runs, through = ours([sys.argv[1]])
    before, after = sys.argv[2], sys.argv[3]
    line, rng = border(), np.random.default_rng(477)
    real = {p: told({k: curves(k, who) for k in ('on', 'beside')}, line) for p, who in (('fitted', FIT), ('kept back', KEPT))}
    print('border %.2f N at %.2f m; recordings told right (on, beside): fitted %s of 9 and 9, kept back %s of 4 and 4' % (line, GRID[-1], real['fitted'], real['kept back']))
    flat = {k: np.median(curves(k, FIT), axis=0)[None] for k in ('on', 'beside')}
    print('the fitted people\'s own median: error on the kept back %.2f %.2f' % tuple(both(flat, KEPT)))
    for w, q in runs.items():
        e = both(q, KEPT)
        print('%-70s error %.2f %.2f, together %.2f | median at 0.50 m %.1f %.1f | told right %s of %d and %d | through the sleeve %d'
              % (w or 'gown of #425', *e, np.mean(e), np.median(q['on'][:, -1]), np.median(q['beside'][:, -1]), told(q, line), len(q['on']), len(q['beside']), sum(through[w]['on'])))
    b, a = runs[before], runs[after]
    n, gain = len(b['on']), []
    for _ in range(2000):                                    # how much of it could be the arms drawn
        k = rng.integers(0, n, n)
        gain.append(1 - np.mean(both({w: a[w][k] for w in a}, KEPT)) / np.mean(both({w: b[w][k] for w in b}, KEPT)))
    print('error lower by %.0f %% (95 %% of draws of the arms: %.0f to %.0f)' % (100 * (1 - np.mean(both(a, KEPT)) / np.mean(both(b, KEPT))), *np.percentile(100 * np.array(gain), [2.5, 97.5])))


if __name__ == '__main__':
    main()
