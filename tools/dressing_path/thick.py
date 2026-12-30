"""The marks of THICK_PLAN.md (card 358), from the stored rows.

    python -m tools.dressing_path.thick results/thick_test16.csv results/thick_test14.csv
"""
import csv
import sys
from collections import Counter

from tools.dressing_path.run import sign_test
from tools.tuned_script.run import FORCE, UP, good

NEW = '|thick=1'


def number(r, k):
    return float(r[k] or 0)


def ok(r):
    return not r['error'] and good(number(r, 'up'), number(r, 'peak_n'))


def cause(r):
    """Good, or the first of these that holds."""
    if r['error']:
        return 'no start' if r['error'].startswith('InitialPoseError') else 'other error'
    if number(r, 'robot_n') > FORCE:
        return "robot's own arm"
    if number(r, 'cloth_n') > FORCE:
        return 'cloth, first half second' if int(r['at']) <= 5 else 'cloth, later'
    if number(r, 'peak_n') > FORCE:
        return 'arm and cloth together'
    return 'not up' if number(r, 'up') < UP else 'good'


def pairs(path):
    """[(row before, row with the rule)] of every person."""
    P = {}
    with open(path) as f:
        for r in csv.DictReader(f):
            assert r['person'] not in P or r['way'].endswith(NEW) not in P[r['person']], 'twice: %s' % r['person']
            P.setdefault(r['person'], {})[r['way'].endswith(NEW)] = r
    assert all(len(v) == 2 for v in P.values()), 'a person without a partner run'
    return [(v[False], v[True]) for v in P.values()]


def table(P):
    who = lambda a, b: a['gender'] or b['gender'] or 'nobody seen'                                       # noqa: E731
    print('| | People | Before | With the rule | Better / worse |\n|---|---:|---:|---:|---:|')
    rows = [('All', P)] + [(k, [p for p in P if p[0]['robot'] == k]) for k in ('Panda', 'Jaco')] + [(k, [p for p in P if who(*p) == k]) for k in sorted({who(*p) for p in P})]
    for name, q in rows:
        a, b, n = [ok(x) for x, _ in q], [ok(y) for _, y in q], len(q)
        print('| %s | %d | %.0f %% (%d) | %.0f %% (%d) | %d / %d |' % (name, n, 100 * sum(a) / n, sum(a), 100 * sum(b) / n, sum(b), sum(y > x for x, y in zip(a, b)), sum(x > y for x, y in zip(a, b))))
    for robot in ('Panda', 'Jaco'):
        for k, name in enumerate(('before', 'rule')):
            print('  %-5s %-6s %s' % (robot, name, dict(Counter(cause(p[k]) for p in P if p[0]['robot'] == robot).most_common())))
    print('  robot over 10 N: %d before, %d with the rule' % tuple(sum(number(p[k], 'robot_n') > FORCE for p in P) for k in (0, 1)))


def gain(P):
    a, b = [ok(x) for x, _ in P], [ok(y) for _, y in P]
    w, l = sum(y > x for x, y in zip(a, b)), sum(x > y for x, y in zip(a, b))
    return 100 * (sum(b) - sum(a)) / len(P), sign_test(w, l), 100 * sum(b) / len(P)


def main():
    very, less = (pairs(p) for p in sys.argv[1:3])
    for name, P in (('1.6 times', very), ('1.4 times', less)):
        print('\n%s, %d people' % (name, len(P)))
        table(P)
    d, p, share = gain(very)
    arm = [sum(number(q[k], 'robot_n') > FORCE for q in very) for k in (0, 1)]
    e, pe, _ = gain(less)
    say = lambda x: 'pass' if x else 'MISSED'                                                            # noqa: E731
    print('\nmark 1: %+.1f points, p = %.2g: %s' % (d, p, say(d >= 20 and p < 0.001)))
    print('mark 2: %.1f %% good: %s' % (share, say(share >= 80)))
    print('mark 3: own arm over 10 N %d to %d people: %s' % (*arm, say(2 * arm[1] <= arm[0])))
    print('mark 4: 1.4 times %+.1f points, p = %.2g: %s' % (e, pe, say(e >= -3)))


if __name__ == '__main__':
    main()
