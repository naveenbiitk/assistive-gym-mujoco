"""What each unequal treatment is worth, in points of the good rate, from the rows of tools.fair.measure (card 414).

    python -m tools.fair.table                                          # tools/fair/results/measured_*.csv

A line: the method with one change (the last one of its name) against the same method without it, on the same people. The interval is the 95 % one for paired yes-or-no answers (Agresti and Min 2005: half a person is added to each
of the four kinds of pairs), so it is not zero wide when nobody changed. Towel: the three places of a person are taken as three; good enough for a check, not for the test.
"""
import argparse
import csv
import glob
import math
from pathlib import Path

HERE = Path(__file__).parent / 'results'


def difference(x, y):
    """Points of x over y, the lowest and highest that fit, better, worse."""
    n, b, w = len(x), sum(i > j for i, j in zip(x, y)), sum(i < j for i, j in zip(x, y))
    N, B, W = n + 2, b + 0.5, w + 0.5
    mid, half = (B - W) / N, 1.96 * math.sqrt(B + W - (B - W) ** 2 / N) / N
    return 100 * (b - w) / n, 100 * (mid - half), 100 * (mid + half), b, w


def rows(paths):
    return [r for p in paths for r in csv.DictReader(open(p)) if not r.get('start')]


def compare(R, task, one, other):
    G = {(r['method'], r['person'], r['cond'] if task == 'towel' else ''): r for r in R if r['task'] == task}
    P = sorted(k[1:] for k in G if k[0] == one and (other, *k[1:]) in G)
    return P, [[int(G[(m, *p)][c]) for p in P] for c in ('good', 'good15') for m in (one, other)]


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('files', nargs='*', default=sorted(glob.glob(str(HERE / 'measured_*.csv'))))
    a.add_argument('--against', default='script', help='all methods without a change are set against this one')
    a = a.parse_args()
    R = rows(a.files)
    print('| Task | Changed | Against | Runs | Good at 10 N | Points at 10 N (95 %) | Better, worse | Points at 15 N (95 %) |\n|---|---|---|---:|---:|---:|---:|---:|')
    for task in dict.fromkeys(r['task'] for r in R):
        names = list(dict.fromkeys(r['method'] for r in R if r['task'] == task))
        pairs = [(m, m.rpartition('+')[0] or m.split('@')[0]) for m in names if '@' in m] + [('follows, looks', 'follows')] * ('follows, looks' in names) + [(m, a.against) for m in names if '@' not in m and m != a.against]
        for m, base in pairs:
            P, (x, y, x15, y15) = compare(R, task, m, base)
            if P:
                d, d15 = difference(x, y), difference(x15, y15)
                print('| %s | `%s` | `%s` | %d | %d, %d | %+.0f (%+.0f to %+.0f) | %d, %d | %+.0f (%+.0f to %+.0f) |' % (task, m, base, len(P), sum(x), sum(y), *d, *d15[:3]))


if __name__ == '__main__':
    main()
