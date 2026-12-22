"""Where the carried edge lies when the grips let go and where it goes, from the files of release_diagnose.py --npz (card 287).

    python tools/blanket_two_grips/release_shape.py npz_dir results/release-diagnose-two.csv out.csv

Grid rows count inward from the side edge (row 0 is the edge the grips hold). Columns 6-12 lie along the forearm.
Distances are to the forearm's target points (mean): 'in' toward the body's middle, 'up' above them, m.
"""
import sys

import numpy as np
import pandas as pd

npz, rows, out = sys.argv[1:4]
d = pd.read_csv(rows)
res = []
for _, r in d.iterrows():
    z = np.load('%s/%s-%d.npz' % (npz, r['method'], r['seed']))
    V, P, n, (nx, ny) = z['V'], z['P'], int(z['held'].sum()), z['shape']
    ax, az = P[n - 1][:, 0].mean(), P[n - 1][:, 2].mean()
    row = lambda t, i: V[t, [i * ny + j for j in range(6, 13)]]                 # noqa: E731
    e = dict(method=r['method'], seed=r['seed'], success=r['success'], target=r['target'])
    for name, t in (('held', n - 1), ('1s', n + 9), ('3s', n + 29), ('end', len(V) - 1)):
        for i in range(4):
            e['row%d_in_%s' % (i, name)] = round(float(row(t, i)[:, 0].mean() - ax), 3)
        e['edge_up_%s' % name] = round(float(row(t, 0)[:, 2].mean() - az), 3)
    # how fast the edge moves outward: in the first second, and from 1 s to the end
    e['edge_out_first_s_cm_s'] = round(100 * (e['row0_in_held'] - e['row0_in_1s']) / 1.0, 1)
    e['edge_out_later_cm_s'] = round(100 * (e['row0_in_1s'] - e['row0_in_end']) / (0.1 * (len(V) - n - 10)), 2)
    res.append(e)
pd.DataFrame(res).to_csv(out, index=False)
x = pd.DataFrame(res)
print(x.groupby(['success']).mean(numeric_only=True).drop(columns='seed').round(3).T.to_string())
