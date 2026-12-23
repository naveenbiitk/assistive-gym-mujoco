"""Tables and pass marks from the CSV files of ``compare.py`` (PLAN.md says what they mean).

``python tools/sight/analyse.py tools/sight/results/test``
"""
import argparse
import glob
import os

import numpy as np
import pandas as pd

from tools.drinking.analyse import paired, rate


def load(folder):
    d = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(os.path.join(folder, '[!f]*.csv')))], ignore_index=True)
    d['gentle'] = (d.force_peak <= 10).astype(int)
    d['neat'] = (d.lost <= 6).astype(int)
    d['sips'] = (d.gulp <= 25).astype(int)
    d['in20'] = ((d.drank_at > 0) & (d.drank_at <= 20)).astype(int)
    again = d.success * d.gentle * d.neat * d.sips
    assert (again == d.good).all()
    return d


def table(d):
    print('| People | Way | n | Good drink | Drank | Drank within 20 s | Never above 10 N | Spilled at most 6 g | Sips | Force, 95th / highest N |')
    print('|---|---|---|---|---|---|---|---|---|---|')
    for (people, way), x in d.groupby(['people', 'way'], sort=False):
        print('| %s | %s | %d | %s | %s | %.0f %% (%d) | %.0f %% (%d) | %.0f %% (%d) | %.0f %% (%d) | %.1f / %.1f |' % (
            (people, way, len(x), rate(x.good), rate(x.success)) + sum([(100 * x[k].mean(), x[k].sum()) for k in ('in20', 'gentle', 'neat', 'sips')], ())
            + (np.percentile(x.force_peak, 95), x.force_peak.max())))


def pairs(d):
    for people, x in d.groupby('people', sort=False):
        ways = set(x.way)
        for new, old in (('sight', 'told'), ('sight', 'once'), ('sight', 'uncorrected'), ('sight', 'no-cup-watch'), ('sight', 'average'),
                         ('hand-sight', 'hand-told'), ('sight', 'hand-sight')):
            if {new, old} <= ways:
                r = paired(x, new, old)
                print('%s: %s against %s, good drinks: %.0f against %.0f %%, %d better, %d worse, p = %.2g (%d people)' % (
                    people, new, old, r['new'], r['old'], r['better'], r['worse'], r['p'], r['n']))


def eyes(d):
    x = d[d.mouth_mm_start.notna()] if 'mouth_mm_start' in d else d[:0]
    for (people, way), y in x.groupby(['people', 'way'], sort=False):
        start, near, cup = (pd.to_numeric(y[k], errors='coerce') for k in ('mouth_mm_start', 'mouth_mm', 'mouth_to_cup_mm'))
        ok = near >= 0
        print('%s %s: mouth at the start %.1f mm (middle), %.0f %% within 10 mm; with the cup at the mouth %.1f mm, %.0f %% within 10; '
              'mouth against cup %.1f mm, %.0f %% within 10 (%d people); looked %.1f s before moving (95th percentile %.1f)' % (
                  people, way, start[start >= 0].median(), 100 * ((start >= 0) & (start <= 10)).mean(), near[ok].median(), 100 * (near[ok] <= 10).mean(),
                  cup[ok].median(), 100 * (cup[ok] <= 10).mean(), ok.sum(), y.waited.median(), y.waited.quantile(0.95)))


def groups(d, people, way):
    x = d[(d.people == people) & (d.way == way)].copy()
    if not len(x):
        return
    x['nod'] = pd.cut(x.head_x, [-31, -10, 10, 20, 31], labels=['up', 'straight', 'a little down', 'down'])
    print('\n%s, %s by group: good / drank' % (people, way))
    for key in ('impairment', 'nod', 'gender'):
        for g, y in x.groupby(key, observed=True):
            print('  %s %s: %.0f / %.0f %% of %d' % (key, g, 100 * y.good.mean(), 100 * y.success.mean(), len(y)))
    bad = x[x.good == 0]
    print('  not good (%d): too little %d, over 10 N %d (cup %d, arm %d), spilled %d, too much at once %d (a person can count twice)' % (
        len(bad), (bad.success == 0).sum(), (bad.gentle == 0).sum(), (bad.cup_peak > 10).sum(), (bad.robot_peak > 10).sum(),
        (bad.neat == 0).sum(), (bad.sips == 0).sum()))
    print('  cup dropped %d, pauses %.1f a person' % (pd.to_numeric(x.dropped, errors='coerce').sum(), pd.to_numeric(x.pauses, errors='coerce').mean()))


def feeding(folder):
    for f in sorted(glob.glob(os.path.join(folder, 'feeding-*.csv'))):
        x = pd.read_csv(f)
        print('feeding, %s, %s: ate %s; never above 10 N %s; pieces %.0f %% (%d of %d); mouth %s mm' % (
            x.people[0], x.way[0], rate(x.success), rate((x.force_peak <= 10).astype(int)), 100 * x.eaten.sum() / (8 * len(x)), x.eaten.sum(),
            8 * len(x), '%.1f' % pd.to_numeric(x.mouth_mm).median() if x.way[0] == 'sight' else '-'))


if __name__ == '__main__':
    q = argparse.ArgumentParser()
    q.add_argument('folder')
    a = q.parse_args()
    d = load(a.folder)
    table(d); print(); pairs(d); print(); eyes(d)
    for people in ('still', 'turning'):
        groups(d, people, 'sight')
    print()
    feeding(a.folder)
