"""Scores BLIND_PLAN.md: python -m tools.arm_pose.blind rows.csv"""
import csv
import sys

import numpy as np

from tools.dressing_path.run import sign_test

OLD, SEES, BLIND = 'adaptive up far', 'ML up fit', 'blind 0.75'


def main(path):
    with open(path) as f:
        rows = list(csv.DictReader(f))
    gentle = lambda r: not r['error'] and float(r['peak_n']) <= float(r['limit_n'])                      # noqa: E731
    RULES = {'dressed': lambda r: int(gentle(r) and int(r['dressed'])), 'up': lambda r: int(gentle(r) and float(r['up_end']) >= 0.6)}
    W = {w: {(r['robot'], r['elbow'], r['shoulder'], r['person'], r['wrong_cm']): r for r in rows if r['who'] == w} for w in (OLD, SEES, BLIND)}
    assert len(rows) == sum(map(len, W.values())) and set(W[OLD]) == set(W[SEES]) == set(W[BLIND])
    poses = sorted({k[1] + '/' + k[2] for k in W[OLD]}, key=lambda p: tuple(map(int, p.split('/'))))
    total = lambda w, m, p=None: sum(RULES[m](r) for k, r in W[w].items() if p in (None, k[1] + '/' + k[2]))        # noqa: E731
    peak = lambda w: np.median([float(r['peak_n']) for r in W[w].values() if not r['error']])                      # noqa: E731
    print('arm wrong by', {k[4] for k in W[OLD]}, 'cm; runs per script', len(W[OLD]), 'errors', {w: sum(bool(r['error']) for r in v.values()) for w, v in W.items()})
    print('| pose | ' + ' | '.join('%s: dressed / up' % w for w in W) + ' |')
    for p in poses:
        print('| %s | ' % p + ' | '.join('%d / %d' % (total(w, 'dressed', p), total(w, 'up', p)) for w in W) + ' |')
    print('| all | ' + ' | '.join('%d / %d, %.1f N' % (total(w, 'dressed'), total(w, 'up'), peak(w)) for w in W) + ' |')
    print('above the limit', {w: sum(not r['error'] and not gentle(r) for r in v.values()) for w, v in W.items()})
    print('per robot, dressed', {b: tuple(sum(RULES['dressed'](r) for k, r in v.items() if k[0] == b) for v in W.values()) for b in sorted({k[0] for k in W[OLD]})})

    def compare(a, b, m):
        d = {}
        for k in W[a]:
            d[k[3]] = d.get(k[3], 0) + RULES[m](W[a][k]) - RULES[m](W[b][k])
        up, down = sum(v > 0 for v in d.values()), sum(v < 0 for v in d.values())
        p = sign_test(up, down)
        print('  %s against %s, %s: %d against %d; people better %d, worse %d, p = %.2g' % (a, b, m, total(a, m), total(b, m), up, down, p))
        return up > down and p < 0.01

    for n, m in ((1, 'dressed'), (2, 'up')):
        print('mark %d' % n)
        print('  ' + ('pass' if compare(BLIND, OLD, m) else 'MISSED'))
    a, b = total(BLIND, 'dressed'), total(SEES, 'dressed')
    print('mark 3: %d against %d, %.1f %%: %s' % (a, b, 100 * a / b, 'pass' if a >= 0.95 * b else 'MISSED'))
    compare(BLIND, SEES, 'dressed')
    compare(BLIND, SEES, 'up')


if __name__ == '__main__':
    main(*sys.argv[1:])
