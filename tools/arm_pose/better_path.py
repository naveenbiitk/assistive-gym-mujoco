"""Scores the test of BETTER_PATH_PLAN.md: the new script path 'ML' against 'adaptive' on the same people, poses and robots.

    python -m tools.arm_pose.better_path rows.csv
"""
import csv
import sys

import numpy as np

from tools.arm_pose.robots import ok, within
from tools.dressing_path.run import sign_test

LOW, FINE = ('75/30', '90/30', '105/30', '112/30'), ('90/45', '105/45', '90/60')


def main(path, a='adaptive', b='ML'):
    with open(path) as f:
        rows = list(csv.DictReader(f))
    who = list(dict.fromkeys(r['who'] for r in rows))
    get = lambda w, poses: {(r['robot'], r['elbow'] + '/' + r['shoulder'], r['person']): r for r in rows if r['who'] == w and r['elbow'] + '/' + r['shoulder'] in poses}  # noqa: E731
    count = lambda c, g=within: sum(map(g, c.values()))                                                                      # noqa: E731
    over = lambda r: int(bool(r['peak_n']) and float(r['peak_n']) > float(r['limit_n']))                                     # noqa: E731
    stays = lambda r: int(within(r) and r['end_on'] == '1')                                                                  # noqa: E731
    print('| elbow/raised | runs | ' + ' | '.join('%s: dressed, **within limit**, median peak N' % w for w in who) + ' |\n|---|---:|' + '---:|' * len(who))
    for p in LOW + FINE:
        c = [get(w, (p,)) for w in who]
        print('| %s | %d | ' % (p, len(c[0])) + ' | '.join('%d, **%d**, %.1f' % (count(x, ok), count(x), np.median([float(r['peak_n']) for r in x.values() if r['peak_n']])) for x in c) + ' |')
    c = [get(w, LOW + FINE) for w in who]
    print('| all | %d | ' % len(c[0]) + ' | '.join('%d, **%d**, %.1f' % (count(x, ok), count(x), np.median([float(r['peak_n']) for r in x.values() if r['peak_n']])) for x in c) + ' |')
    print('runs above the limit: ' + ', '.join('%s %d' % (w, count(x, over)) for w, x in zip(who, c)) + '; within the limit and still on at the end: ' + ', '.join('%s %d' % (w, count(x, stays)) for w, x in zip(who, c)))
    print('per robot: ' + '; '.join('%s %s' % (r, ' '.join('%s %d' % (w, sum(within(v) for k, v in x.items() if k[0] == r)) for w, x in zip(who, c))) for r in dict.fromkeys(k[0] for k in c[0])))
    print('no start pose: %d of %d runs' % (sum(bool(r['error']) for r in c[0].values()), len(c[0])))

    def people(poses):
        x, y = get(a, poses), get(b, poses)
        tot = lambda z: {s: sum(within(r) for k, r in z.items() if k[2] == s) for s in {k[2] for k in z}}                   # noqa: E731
        x, y = tot(x), tot(y)
        up, down = sum(y[s] > x[s] for s in x), sum(y[s] < x[s] for s in x)
        return up, down, sign_test(up, down), sum(x.values()), sum(y.values())
    for n, poses in ((1, LOW + FINE), (2, LOW)):
        up, down, p, x, y = people(poses)
        print('mark %d: %s %d, %s %d; people better %d, worse %d, p = %.2g: %s' % (n, a, x, b, y, up, down, p, 'pass' if p < 0.01 and up > down else 'MISSED'))
    x, y = count(get(a, FINE)), count(get(b, FINE))
    print('mark 3: poses that worked before, %s %d, %s %d: %s' % (a, x, b, y, 'pass' if y >= x - 10 else 'MISSED'))
    x, y = (count(get(w, LOW + FINE), over) for w in (a, b))
    print('mark 4: runs above the limit, %s %d, %s %d: %s' % (a, x, b, y, 'pass' if y <= x else 'MISSED'))


if __name__ == '__main__':
    main(*sys.argv[1:])
