"""Scores POLICY_FREE_PLAN.md: python -m tools.arm_pose.policy_free results/policy_free_test.csv
Rows: robots.py's columns; who is 'ML' (script), 'policy new' or 'policy old' (and any further policy)."""
import csv
import sys

import numpy as np

from tools.dressing_path.run import sign_test


def main(path):
    with open(path) as f:
        rows = list(csv.DictReader(f))
    good = lambda r: int(not r['error'] and int(r['dressed']) and float(r['peak_n']) <= float(r['limit_n']))                # noqa: E731
    pose = lambda r: r['elbow'] + '/' + r['shoulder']                                                                       # noqa: E731
    key = lambda r: (r['robot'], pose(r), r['person'])                                                                      # noqa: E731
    W = {}
    for r in rows:
        assert key(r) not in W.setdefault(r['who'], {}), key(r)
        W[r['who']][key(r)] = r
    old, new = W['policy old'], W['policy new']
    assert all(set(v) == set(old) for v in W.values())
    same = sum(all(v[k][c] == old[k][c] for c in ('elbow_real', 'shoulder_real', 'gender', 'impairment', 'size')) for v in W.values() for k in old if not (v[k]['error'] or old[k]['error']))
    print('runs per method %d, start the same in %d comparisons, errors %s' % (len(old), same, {w: sum(bool(r['error']) for r in v.values()) for w, v in W.items()}))
    poses = sorted({pose(r) for r in rows}, key=lambda p: tuple(map(int, p.split('/'))))
    n = {w: {p: sum(good(r) for k, r in v.items() if k[1] == p) for p in poses} for w, v in W.items()}
    peak = lambda v, p=None: np.median([float(r['peak_n']) for k, r in v.items() if not r['error'] and p in (None, k[1])])                 # noqa: E731
    print('| elbow / raised | ' + ' | '.join(W) + ' |')
    for p in poses:
        print('| %s | ' % p + ' | '.join('%d, %.1f' % (n[w][p], peak(W[w], p)) for w in W) + ' |')
    print('| all | ' + ' | '.join('%d, %.1f' % (sum(n[w].values()), peak(W[w])) for w in W) + ' |')
    print('dressed at all', {w: sum(int(r['dressed']) for r in v.values()) for w, v in W.items()}, 'above the limit', {w: sum(not r['error'] and float(r['peak_n']) > float(r['limit_n']) for r in v.values()) for w, v in W.items()})
    print('per robot', {b: tuple(sum(good(r) for k, r in v.items() if k[0] == b) for v in W.values()) for b in sorted({k[0] for k in old})})

    def compare(a, b):
        people = sorted({k[2] for k in old})
        d = [sum(good(W[a][k]) - good(W[b][k]) for k in old if k[2] == s) for s in people]
        up, down = sum(x > 0 for x in d), sum(x < 0 for x in d)
        print('%s against %s: people better %d, worse %d, p = %.2g' % (a, b, up, down, sign_test(up, down)))
        return up > down and sign_test(up, down) < 0.01

    print('mark 1:', 'pass' if compare('policy new', 'policy old') else 'MISSED')
    print('mark 2: 90/60 %d of 150:' % n['policy new']['90/60'], 'pass' if n['policy new']['90/60'] >= 60 else 'MISSED')
    d = {p: n['policy new'][p] - n['policy old'][p] for p in ('90/45', '105/30', '105/45')}
    print('mark 3:', d, 'pass' if min(d.values()) >= -10 else 'MISSED')
    for w in W:
        if w not in ('policy new', 'ML'):
            compare('ML', w)
    compare('ML', 'policy new')


if __name__ == '__main__':
    main(*sys.argv[1:])
