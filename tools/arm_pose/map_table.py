"""Tables of ARM_POSE_MAP.md (hub card 271): python -m tools.arm_pose.map_table results/arm_pose_map.csv"""
import csv
import sys

import numpy as np


def main(path):
    with open(path) as f:
        rows = list(csv.DictReader(f))
    ok = lambda r: int(not r['error'] and int(r['dressed']) and float(r['peak_n']) <= float(r['limit_n']))                    # noqa: E731
    start = lambda r: 'InitialPoseError' in r['error']                                                                       # noqa: E731
    assert len({(r['robot'], r['elbow'], r['shoulder'], r['who'], r['person'], r['size']) for r in rows}) == len(rows)
    elbows, arms, sizes = (sorted({float(r[k]) for r in rows}) for k in ('elbow', 'shoulder', 'size'))
    share = lambda v: '%d/%d' % (sum(map(ok, v)), len(v))                                                                    # noqa: E731
    print('runs', len(rows), 'no start pose', sum(map(start, rows)), 'other errors', sum(bool(r['error']) and not start(r) for r in rows), 'people', len({r['person'] for r in rows}))
    for who in ('adaptive', 'policy'):
        W = [r for r in rows if r['who'] == who]
        print('\n%s: dressed within the limit, of the runs with a start pose (runs without one)' % who)
        print('| elbow \\ raised | ' + ' | '.join('%g' % a for a in arms) + ' |\n|---|' + '---:|' * len(arms))
        for e in elbows:
            cells = [[r for r in W if float(r['elbow']) == e and float(r['shoulder']) == a] for a in arms]
            print('| %g | ' % e + ' | '.join('%s (%d)' % (share([r for r in c if not start(r)]), sum(map(start, c))) for c in cells) + ' |')
        print('| size | ' + ' | '.join('%.2f' % s for s in sizes) + ' |')
        for name, pick in (('all poses', lambda r: True), ('raised 30-60', lambda r: float(r['shoulder']) < 70), ('90/45', lambda r: r['elbow'] + r['shoulder'] == '9045')):
            print('| %s | ' % name + ' | '.join(share([r for r in W if float(r['size']) == s and pick(r) and not start(r)]) for s in sizes) + ' |')
        print('robots (raised 30-60):', {b: share([r for r in W if r['robot'] == b and float(r['shoulder']) < 70 and not start(r)]) for b in sorted({r['robot'] for r in W})})
        good = [r for r in W if not r['error']]
        print('median peak N', round(float(np.median([float(r['peak_n']) for r in good])), 1), 'all', share(W))


if __name__ == '__main__':
    main(*sys.argv[1:])
