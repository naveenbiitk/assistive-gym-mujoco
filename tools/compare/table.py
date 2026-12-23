"""The table of methods from the rows of tools.compare.run: one line per method, one column per task, rate in % with counts.

    python -m tools.compare.table rows1.csv rows2.csv ... [--conds]
"""
import argparse
import csv
from math import comb

TASKS = ('sleeve on', 'sleeve off', 'bib', 'blanket', 'towel')


def rows_of(files):
    R = []
    for f in files:
        with open(f) as h:
            R += [r for r in csv.DictReader(h) if r.get('start', '') != 'was not on']
    return R


def cell(r):
    g = sum(r_['good'] == '1' for r_ in r)
    return '%.0f %% (%d of %d)' % (100 * g / len(r), g, len(r)) if r else 'not run'


def against(R, a, b):
    """(a good and b not, b good and a not, two-sided sign test) on the same scenes."""
    key = lambda r: (r['robot'], r['cond'], r['person'])                                                 # noqa: E731
    A, B = ({key(r): r['good'] == '1' for r in R if r['method'] == m} for m in (a, b))
    x, y = sum(A[k] and not B[k] for k in A if k in B), sum(B[k] and not A[k] for k in A if k in B)
    n = x + y
    return x, y, min(1.0, 2 * sum(comb(n, i) for i in range(min(x, y) + 1)) / 2 ** n) if n else 1.0


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('files', nargs='+')
    a.add_argument('--conds', action='store_true', help='also every robot and condition')
    a = a.parse_args()
    R = rows_of(a.files)
    tasks = [t for t in TASKS if any(r['task'] == t for r in R)]
    print('| Method | ' + ' | '.join(tasks) + ' |\n|---' + '|---:' * len(tasks) + '|')
    for m in dict.fromkeys(r['method'] for r in R):
        print('| %s | ' % m + ' | '.join(cell([r for r in R if r['method'] == m and r['task'] == t]) for t in tasks) + ' |')
    for t in tasks:
        T = [r for r in R if r['task'] == t]
        print('\n%s, against the script on the same scenes' % t)
        for m in dict.fromkeys(r['method'] for r in T):
            if m != 'script':
                x, y, p = against(T, m, 'script')
                over = sum(float(r['peak_n'] or 99) > 10 for r in T if r['method'] == m)
                print('  %-50s better %3d, worse %3d, p = %.2g | over 10 N %d' % (m[:50], x, y, p, over))
        if a.conds:
            for k in ('robot', 'cond'):
                for v in dict.fromkeys(r[k] for r in T if r[k]):
                    print('  %-14s' % v + ', '.join('%s %s' % (m[:24], cell([r for r in T if r[k] == v and r['method'] == m])) for m in dict.fromkeys(r['method'] for r in T)))


if __name__ == '__main__':
    main()
