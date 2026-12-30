"""Compare the ways of ask.py on the same people.

    python -m tools.ask_pose.score dev.csv --pairs "ask round 0.1>back round 0.25,start>never"
    python -m tools.ask_pose.score tools/ask_pose/results/test.csv --marks        # the marks of PLAN.md
"""
import argparse
import csv

import numpy as np

from tools.ask_pose.ask import within
from tools.dressing_path.run import ROBOTS, sign_test

RULE, ALWAYS, NEVER, BACK = 'rule', 'start', 'never', 'back round 0.25'


def over(r):
    return int(bool(r['peak_n']) and float(r['peak_n']) > float(r['limit_n']))


def load(path):
    c = {}
    with open(path) as f:
        for r in csv.DictReader(f):
            c.setdefault(r['how'], {})[r['person']] = r
    return c


def pair(c, a, b, g=within, keep=lambda r: True):
    """How many of the same people a and b do, a better, a worse, p."""
    k = [p for p in c[a] if p in c[b] and keep(c[a][p])]
    d = [g(c[a][p]) - g(c[b][p]) for p in k]
    return sum(g(c[a][p]) for p in k), sum(g(c[b][p]) for p in k), len(k), d.count(1), d.count(-1), sign_test(d.count(1), d.count(-1))


def say(name, x):
    print('%s: %d against %d of %d, better %d, worse %d, p = %.2g' % (name, *x))


def asked(r):
    return int(r['asks'] or 0)


def needless(c, how):
    """Who was asked although the same person is dressed within the limit without a request."""
    return {p: int(asked(r) and within(c[NEVER][p])) for p, r in c[how].items() if p in c[NEVER]}


def table(c):
    print('| How | Within | Dressed | Over the limit | Asked | Needless | Median peak N | 90 % | Median s | Sleeve up, median | Arm held up, s per person |\n|---|' + '---:|' * 10)
    for h, v in c.items():
        v = v.values()
        ok = [r for r in v if not r['error']]
        print('| %s | %d of %d | %d | %d | %d | %s | %.1f | %.1f | %.1f | %.2f | %.1f |' % (
            h, sum(map(within, v)), len(v), sum(int(r['dressed']) for r in v), sum(map(over, v)), sum(map(asked, v)), sum(needless(c, h).values()) if NEVER in c else '',
            np.median([float(r['peak_n']) for r in ok]), np.percentile([float(r['peak_n']) for r in ok], 90), np.median([int(r['steps']) for r in ok]) / 10,
            np.median([float(r['up_max']) for r in ok]), sum(int(r['steps']) - int(r['paused_at']) for r in v if asked(r)) / 10 / len(v)))


def strata(c, ways):
    r0 = list(c[ways[0]].values())
    kinds = [('raised %d-%d' % (a, b), lambda r, a=a, b=b: a <= float(r['raised_real'] or r['raised']) < b) for a, b in ((0, 25), (25, 30), (30, 35), (35, 42), (42, 60))]
    kinds += [('elbow %d-%d' % (a, b), lambda r, a=a, b=b: a <= float(r['elbow']) < b) for a, b in ((55, 75), (75, 92), (92, 111))] + [(x, lambda r, x=x: r['robot'] == x) for x in ROBOTS]
    print('| Within the limit | People | ' + ' | '.join(ways) + ' |\n|---|---:|' + '---:|' * len(ways))
    for n, f in kinds:
        k = [r['person'] for r in r0 if f(r)]
        if k:
            print('| %s | %d | ' % (n, len(k)) + ' | '.join(str(sum(within(c[w][p]) for p in k)) for w in ways) + ' |')


def marks(c):
    n, good = len(c[RULE]), lambda x: x[3] > x[4] and x[5] < 0.01
    x, y = pair(c, RULE, NEVER), pair(c, RULE, BACK)
    say('1 within the limit, rule against never asking', x)
    say('  rule against backing off alone', y)
    print('  ->', 'pass' if good(x) and good(y) else 'MISSED')
    a, b, z = needless(c, RULE), needless(c, ALWAYS), pair(c, RULE, ALWAYS)
    fewer, more = sum(a[p] < b[p] for p in a), sum(a[p] > b[p] for p in a)
    print('2 needless requests: rule %d of %d, asking everybody %d of %d, fewer for %d people, more for %d, p = %.2g' % (
        sum(a.values()), sum(map(asked, c[RULE].values())), sum(b.values()), sum(map(asked, c[ALWAYS].values())), fewer, more, sign_test(fewer, more)))
    say('  within the limit, rule against asking everybody', z)
    print('  ->', 'pass' if fewer > more and sign_test(fewer, more) < 0.01 and z[1] - z[0] <= 0.03 * n else 'MISSED')
    x = pair(c, RULE, NEVER, over)
    say('3 over the limit, rule against never asking', x)
    print('  ->', 'pass' if x[4] > x[3] and x[5] < 0.01 else 'MISSED')
    print('\nNo marks:')
    for w in ('rule late', 'rule part', 'rule none', 'ask round 0.1'):
        if w in c:
            say('%s against never' % w, pair(c, w, NEVER))
            say('%s against rule' % w, pair(c, w, RULE))
    same = sum(c[RULE][p]['peak_n'] == c[ALWAYS if asked(c[RULE][p]) else NEVER][p]['peak_n'] for p in c[RULE])
    print('the rule\'s run is the same as asking everybody (asked) or never asking (not asked) for %d of %d' % (same, n))
    rng = np.random.default_rng(276)
    for e in (2, 5, 10):                    # the arm height read wrongly: only the decision changes, so the runs are there already
        k = [[(c[ALWAYS] if float(c[NEVER][p]['raised_real'] or 90) + d < 30 else c[NEVER])[p] for p, d in zip(c[NEVER], rng.normal(0, e, n))] for _ in range(200)]
        print('arm height read with an error of %d degrees (standard deviation, 200 draws): %.0f of %d within the limit, %.0f asked' % (
            e, np.mean([sum(map(within, v)) for v in k]), n, np.mean([sum(map(asked, v)) for v in k])))


def main():
    a = argparse.ArgumentParser()
    a.add_argument('csv')
    a.add_argument('--pairs')
    a.add_argument('--marks', action='store_true')
    a = a.parse_args()
    c = load(a.csv)
    table(c)
    strata(c, list(c))
    for x in a.pairs.split(',') if a.pairs else ():
        say(x, pair(c, *x.split('>')))
        say('   over the limit', pair(c, *x.split('>'), over))
    if a.marks:
        marks(c)


if __name__ == '__main__':
    main()
