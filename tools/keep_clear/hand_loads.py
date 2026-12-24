"""How hard an ideal hand has to hold the spoon (card 410): the largest load at the spoon in every direction while card 399's ideal hand feeds a person.

A holder that opens at F newton would have let go of everybody whose load is above F. ``python -m tools.keep_clear.hand_loads --n 15 --out file.csv`` (used people: 1220200, 1220300, ...)"""
import argparse
import csv
from concurrent.futures import ProcessPoolExecutor

from tools.hard_bite import episode as before
from tools.hard_bite.people import GROUPS
from tools.hard_bite.run import WAYS

import numpy as np


def one(job):
    seed, group = job
    most = np.zeros(4)

    class Push(before.Push):
        def __call__(self):
            super().__call__()
            d, tool = self.sim.data, one.hand[0].tool if one.hand else None
            if tool is not None:
                f = d.site_xmat[tool.tip_site].reshape(3, 3).T @ d.xfrc_applied[tool.body, :3]          # x aside, y up, z to the handle
                most[:] = np.maximum(most, [abs(f[1]), abs(f[0]), max(-f[2], 0.0), max(f[2], 0.0)])
    one.hand = []
    keep, before.Push = before.Push, Push
    try:
        _, way, options = WAYS['hand-own']
        row = before.with_hand(seed, way, group, on_step=lambda hand, bite: one.hand or one.hand.append(hand), **options)
    finally:
        before.Push = keep
    return dict(seed=seed, group=group, fed=row['fed'], eaten=row['eaten'], net=row['net'], up=round(most[0], 2), side=round(most[1], 2), push=round(most[2], 2), pull=round(most[3], 2))


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--n', type=int, default=15); p.add_argument('--out', required=True); p.add_argument('--workers', type=int, default=4)
    a = p.parse_args()
    with ProcessPoolExecutor(a.workers) as pool:
        rows = list(pool.map(one, [(1220200 + 100 * k + i, g) for k, g in enumerate(GROUPS) for i in range(a.n)]))
    with open(a.out, 'w', newline='') as f:
        w = csv.DictWriter(f, list(rows[0]), lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
    for group in GROUPS:
        some = [r for r in rows if r['group'] == group]
        print(group, 'fed %d of %d' % (sum(r['fed'] for r in some), len(some)), {k: [round(float(np.percentile([r[k] for r in some], q)), 1) for q in (50, 90, 100)] for k in ('up', 'side', 'push', 'pull')})
