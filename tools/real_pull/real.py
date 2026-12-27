"""The 35 real recordings (gt-rad/learning-forces, commit 3047ed591a3409e0ac478b267a91abe9dcb58682, folder physx_simulation/Data; Yu et al., ICRA 2017; Kapusta et al., RO-MAN 2016).

They have no licence, so they are read from a local copy and never written into this repository: only medians and errors are.

    git clone --depth 1 --filter=blob:none --sparse https://github.com/gt-rad/learning-forces.git && git -C learning-forces sparse-checkout set physx_simulation/Data
    REAL_PULLS=.../learning-forces/physx_simulation/Data python -m tools.real_pull.real
"""
import glob
import os

import numpy as np

from tools.real_pull.split import FIT, KEPT

GRID = np.round(np.arange(0.05, 0.501, 0.05), 2)             # m of travel at which curves are compared: up to 0.50 m nobody has been stopped yet
KINDS = {'on': 'good', 'beside': 'miss', 'caught': 'caughtmiss'}


def recordings(kind, people=FIT + KEPT):
    """(person, travel m, pull N, up N) of each recording. Plain numbers, five to a line: time, place, force along the pull, to the side, upwards; less what was there at the start."""
    out = []
    for f in sorted(glob.glob(os.path.join(os.environ['REAL_PULLS'], KINDS[kind], 'subject*', '*.txt'))):
        who = int(f.split(os.sep)[-2][7:])
        if who in people:
            a = np.loadtxt(f)
            first = a[:20].mean(axis=0)                      # the first 0.2 s, 2 cm, in which nothing touches
            out.append((who, np.abs(a[:, 1] - a[0, 1]), -(a[:, 2] - first[2]), a[:, 4] - first[4]))
    return out


def value(travel, force, x):
    k = np.abs(travel - x) <= 0.0051
    return float(force[k].mean()) if k.any() else float('nan')


def curves(kind, people=FIT + KEPT, grid=GRID, up=False):
    """One row for each recording: the pull at the travels of ``grid``."""
    return np.array([[value(t, u if up else p, x) for x in grid] for _, t, p, u in recordings(kind, people)])


if __name__ == '__main__':
    wide = np.round(np.arange(0.05, 0.71, 0.05), 2)
    print('travel m         ' + ' '.join('%5.2f' % x for x in wide))
    for up in (False, True):
        for name, people in (('fitted to', FIT), ('kept back', KEPT)):
            for k in KINDS:
                c = curves(k, people, wide, up)
                print('%-4s %-9s %-6s %2d ' % ('up' if up else 'pull', name, k, len(c)) + ' '.join('%5.2f' % x for x in np.median(c, axis=0)))
