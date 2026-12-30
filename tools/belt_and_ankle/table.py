"""Counts of belt and ankle towel, both limits side by side.   python tools/belt_and_ankle/table.py results/test_*.csv

One line for each way: how many are good with at most 10 N and with at most 15 N on the person over the whole run, how many were pressed harder, the hardest press and what
pressed; then how many of the same people a way does better or worse than the first way in the file (sign test, two-sided)."""
import csv
import math
import sys
from collections import Counter


def likely(k, n, z=1.96):
    """Wilson's 95 % range of a rate, %."""
    p, a = k / n, z * z / n
    mid, half = (p + a / 2) / (1 + a), z * math.sqrt(p * (1 - p) / n + a / n / 4) / (1 + a)
    return 100 * (mid - half), 100 * (mid + half)


def sign(a, b):
    """Two-sided sign test: ``a`` people better, ``b`` worse."""
    n, k = a + b, min(a, b)
    return min(1.0, 2 * sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n) if n else 1.0


def main(paths):
    for path in paths:
        with open(path) as f:
            R = list(csv.DictReader(f))
        ways = sorted({r['way'] for r in R}, key=lambda w: (len(w.split('|')), w))
        print('\n%s' % path)
        G = {(r['way'], r['person'], q): int(r[q] or 0) for r in R for q in ('good', 'good15')}
        for w in ways:
            S = [r for r in R if r['way'] == w]
            n, N = len(S), [float(r['person_n'] or 0) for r in S]
            a, b = (sum(int(r[q] or 0) for r in S) for q in ('good', 'good15'))
            top = S[N.index(max(N))]
            print('\n%s\n  10 N: %.0f %% (%d of %d, likely %.0f to %.0f); 15 N: %.0f %% (%d); pressed over 10 N: %d, over 15 N: %d; hardest %.1f N (%s, %s, person %s); errors %d'
                  % (w, 100 * a / n, a, n, *likely(a, n), 100 * b / n, b, sum(x > 10 for x in N), sum(x > 15 for x in N), max(N), top['at_peak'], top['touch'], top['person'], sum(bool(r['error']) for r in S)))
            print('  groups:', ', '.join('%s %d of %d' % (g, sum(int(r['good'] or 0) for r in S if r['group'] == g), c) for g, c in sorted(Counter(r['group'] for r in S).items())))
            why = Counter((r['why'] or r['error']).split(' {')[0] for r in S if not int(r['good'] or 0))
            if why:
                print('  not good:', ', '.join('%s %d' % x for x in why.most_common()))
            if w != ways[0]:
                for q, name in (('good', '10 N'), ('good15', '15 N')):
                    P = [r['person'] for r in S if (ways[0], r['person'], q) in G]
                    up, down = (sum(G[w, p, q] * s > G[ways[0], p, q] * s for p in P) for s in (1, -1))
                    print('  against the first way, %s: %d better, %d worse of %d, p = %.2g' % (name, up, down, len(P), sign(up, down)))


if __name__ == '__main__':
    main(sys.argv[1:])
