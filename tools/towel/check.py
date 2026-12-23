"""The marks of TOWEL_PLAN.md:  python -m tools.towel.check results.csv"""
import csv
import sys

import numpy as np

from tools.dressing_path.run import sign_test
from tools.towel.run import good


def main():
    R = list(csv.DictReader(open(sys.argv[1])))
    D = {}
    for r in R:
        D.setdefault(r['way'], {})[r['person'], r['target']] = r
    for w, v in D.items():
        t = {k: sum(good(r) for r in v.values() if r['target'] == k) for k in dict.fromkeys(r['target'] for r in v.values())}
        print('%-16s good %.1f %% (%d of %d) | %s | over 10 N %d | errors %d' % (w, 100 * sum(map(good, v.values())) / len(v), sum(map(good, v.values())), len(v), t,
                                                                                 sum(not r['error'] and float(r['cloth_n']) > 10 for r in v.values()), sum(bool(r['error']) for r in v.values())))
    people = sorted({p for p, _ in D['ours']})
    n = lambda w, p: sum(good(D[w][q]) for q in D[w] if q[0] == p)                                       # noqa: E731
    d = np.array([n('ours', p) - n('first', p) for p in people])
    print('ours against first, per person (three targets each): %d better, %d worse, %d the same, sign test p = %.2g' % ((d > 0).sum(), (d < 0).sum(), (d == 0).sum(), sign_test(int((d > 0).sum()), int((d < 0).sum()))))


if __name__ == '__main__':
    main()
