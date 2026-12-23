"""Holds the results against the pass marks in PLAN.md.  python marks.py [folder with test.csv, worst.csv, parts.csv]"""
import csv
import os
import sys
from math import comb, sqrt

from statistics import median


def rows(path):
    with open(path) as f:
        return list(csv.DictReader(f))


def share(k, n):
    """Percent, the count, and the 95 % range (Wilson)."""
    p, z = k / n, 1.96
    m, h = (p + z * z / 2 / n) / (1 + z * z / n), z * sqrt(p * (1 - p) / n + z * z / 4 / n / n) / (1 + z * z / n)
    return '%.0f %% (%d of %d, likely %.0f to %.0f %%)' % (100 * p, k, n, 100 * (m - h), 100 * (m + h))


def sign_test(a, b):
    n = a + b
    return 1.0 if not n else min(1.0, 2 * sum(comb(n, i) for i in range(min(a, b) + 1)) / 2 ** n)


def main():
    here = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), 'results')
    T, W, P = (rows(os.path.join(here, k + '.csv')) for k in ('test', 'worst', 'parts'))
    way = lambda R, w: {r['person']: r for r in R if r['way'] == w}                                      # noqa: E731
    num = lambda R, k: [float(r[k]) for r in R.values() if r[k] not in ('', None)]                       # noqa: E731
    count = lambda R, k: sum(int(r[k]) for r in R.values())                                              # noqa: E731
    gentle = lambda r: r['seat'] == '1' and float(r['bump']) < 0.5                                       # noqa: E731
    ours, lead, up = way(T, 'robot|ours'), way(T, 'robot|lead|time=5'), way(T, 'robot|up|top=0.4')
    hands, none = way(T, 'hands|ours'), way(T, 'hands|none')
    n = len(ours)
    print('errors in all files: %d; people: %s' % (sum(bool(r['error']) for r in T + W + P), {k: len(way(T, k)) for k in dict.fromkeys(r['way'] for r in T)}))
    print('\nTEST')
    for name, R in (('two arms, feels its way', ours), ('two arms, set way in 5 s', lead), ('two arms, straight up', up), ('ideal hands, feels its way', hands), ('nobody helps', none)):
        w = num(R, 'robot_work')
        print('%-28s good %s; stand %d, fall %d, back on the seat %d; robot\'s share of the work %s' % (name, share(count(R, 'good'), len(R)), count(R, 'stands'), count(R, 'fell'), count(R, 'seat'), '%.0f %%' % (100 * median(w)) if w else '-'))
    print('\nMARKS')
    g = count(ours, 'good')
    say = lambda k, ok, text: print('%-3s %-4s %s' % (k, 'met' if ok else 'MISSED', text))                # noqa: E731
    say('0', count(none, 'stands') <= 0.05 * len(none), 'nobody helps: %d of %d stand' % (count(none, 'stands'), len(none)))
    say('1', g >= 0.85 * n, 'good ' + share(g, n))
    G = {}
    for r in ours.values():
        G.setdefault(r['group'], []).append(int(r['good']))
    say('2', all(sum(v) >= 0.75 * len(v) for v in G.values()), '; '.join('%s %.0f %% (%d of %d)' % (k, 100 * sum(v) / len(v), sum(v), len(v)) for k, v in G.items()))
    say('3', count(ours, 'fell') <= 0.03 * n, 'falls %s' % share(count(ours, 'fell'), n))
    a = sum(ours[p]['good'] > lead[p]['good'] for p in ours)
    b = sum(ours[p]['good'] < lead[p]['good'] for p in ours)
    p = sign_test(a, b)
    say('4a', g - count(lead, 'good') >= 0.05 * n and p < 0.05, '%.1f points more than the set way; only ours good %d, only the set way good %d, p = %.3g' % (100 * (g - count(lead, 'good')) / n, a, b, p))
    x, y = way(W, 'robot|ours|who.both=1'), way(W, 'robot|lead|time=5|who.both=1')
    a, b = sum(y[p]['fell'] > x[p]['fell'] for p in x), sum(y[p]['fell'] < x[p]['fell'] for p in x)
    say('4b', count(y, 'fell') / len(y) - count(x, 'fell') / len(x) >= 0.20, 'both knees give way: falls %d of %d, set way %d of %d (p = %.2g)' % (count(x, 'fell'), len(x), count(y, 'fell'), len(y), sign_test(a, b)))
    m = median(num(ours, 'robot_work'))
    say('5', m <= 0.40, 'the robot does %.0f %% of the work (middle); least %.0f %%, most %.0f %%' % (100 * m, 100 * min(num(ours, 'robot_work')), 100 * max(num(ours, 'robot_work'))))
    say('6', count(hands, 'good') - g <= 0.05 * n, 'ideal hands %+.1f points' % (100 * (count(hands, 'good') - g) / n))
    left = [r for r in ours.values() if r['stands'] == '0']
    say('7', not left or sum(map(gentle, left)) >= 0.9 * len(left), 'of %d who do not stand %d sit again gently' % (len(left), sum(map(gentle, left))))
    print('\nWHY NOT GOOD')
    for name, R in (('feels its way', ours), ('set way', lead), ('straight up', up), ('ideal hands', hands)):
        why = {}
        for r in R.values():
            if r['good'] == '0':
                why.setdefault(r['why'] or r['error'], []).append(int(r['person']))
        print('%-14s' % name, '; '.join('%s %d %s' % (k, len(v), v[:8]) for k, v in sorted(why.items(), key=lambda x: -len(x[1]))))
    print('\nNUMBERS (two arms, feels its way; middle, 95 of 100 are below, most)')
    for k in ('time_up', 'pull', 'pull_up', 'hook_n', 'belt_mm', 'strap_n', 'chest_n', 'speed', 'lean', 'slip_mm', 'touch_n', 'chair_n', 'arm', 'joint_speed', 'steady_mm', 'bump'):
        v, u = sorted(num(ours, k)), sorted(num(lead, k))
        print('  %-12s %8.3g %8.3g %8.3g    set way %8.3g %8.3g %8.3g   least %.3g' % (k, median(v), v[int(0.95 * len(v))], v[-1], median(u), u[int(0.95 * len(u))], u[-1], v[0]))
    print('\nWORST CASES')
    for w in dict.fromkeys(r['way'] for r in W):
        R = way(W, w)
        safe = sum(r['stands'] == '1' or gentle(r) for r in R.values())
        print('  %-34s stand %d, sat down gently %d, fall %d, safe %s' % (w, count(R, 'stands'), sum(map(gentle, R.values())), count(R, 'fell'), share(safe, len(R))))
    print('\nPARTS TAKEN AWAY')
    for w in dict.fromkeys(r['way'] for r in P):
        R = way(P, w)
        print('  %-24s good %s; falls %d; robot\'s share of the work %.0f %%' % (w, share(count(R, 'good'), len(R)), count(R, 'fell'), 100 * median(num(R, 'robot_work'))))


if __name__ == '__main__':
    main()
