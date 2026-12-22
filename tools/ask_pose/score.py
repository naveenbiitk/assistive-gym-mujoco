"""Compare the ways of ask.py on the same people.

    python -m tools.ask_pose.score dev.csv --pairs "ask round 0.25>back round 0.25,start round>never away"
    python -m tools.ask_pose.score tools/ask_pose/results/test.csv --marks        # the marks of PLAN.md
"""
import argparse
import csv

import numpy as np

from tools.ask_pose.ask import within
from tools.dressing_path.run import ROBOTS, sign_test

ASK, BACK, ALWAYS, NEVER = 'ask round 0.25', 'back round 0.25', 'start round', ('never', 'never away')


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


def needless(c, how, best=BACK):
    """People who were asked although the robot does them alone: the same case with `best`, which does not ask."""
    return {p: int(asked(r) and within(c[best][p])) for p, r in c[how].items()}


def table(c):
    print('| How | Within | Dressed | Over the limit | Asked | Needless | Median peak N | 90 % | Median s | Sleeve up, median |\n|---|' + '---:|' * 9)
    for h, v in c.items():
        v = v.values()
        ok = [r for r in v if not r['error']]
        print('| %s | %d of %d | %d | %d | %d | %s | %.1f | %.1f | %.1f | %.2f |' % (
            h, sum(map(within, v)), len(v), sum(int(r['dressed']) for r in v), sum(map(over, v)), sum(map(asked, v)), sum(needless(c, h).values()) if BACK in c else '',
            np.median([float(r['peak_n']) for r in ok]), np.percentile([float(r['peak_n']) for r in ok], 90), np.median([int(r['steps']) for r in ok]) / 10,
            np.median([float(r['up_max']) for r in ok])))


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
    for n in NEVER + (BACK,):
        say('1 within the limit, %s against %s' % (ASK, n), pair(c, ASK, n))
    a, b = needless(c, ASK), needless(c, ALWAYS)
    d = [a[p] - b[p] for p in a]
    print('2 needless requests: %d of %d in trouble, %d of %d always; fewer for %d, more for %d, p = %.2g' % (
        sum(a.values()), sum(map(asked, c[ASK].values())), sum(b.values()), sum(map(asked, c[ALWAYS].values())), d.count(-1), d.count(1), sign_test(d.count(1), d.count(-1))))
    x = [(float(r['peak_before']) / float(r['limit_n']), r) for r in c[ASK].values() if asked(r)]
    print('3 highest force before the request, share of the limit: median %.2f, 90 %% %.2f, highest %.2f; over the limit already %d of %d' % (
        np.median([v for v, _ in x]), np.percentile([v for v, _ in x], 90), max(v for v, _ in x), sum(v > 1 for v, _ in x), len(x)))
    say('4 over the limit, %s against %s' % (ASK, BACK), pair(c, ASK, BACK, over))
    for w in ('ask late', 'ask part', 'ask none'):
        if w in c:
            say('5 %s against %s' % (w, BACK), pair(c, w, BACK))
            say('  %s against %s' % (w, ASK), pair(c, w, ASK))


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
