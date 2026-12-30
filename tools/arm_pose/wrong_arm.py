"""Scores WRONG_ARM_PLAN.md: python -m tools.arm_pose.wrong_arm rows.csv"""
import csv
import sys

import numpy as np

from tools.dressing_path.run import sign_test


def main(path, a='adaptive up far', b='ML up fit'):
    with open(path) as f:
        rows = list(csv.DictReader(f))
    good = lambda r: int(not r['error'] and float(r['up_end']) >= 0.6 and float(r['peak_n']) <= float(r['limit_n']))         # noqa: E731
    sizes, poses = sorted({float(r['wrong_cm']) for r in rows}), sorted({r['elbow'] + '/' + r['shoulder'] for r in rows}, key=lambda p: int(p.split('/')[0]))
    pick = lambda w, c, p=None: [r for r in rows if r['who'] == w and float(r['wrong_cm']) == c and p in (None, r['elbow'] + '/' + r['shoulder'])]     # noqa: E731
    print('| arm told, cm off | ' + ' | '.join('%s: goal reached, median peak N' % w for w in (a, b)) + ' | ' + ' | '.join(poses) + ' (%s / %s) |' % (a, b))
    print('|---|' + '---:|' * (2 + len(poses)))
    for c in sizes:
        print('| %g | ' % c + ' | '.join('%d of %d, %.1f' % (sum(map(good, v)), len(v), np.median([float(r['peak_n']) for r in v if not r['error']])) for v in (pick(a, c), pick(b, c)))
              + ' | ' + ' | '.join('%d / %d' % (sum(map(good, pick(a, c, p))), sum(map(good, pick(b, c, p)))) for p in poses) + ' |')
    print('errors %d of %d' % (sum(bool(r['error']) for r in rows), len(rows)))
    for n, c in ((1, 2.0), (2, 4.0)):
        tot = lambda w: {s: sum(good(r) for r in pick(w, c) if r['person'] == s) for s in {r['person'] for r in rows}}      # noqa: E731
        x, y = tot(a), tot(b)
        up, down = sum(y[s] > x[s] for s in x), sum(y[s] < x[s] for s in x)
        p = sign_test(up, down)
        print('mark %d, %g cm: %d against %d; people better %d, worse %d, p = %.2g: %s' % (n, c, sum(y.values()), sum(x.values()), up, down, p, 'pass' if p < 0.01 and up > down else 'MISSED'))
    e, w = (sum(map(good, pick(b, c))) for c in (0.0, 2.0))
    print('mark 3: %d with the exact arm, %d at 2 cm: %s' % (e, w, 'pass' if w >= 0.9 * e else 'MISSED'))


if __name__ == '__main__':
    main(*sys.argv[1:])
