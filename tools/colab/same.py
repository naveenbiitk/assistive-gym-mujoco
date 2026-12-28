"""Do two files hold the same runs? Pairs the rows by method and person.

    python -m tools.colab.same laptop.csv colab.csv
"""
import csv
import sys

import numpy as np

KEY = ('task', 'robot', 'cond', 'step', 'method', 'person')


def read(f):
    R = list(csv.DictReader(open(f, newline='')))
    D = {tuple(r.get(k, '') for k in KEY): r for r in R}
    assert len(D) == len(R), f + ' has a run twice'
    return D


def main():
    A, B = (read(f) for f in sys.argv[1:3])
    both = [k for k in B if k in A]
    print('%d runs in the second file, %d of them in the first; errors: %d' % (len(B), len(both), sum(bool(r['error']) for r in B.values())))
    print('contact, first: %s, second: %s' % ({A[k]['contact'] for k in both}, {B[k]['contact'] for k in both}))
    for m in [None] + list(dict.fromkeys(k[4] for k in both)):
        P = [(A[k], B[k]) for k in both if m in (None, k[4])]
        f = np.array([[abs(float(a['peak_n']) - float(b['peak_n'])) for a, b in P]])
        n = len(P)
        print('%-28s %3d runs | every column equal %d | within 10 N: %d and %d, same answer %d (%.0f %%) | within 15 N: %d and %d, same answer %d (%.0f %%) | peak force differs by %.2f N in the middle, %.2f at most' % (
            (m or 'ALL')[-28:] if m and m.startswith('rl=') else (m or 'ALL')[:28], n, sum(a == b for a, b in P),
            *(x for g in ('good', 'good15') for x in (sum(int(a[g]) for a, _ in P), sum(int(b[g]) for _, b in P), sum(a[g] == b[g] for a, b in P), 100 * sum(a[g] == b[g] for a, b in P) / n)),
            np.median(f), f.max()))


if __name__ == '__main__':
    main()
