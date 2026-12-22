"""Scores BODY_SIZE_PLAN.md: python -m tools.arm_pose.body_size rows.csv"""
import csv
import sys

import numpy as np

from tools.dressing_path.run import sign_test


def main(path, a='adaptive up far', b='ML up fit'):
    with open(path) as f:
        rows = list(csv.DictReader(f))
    good = lambda r: int(not r['error'] and float(r['up_end']) >= 0.6 and float(r['peak_n']) <= float(r['limit_n']))         # noqa: E731
    sizes = sorted({float(r['size']) for r in rows})
    poses = sorted({r['elbow'] + '/' + r['shoulder'] for r in rows}, key=lambda p: tuple(map(int, p.split('/'))))
    pick = lambda w, z=None, p=None: [r for r in rows if r['who'] == w and (z is None or float(r['size']) in z) and p in (None, r['elbow'] + '/' + r['shoulder'])]    # noqa: E731
    keys = [{(r['robot'], r['elbow'], r['shoulder'], r['person'], r['size']) for r in pick(w)} for w in (a, b)]
    assert keys[0] == keys[1] and len(pick(a)) == len(keys[0]) == len(pick(b)) and len(rows) == 2 * len(keys[0])
    print('| size | ' + ' | '.join('%s: goal, median peak N' % w for w in (a, b)) + ' | ' + ' | '.join(poses) + ' (old / new) |')
    for z in sizes:
        print('| %.2f | ' % z + ' | '.join('%d of %d, %.1f' % (sum(map(good, v)), len(v), np.median([float(r['peak_n']) for r in v if not r['error']])) for v in (pick(a, [z]), pick(b, [z])))
              + ' | ' + ' | '.join('%d / %d' % (sum(map(good, pick(a, [z], p))), sum(map(good, pick(b, [z], p)))) for p in poses) + ' |')
    print('above the limit', {w: sum(not r['error'] and float(r['peak_n']) > float(r['limit_n']) for r in pick(w)) for w in (a, b)}, 'errors', sum(bool(r['error']) for r in rows))
    print('per robot', {x: tuple(sum(good(r) for r in pick(w) if r['robot'] == x) for w in (a, b)) for x in sorted({r['robot'] for r in rows})})
    print('per sex', {x: tuple('%d/%d' % (sum(good(r) for r in v), len(v)) for w in (a, b) for v in [[r for r in pick(w) if r['gender'] == x]]) for x in ('male', 'female')})
    for n, z in ((1, sizes), (2, [s for s in sizes if s < 1]), (3, [s for s in sizes if s > 1])):
        d = {}
        for w, sign in ((b, 1), (a, -1)):
            for r in pick(w, z):
                d[r['person']] = d.get(r['person'], 0) + sign * good(r)
        up, down = sum(v > 0 for v in d.values()), sum(v < 0 for v in d.values())
        p = sign_test(up, down)
        print('mark %d, sizes %s: %d against %d of %d; people better %d, worse %d of %d, p = %.2g: %s' % (
            n, z, sum(good(r) for r in pick(b, z)), sum(good(r) for r in pick(a, z)), len(pick(a, z)), up, down, len(d), p, 'pass' if p < 0.01 and up > down else 'MISSED'))


if __name__ == '__main__':
    main(*sys.argv[1:])
