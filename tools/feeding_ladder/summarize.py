"""Print the table, pass bars and paired test for a result file: python -m tools.feeding_ladder.summarize FILE NEW_ARM"""
import csv
import sys
from math import comb

from tools.feeding_ladder.run import summary


def load(path):
    with open(path) as f:
        return [tuple(r[:2]) + tuple(int(x) for x in r[2:6]) + tuple(float(x) for x in r[6:10]) + tuple(r[10:])
                for r in list(csv.reader(f))[1:]]


def mcnemar(wins, losses):
    n = wins + losses
    return min(1.0, 2 * sum(comb(n, i) for i in range(min(wins, losses) + 1)) / 2 ** n)


def main(path, new):
    rows = load(path)
    print(summary(rows))
    for arm, bar in (('free', .95), (new, .90)):
        for robot in sorted({r[1] for r in rows if r[0] == arm}):
            r = [x for x in rows if x[:2] == (arm, robot)]
            ok, gentle = sum(x[3] for x in r), sum(x[6] <= 10 and not x[-1] for x in r)
            print('%s %s: success %d/%d, at most 10 N %d/%d: %s' % (
                arm, robot, ok, len(r), gentle, len(r),
                'PASS' if ok >= bar * len(r) and gentle >= .95 * len(r) else 'FAIL'))
    s = {r[:3]: r[3] for r in rows}
    pairs = [(b, s[(new,) + k[1:]]) for k, b in s.items() if k[0] == 'baseline']
    w, l = sum(n > b for b, n in pairs), sum(n < b for b, n in pairs)
    print('%s vs baseline: %d vs %d of %d; wins %d, losses %d, McNemar p = %.2g' % (
        new, sum(n for _, n in pairs), sum(b for b, _ in pairs), len(pairs), w, l, mcnemar(w, l)))
    diff = {}
    for k, b in s.items():
        if k[0] == 'baseline':
            diff[k[2]] = diff.get(k[2], 0) + s[(new,) + k[1:]] - b
    up, down = sum(v > 0 for v in diff.values()), sum(v < 0 for v in diff.values())
    print('by scene (the robots share scenes): better in %d, worse in %d, equal in %d, sign test p = %.2g' % (
        up, down, len(diff) - up - down, mcnemar(up, down)))
    print('simulator failures (counted against both bars):', [(r[0], r[1], r[2]) for r in rows if r[-1]])


if __name__ == '__main__':
    main(*sys.argv[1:])
