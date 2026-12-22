"""All numbers of LOWER_RESULTS.md (card 290), from the committed rows.

    python tools/blanket_two_grips/lower_summary.py
"""
from math import comb
from pathlib import Path

import pandas as pd

R = Path(__file__).with_name('results')


def sign_test(b, w):
    n = b + w
    return min(1.0, 2 * sum(comb(n, i) for i in range(max(b, w), n + 1)) / 2 ** n) if n else 1.0


def table(d, base='two'):
    t = d[d.method == base].set_index('seed')
    print('| method | scenes | target >= 80 % | rest <= 10 % | whole goal | better / worse than two | force on person N median (max) | change of median vs two | on forearm N median (max) | forearm bare: held / 1 s / 3 s / end (mean) |')
    for m, v in d.groupby('method', sort=False):
        v = v.set_index('seed')
        x = (v.success - t.success.reindex(v.index)).dropna()
        print('| %s | %d | %d | %d | %d | %d / %d (p = %.3f) | %.1f (%.1f) | %+.1f | %.1f (%.1f) | %.2f / %.2f / %.2f / %.2f |' % (
            m, len(v), (v.target >= .8).sum(), (v.rest <= .1).sum(), v.success.sum(), (x == 1).sum(), (x == -1).sum(), sign_test((x == 1).sum(), (x == -1).sum()),
            v.cloth_n.median(), v.cloth_n.max(), v.cloth_n.median() - t.cloth_n.reindex(v.index).median(), v.arm_n.median(), v.arm_n.max(),
            v.t_held.mean(), v.t_1.mean(), v.t_3.mean(), v.t_end.mean()))


dev = pd.read_csv(R / 'lower-dev-9000-9029.csv')
chk = pd.read_csv(R / 'lower-check-9082-9111.csv')
print('Development 9000-9029'); table(dev)
print('\nCheck 9082-9111'); table(chk)
print('\nBoth sets, low3 against two'); table(pd.concat([dev[dev.method.isin(['two', 'low3'])], chk]))
s = pd.read_csv(R / 'lower-shape-dev.csv')
print('\nWhere the held edge lies (median, m; up = above the forearm points, in = toward the body middle)')
print(s.groupby('method', sort=False)[['edge_up_held', 'row0_in_held', 'row1_in_held', 'row2_in_held', 'row0_in_1s', 'row0_in_end', 'edge_out_first_s_cm_s']].median().round(3).to_string())
for name, d in (('dev', dev), ('check', chk)):
    print('\n%s: right upper arm points lost, median per method:' % name, {m: float(v.lost_parts.fillna('').str.extract(r'right_upperarm:(\d)')[0].astype(float).fillna(0).median()) for m, v in d.groupby('method', sort=False)})
