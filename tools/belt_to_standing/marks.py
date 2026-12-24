"""Holds the results against the pass marks in PLAN.md, and shows where along the chain it breaks.  python marks.py [folder with test.csv, parts.csv, worst.csv, half.csv]"""
import csv
import os
import sys
from math import comb, sqrt
from statistics import median

LINKS = ('pick up', 'put on', 'fasten', 'handles', 'test', 'stand')


def rows(path):
    if not os.path.exists(path):
        return []
    with open(path) as f:
        return list(csv.DictReader(f))


def share(k, n):
    """Percent, the count, and the 95 % range (Wilson)."""
    p, z = k / n, 1.96
    m, h = (p + z * z / 2 / n) / (1 + z * z / n), z * sqrt(p * (1 - p) / n + z * z / 4 / n / n) / (1 + z * z / n)
    return '%.0f %% (%d of %d, likely %.0f to %.0f %%)' % (100 * p, k, n, 100 * max(m - h, 0), 100 * min(m + h, 1))


def sign_test(a, b):
    n = a + b
    return 1.0 if not n else min(1.0, 2 * sum(comb(n, i) for i in range(min(a, b) + 1)) / 2 ** n)


def way(R, w):
    return {r['person']: r for r in R if r['way'] == w}


def num(R, k):
    return sorted(float(r[k]) for r in R.values() if r.get(k) not in ('', None))


def count(R, k):
    return sum(int(r[k]) for r in R.values())


def gentle(r):
    """Did not stand, and is back on the seat without a bump."""
    return r['stands'] == '0' and r['fell'] == '0' and (r['bump'] == '' or float(r['bump']) < 0.5)


def chain(name, R):
    """How many are still good after each link."""
    left, out = len(R), []
    for k in LINKS:
        bad = [r for r in R.values() if r['good'] == '0' and r['link'] == k]
        if bad:
            why = {}
            for r in bad:
                why.setdefault(r['why'], []).append(int(r['person']) % 10000)
            out.append('%s: %d of %d lost (%s)' % (k, len(bad), left, '; '.join('%s %d %s' % (w, len(p), p[:6]) for w, p in sorted(why.items(), key=lambda x: -len(x[1])))))
        else:
            out.append('%s: 0 of %d' % (k, left))
        left -= len(bad)
    err = [r['error'] for r in R.values() if r['error']]
    print('%-22s' % name, '\n    '.join([''] + out + (['errors: %d %s' % (len(err), err[:2])] if err else [])))


def main():
    here = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), 'results')
    T, P, W, H = (rows(os.path.join(here, k + '.csv')) for k in ('test', 'parts', 'worst', 'half'))
    ours, joined = way(T, 'robot|ours'), way(T, 'robot|joined')
    n = len(ours)
    print('people %d; errors %d; body: %s' % (n, sum(bool(r['error']) for r in T + P + W), {r['body'] for r in T + P + W}))
    print('\nTHE WHOLE CHAIN')
    for R0 in (T, P, W):
        for w in dict.fromkeys(r['way'] for r in R0):
            R = way(R0, w)
            x = num(R, 'robot_work')
            print('%-28s good %s; belt on %d, stand %d, fall %d; robot\'s share of the lifting work %s' % (w, share(count(R, 'good'), len(R)), count(R, 'on'), count(R, 'stands'), count(R, 'fell'), '%.0f %%' % (100 * median(x)) if x else '-'))
    print('\nMARKS')
    say = lambda k, ok, text: print('%-3s %-6s %s' % (k, 'met' if ok else 'MISSED', text))              # noqa: E731
    g = count(ours, 'good')
    say('1', g >= 0.80 * n, 'good ' + share(g, n))
    G = {}
    for r in ours.values():
        G.setdefault(r['group'], []).append(int(r['good']))
    say('2', all(sum(v) >= 0.65 * len(v) for v in G.values()), '; '.join('%s %.0f %% (%d of %d)' % (k, 100 * sum(v) / len(v), sum(v), len(v)) for k, v in sorted(G.items())))
    say('3', count(ours, 'fell') <= 0.03 * n, 'falls %s' % share(count(ours, 'fell'), n))
    both = [p for p in ours if p in joined]
    a, b = (sum(int(x[p]['good']) > int(y[p]['good']) for p in both) for x, y in ((ours, joined), (joined, ours)))
    d = (count(ours, 'good') - count(joined, 'good')) / max(len(both), 1)
    say('4', d >= 0.10 and sign_test(a, b) < 0.05, '%.1f points more than the two halves joined; only ours good %d, only joined good %d, p = %.3g' % (100 * d, a, b, sign_test(a, b)))
    m = num(ours, 'robot_work')
    say('5', median(m) <= 0.45, 'the robot does %.0f %% of the lifting work (middle); least %.0f %%, most %.0f %%' % (100 * median(m), 100 * m[0], 100 * m[-1]))
    left = [r for r in ours.values() if r['stands'] == '0' and r['link'] == 'stand']
    say('6', not left or sum(map(gentle, left)) >= 0.9 * len(left), 'of %d who do not stand %d sit again gently' % (len(left), sum(map(gentle, left))))
    print('\nWHERE THE CHAIN BREAKS')
    chain('ours', ours)
    chain('halves joined', joined)
    print('\nSECOND TRIES', 'after the first try %d of %d stand; %d got a second, %d of them stand then' % (sum(r['first_end'] == 'stands' for r in ours.values()), n, sum(r['tries'] == '2' for r in ours.values()), sum(r['tries'] == '2' and r['stands'] == '1' for r in ours.values())))
    print('\nNUMBERS (ours; least, middle, 95 of 100 are below, most)')
    for k in ('at_mm', 'press_n', 'robot_n', 'gave_way_mm', 'snug_n', 'loose_n', 'tight_n', 'gave_mm', 'hook_tries', 'path_mm', 'time_up', 'pull', 'hook_n', 'belt_mm', 'ribs_mm', 'chest_n', 'slip_mm', 'drop', 'bump', 'arm', 'joint_speed', 'steady_mm', 'time', 'kg', 'can', 'seat_m'):
        v = num(ours, k)
        if v:
            print('  %-12s %8.3g %8.3g %8.3g %8.3g' % (k, v[0], median(v), v[int(0.95 * len(v))], v[-1]))
    if H:
        print('\nTHE STANDING HALF ALONE (card 367, unchanged), by body')
        for w in dict.fromkeys(r['way'] for r in H):
            R = way(H, w)
            print('  %-24s good %s; stand %d, fall %d' % (w, share(count(R, 'good'), len(R)), count(R, 'stands'), count(R, 'fell')))


if __name__ == '__main__':
    main()
