"""The comparisons of PLAN.md, person by person (card #379). python compare.py"""
import csv
import math
import os

import marks

HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'results')


def rows(name='test.csv'):
    with open(os.path.join(HERE, name)) as f:
        return [x for x in csv.DictReader(f) if x['group'] != marks.MOVES]


def pick(R, who='robots', way='feel', errors='1.0', settings='{}'):
    return {int(x['person']): x for x in R if (x['who'], x['way'], x['errors'], x['settings']) == (who, way, errors, settings)}


def pair(name, A, B):
    """A against B on the people both had. The chance (two-sided) of so uneven a split if both were equally good: exact sign test."""
    S = sorted(set(A) & set(B))
    a, b = {n: not marks.why(A[n]) for n in S}, {n: not marks.why(B[n]) for n in S}
    x, y = sum(a[n] and not b[n] for n in S), sum(b[n] and not a[n] for n in S)
    p = min(1.0, 2 * sum(math.comb(x + y, k) for k in range(min(x, y) + 1)) / 2 ** (x + y)) if x + y else 1.0
    low = lambda D: sum(D[n]['done'] == '1' and 20 <= min(float(D[n]['chest']), float(D[n]['hips'])) and max(float(D[n]['chest']), float(D[n]['hips'])) <= 50 for n in S)     # noqa: E731
    arm = lambda D: sum(float(D[n]['arm_worst'] or 0) > 50 for n in S)                               # noqa: E731
    print('%-62s %3d people: %3d and %3d turned well; only the first %2d, only the second %2d, chance %.4f | lie 20 to 50: %3d and %3d | lower arm over 50 N: %2d and %2d' % (
        name, len(S), sum(a.values()), sum(b.values()), x, y, p, low(A), low(B), arm(A), arm(B)))
    return S


if __name__ == '__main__':
    R = rows()
    A = pick(R)
    pair('A by feeling, B the simpler way', A, pick(R, way='set'))
    pair('E by feeling, F the simpler way, both twice as wrong', pick(R, errors='2.0'), pick(R, way='set', errors='2.0'))
    pair('A usual errors, E twice as wrong', A, pick(R, errors='2.0'))
    pair('A robots, C ideal hands', A, pick(R, who='hands'))
    pair('A, D lower arm not laid aside', A, pick(R, settings='{"aside": 0}'))
    pair('A, G wedge half as grippy, sheet tied', A, pick(R, settings='{"grip": 0.3}'))
    pair('G sheet tied, H not tied, both half as grippy', pick(R, settings='{"grip": 0.3}'), pick(R, settings='{"grip": 0.3, "tie": false}'))
    F = pick(rows('friction.csv'))
    S = pair('A, J with contacts that hold (impratio 100)', A, F)
    for k in ('chest', 'hips', 'pull', 'wrap', 'aside'):
        d = sorted(abs(float(A[n][k]) - float(F[n][k])) for n in S if A[n]['done'] == F[n]['done'] == '1')
        print('    %-6s differs by %.2f in the middle person, at most %.2f' % (k, marks.middle(d), d[-1]))
    pair('A, L only the sheet on the mattress at friction 1.0', A, pick(rows('friction.csv'), settings='{"cloth": 1.0}'))
    pair('A, K skin, sheet and mattress at friction 1.0', A, pick(rows('friction.csv'), settings='{"mu": 1.0}'))
    for x in pick(R, settings='{"rounds": 10, "long": 56}').values():
        if x['done'] != '1':
            print('ten minutes:', x['person'], x['group'], marks.why(x))
            continue
        print('ten minutes:', x['person'], x['group'], 'lower of chest and hips after each minute', x['course'], '| at the end %.0f/%.0f' % (float(x['chest']), float(x['hips'])), marks.why(x))
