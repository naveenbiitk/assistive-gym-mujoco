"""The marks of WIDE_PLAN.md, and what the failures are:  python -m tools.blanket_cover.wide_check results.csv"""
import collections
import csv
import sys
from math import comb

from tools.blanket_cover.run import good


def reason(r):
    if r['error']:
        return 'stopped'
    if float(r['cloth_n']) > 20:
        return 'force'
    if float(r['head_max']) > 0.10 or float(r['head_after']) > 0.02:
        return 'over the chin'
    return 'under 90 % covered' if float(r['cover_min']) < 0.9 else 'robot touches'


def main():
    D = {}
    for r in csv.DictReader(open(sys.argv[1])):
        D.setdefault(r['way'], {})[r['person']] = r
    side = ('left side', 'right side', 'curled up')
    for w, v in D.items():
        s = [r for r in v.values() if r['pose'] in side]
        print('%-18s good %.0f %% (%d of %d), on the side %d of %d, other %d of %d | %s' % (
            w, 100 * sum(map(good, v.values())) / len(v), sum(map(good, v.values())), len(v), sum(map(good, s)), len(s), sum(good(r) for r in v.values() if r['pose'] not in side), len(v) - len(s),
            dict(collections.Counter(reason(r) for r in v.values() if not good(r)))))
    for a, b in (('wide', 'real'), ('wide|wrong=0.04', 'real|wrong=0.04')):
        up = sum(good(D[a][p]) and not good(D[b][p]) for p in D[a])
        down = sum(good(D[b][p]) and not good(D[a][p]) for p in D[a])
        n = up + down
        print('%s against %s: %d better, %d worse, sign test p = %.2g' % (a, b, up, down, min(1, 2 * sum(comb(n, k) for k in range(min(up, down) + 1)) / 2 ** n) if n else 1))


if __name__ == '__main__':
    main()
