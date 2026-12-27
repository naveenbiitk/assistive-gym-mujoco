"""The same people on two meshes, side by side (hub card #508).

    python -m tools.finer_mesh.compare rows.csv [more.csv ...] --base 'robot=1|rule=1' --against 'robot=1|rule=1|mesh=2'
"""
import argparse
import csv
from math import comb

import numpy as np

SHOWN = (('n_push', "robots' push, N"), ('n_part', 'hardest part, N'), ('peak', 'all presses added up, N'), ('low', 'lower sleeve after ten seconds'), ('hem', 'its seam'), ('n_arms', 'all presses, up the arms, N'), ('n_lock', 'all presses, at the lock, N'), ('magnet_n', 'on the magnets, N'), ('dress_s', 's until the arms are in'), ('seconds', 's in all'))


def load(paths, kind=None):
    out = {}
    for p in paths:
        for r in csv.DictReader(open(p)):
            if kind is None or r['kind'] == kind:
                for k, a, b in (('low', 'low_l', 'low_r'), ('hem', 'hem_l', 'hem_r')):
                    r[k] = min(float(r[a] or 0), float(r[b] or 0))
                out[r['way'], int(r['person'])] = r
    return out


def ok(r):
    """As the runs judge it: each count at 10 and 15 N, and the sleeves and the lock alone."""
    up = int(not r['error'] and r['locked'] == '1' and r['low'] > 0)
    return dict(up=up, fair=int(r['fair'] or 0), fair15=int(r['fair15'] or 0), good=int(r['good'] or 0), good15=int(r['good15'] or 0))


def sign(a, b):
    """Two-sided exact sign test on a runs won and b runs lost."""
    n, k = a + b, min(a, b)
    return min(1.0, 2 * sum(comb(n, i) for i in range(k + 1)) / 2 ** n) if n else 1.0


def boot(d, seed=508):
    x = np.random.default_rng(seed).choice(d, (4000, len(d)))
    return np.percentile(np.median(x, axis=1), [2.5, 97.5])


def side_by_side(rows, base, against, only=None):
    who = sorted(p for w, p in rows if w == base and (against, p) in rows and (only is None or p in only))
    A, B = [rows[base, p] for p in who], [rows[against, p] for p in who]
    print('%s  ->  %s: %d people' % (base, against, len(who)))
    if not who:
        return
    a, b = [ok(r) for r in A], [ok(r) for r in B]
    for k, n in (('up', 'sleeves up and locked'), ('fair', 'push and part, 10 N'), ('fair15', 'push and part, 15 N'), ('good', 'all added up, 10 N'), ('good15', 'all added up, 15 N')):
        won, lost = sum(y[k] > x[k] for x, y in zip(a, b)), sum(y[k] < x[k] for x, y in zip(a, b))
        print('  %-24s %3d -> %3d of %d   (only on the second %d, only on the first %d, sign test p = %.2g)' % (n, sum(x[k] for x in a), sum(y[k] for y in b), len(who), won, lost, sign(won, lost)))
    for k, n in SHOWN:
        x, y = (np.array([float(r[k] or 'nan') for r in R]) for R in (A, B))
        i = np.isfinite(x) & np.isfinite(y)
        if i.any():
            d = (y - x)[i]
            print('  %-32s median %6.2f -> %6.2f   most %6.2f -> %6.2f   change %+.2f (95 %% %+.2f to %+.2f)' % (n, np.median(x[i]), np.median(y[i]), x[i].max(), y[i].max(), np.median(d), *boot(d)))


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('rows', nargs='+')
    p.add_argument('--base', default='robot=1|rule=1')
    p.add_argument('--against', default='robot=1|rule=1|mesh=2')
    p.add_argument('--kind', default='real')
    p.add_argument('--arms', default='0-99', help='cm round, from-to')
    a = p.parse_args()
    rows = load(a.rows, a.kind)
    lo, hi = (float(x) for x in a.arms.split('-'))
    side_by_side(rows, a.base, a.against, {p for (w, p), r in rows.items() if lo <= float(r['round_cm'] or 0) < hi})


if __name__ == '__main__':
    main()
