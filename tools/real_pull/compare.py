"""How far our gown's pull is from the recordings' (hub card #477).

    REAL_PULLS=... python -m tools.real_pull.compare runs.csv [more.csv] [--kept]

One line for each way: median pull, and the error on the people fitted to; on the four kept back only when asked, for the one test.

The error of a way: for each recording, the root mean square difference between it and our median curve (over our arms) from 0.05 to 0.50 m; then the mean over the recordings of the sleeve
that goes on, the mean over those of the hand that passes beside it, and the mean of the two. ``people``: the same with the median of the fitted people's own recordings in place of ours,
which is as near as one curve for everybody can come. A run that has stopped at 10 N counts as 10 N from there on.
"""
import csv
import sys

import numpy as np

from tools.real_pull.real import GRID, KINDS, curves
from tools.real_pull.split import FIT, KEPT


def ours(files):
    """{way without its 'where': {'on': rows, 'beside': rows}}; one row for each arm: the pull at GRID; and how many arms went through at least five of the sleeve's nine rings."""
    out, through = {}, {}
    for f in files:
        for r in csv.DictReader(open(f)):
            if r['end_m'] == 'nan':
                continue
            where, _, way = r['way'].partition('|')
            y = [float(r['pull_%02d' % round(100 * x)]) for x in GRID]
            out.setdefault(way, {}).setdefault(where[6:], []).append([10.0 if x != x else x for x in y])
            through.setdefault(way, {}).setdefault(where[6:], []).append(int(r['rings']) >= 5)
    return {w: {k: np.array(v) for k, v in q.items()} for w, q in out.items()}, through


def error(curve, kind, people):
    c = curves(kind, people)
    return float(np.sqrt(((c - curve) ** 2).mean(axis=1)).mean())


def both(q, people):
    return [error(np.median(q[k], axis=0), k, people) for k in ('on', 'beside')]


if __name__ == '__main__':
    kept = '--kept' in sys.argv
    print('%-46s %s' % ('median pull, N, at m', ' '.join('%4.2f' % x for x in GRID)))
    for k in ('on', 'beside'):
        print('%-46s %s' % ('real, ' + k, ' '.join('%4.1f' % x for x in np.median(curves(k), axis=0))))
    flat = {k: np.median(curves(k, FIT), axis=0) for k in KINDS}
    sides = (('fitted', FIT), ('kept back', KEPT)) if kept else (('fitted', FIT),)
    show = lambda c, k: ', '.join('%s %.2f' % (n, error(c, k, p)) for n, p in sides)      # noqa: E731
    for k in ('on', 'beside'):
        print('%-46s %s | error %s' % ('people, ' + k, ' ' * 49, show(flat[k], k)))
    runs, through = ours([a for a in sys.argv[1:] if a != '--kept'])
    for w, q in runs.items():
        for k in q:
            c = np.median(q[k], axis=0)
            print('%-46s %s | error %s | n %d, through the sleeve %d' % ((w or 'gown of #425') + ', ' + k, ' '.join('%4.1f' % x for x in c), show(c, k), len(q[k]), sum(through[w][k])))
