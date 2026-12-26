"""Tables and pass marks from the CSV files of ``compare.py`` (PLAN.md says what "good" means)."""
import argparse
import glob
import os

import numpy as np
import pandas as pd
from scipy.stats import binomtest

FORCE, SPILL, GULP = 10.0, 6, 25


def load(folder):
    d = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(os.path.join(folder, '*.csv')))], ignore_index=True)
    d['gentle'] = (d.force_peak <= FORCE).astype(int)
    d['neat'] = (d.lost <= SPILL).astype(int)
    d['sips'] = (d.gulp <= GULP).astype(int)
    d['good'] = d.success * d.gentle * d.neat * d.sips
    return d


def rate(x):
    k, n = int(x.sum()), len(x)
    ci = binomtest(k, n).proportion_ci(method='wilson')
    return '%.0f %% (%d of %d; %.0f to %.0f)' % (100 * k / n, k, n, 100 * ci.low, 100 * ci.high)


def paired(d, new, old, what='good'):
    a = d[d.way == new].set_index('seed')[what]
    b = d[d.way == old].set_index('seed')[what]
    both = a.index.intersection(b.index)
    a, b = a[both], b[both]
    better, worse = int(((a == 1) & (b == 0)).sum()), int(((a == 0) & (b == 1)).sum())
    p = binomtest(better, better + worse).pvalue if better + worse else 1.0
    return dict(n=len(both), new=100 * a.mean(), old=100 * b.mean(), better=better, worse=worse, p=p)


if __name__ == '__main__':
    q = argparse.ArgumentParser()
    q.add_argument('folder'); q.add_argument('--groups', default='jaco-fingers')
    a = q.parse_args()
    d = load(a.folder)
    order = [w for w in d.way.unique()]
    print('| Way | Drank (gym rule) | Good drink | Never above 10 N | Spilled at most 6 g | Sips | Force, middle / highest N | Water drunk, g |')
    print('|---|---|---|---|---|---|---|---|')
    for w in order:
        x = d[d.way == w]
        print('| %s | %s | %s | %.0f %% | %.0f %% | %.0f %% | %.1f / %.1f | %.0f |' % (
            w, rate(x.success), rate(x.good), 100 * x.gentle.mean(), 100 * x.neat.mean(), 100 * x.sips.mean(),
            x.force_peak.median(), x.force_peak.max(), x.drunk.mean()))
    print()
    for new, old, what in [('jaco-fingers', 'old', 'good'), ('jaco-slanted', 'jaco-round', 'good'), ('jaco-slanted', 'jaco-round', 'gentle'),
                           ('jaco-fingers', 'jaco-slanted', 'good'), ('ideal-slanted', 'ideal-round', 'good'), ('jaco-fingers', 'ideal-slanted', 'good')]:
        if {new, old} <= set(order):
            r = paired(d, new, old, what)
            print('%s against %s, %s: %.0f against %.0f %%, %d better, %d worse, p = %.2g (%d people)'
                  % (new, old, what, r['new'], r['old'], r['better'], r['worse'], r['p'], r['n']))
    for w in a.groups.split(','):
        x = d[d.way == w].copy()
        if not len(x):
            continue
        x['looks'] = pd.cut(x.head_x, [-31, -10, 10, 20, 31], labels=['up', 'straight', 'a little down', 'down'])
        print('\n%s by group: drank / good' % w)
        for key in ('impairment', 'looks', 'gender'):
            for g, y in x.groupby(key, observed=True):
                print('  %s %s: %.0f / %.0f %% of %d' % (key, g, 100 * y.success.mean(), 100 * y.good.mean(), len(y)))
        if x.slip_mm.notna().any():
            print('  cup in the hand: middle slip %.1f mm, largest %.1f mm, dropped %d; push on the wheelchair at most %.1f N'
                  % (x.slip_mm.median(), x.slip_mm.max(), x.dropped.sum(), x.chair_peak.max()))
        bad = x[x.good == 0]
        print('  not good: too little %d, over 10 N %d, spilled %d, too much at once %d (a person can count twice)'
              % ((bad.success == 0).sum(), (bad.gentle == 0).sum(), (bad.neat == 0).sum(), (bad.sips == 0).sum()))
