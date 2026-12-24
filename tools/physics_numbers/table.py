"""The table of card #395 from the rows:   python tools/physics_numbers/table.py tools/physics_numbers/results"""
import csv
import glob
import os
import statistics
import sys
from math import comb

NAMES = {'base': 'unchanged', 'nothing': 'nothing (friction times 1.001)', 'friction=0.5': 'friction, half', 'friction=1.5': 'friction, 1.5 times', 'weight=0.5': 'weight, half', 'weight=2': 'weight, double',
         'stretch=0.5': 'stretching, half as stiff', 'stretch=2': 'stretching, twice as stiff', 'bend=0.5': 'bending, half as stiff', 'bend=2': 'bending, twice as stiff', 'mattress=0.6': 'mattress 0.6', 'mattress=1.5': 'mattress 1.5', 'step=0.5': 'time step, half'}
# looked up after the table, at values that were measured or to take two effects apart
NAMES.update({'friction=1.25': 'friction, 1.25 times', 'weight=1.5': 'weight, 1.5 times', 'weight=1.3333': 'weight, 1.33 times', 'stretch=10': 'stretching, ten times as stiff', 'stretch=10+step=0.5': 'stretching, ten times as stiff, time step half', 'weight=2+stretch=0.5': 'weight, double, but as stretchy as before'})
TASKS = ('sleeve on', 'sleeve off', 'bib', 'blanket', 'towel')


def sign_test(a, b):
    n = a + b
    return min(1.0, 2 * sum(comb(n, k) for k in range(min(a, b) + 1)) / 2 ** n) if n else 1.0


def load(folder):
    D = {}
    for path in glob.glob(os.path.join(folder, '*.csv')):
        with open(path) as f:
            for r in csv.DictReader(f):
                D.setdefault((r['task'], r['change']), {})[r['person'], r['scene']] = r
    return D


def compare(D, task, change, key='good'):
    """Rate, points against the unchanged runs, runs better and worse, sign test. Sleeve off: only people whose sleeve was on at the start in both."""
    A, B = D[task, 'base'], D[task, change]
    K = [k for k in A if k in B and A[k]['counted'] == B[k]['counted'] == '1']
    a, b = [int(A[k][key]) for k in K], [int(B[k][key]) for k in K]
    better, worse = sum(y > x for x, y in zip(a, b)), sum(x > y for x, y in zip(a, b))
    return dict(n=len(K), before=sum(a), now=sum(b), points=100 * (sum(b) - sum(a)) / len(K), better=better, worse=worse, p=sign_test(better, worse))


def median_force(rows):
    return statistics.median(float(r['force_n']) for r in rows if r['counted'] == '1' and r['force_n'] not in ('', '99.0'))


def main(folder):
    D = load(folder)
    print('| Task | Change | Good | Points | Better / worse | p | Median force N | With the task\'s own limit |\n|---|---|---:|---:|---:|---:|---:|---:|')
    for t in TASKS:
        for c in NAMES:
            if (t, c) not in D:
                continue
            rows = list(D[t, c].values())
            q, o = [r for r in rows if r['counted'] == '1'], compare(D, t, c)
            own = sum(int(r['good_own_limit']) for r in q)
            rate, big = '%.0f %% (%d of %d)' % (100 * sum(int(r['good']) for r in q) / len(q), sum(int(r['good']) for r in q), len(q)), abs(o['points']) > 10
            print('| %s | %s | %s | %s | %s | %s | %.1f | %s |' % (t, NAMES[c], '**%s**' % rate if big else rate, '' if c == 'base' else ('**%+.0f**' if big else '%+.0f') % o['points'], '' if c == 'base' else '%d / %d' % (o['better'], o['worse']),
                                                             '' if c == 'base' else '%.2g' % o['p'], median_force(rows), '%.0f %% (%d)' % (100 * own / len(q), own) if t in ('bib', 'blanket') else ''))
    print('\nLargest change first:')
    for o, t, c in sorted(((compare(D, t, c), t, c) for t, c in D if c != 'base'), key=lambda x: -abs(x[0]['points'])):
        print('%+6.1f points  %-10s %-32s %3d to %3d of %d, %d better, %d worse, p = %.2g' % (o['points'], t, NAMES[c], o['before'], o['now'], o['n'], o['better'], o['worse'], o['p']))


if __name__ == '__main__':
    main(sys.argv[1])
