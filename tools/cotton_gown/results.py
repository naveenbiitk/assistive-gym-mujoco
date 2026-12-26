"""Tables of the cotton gown's rows (hub card #425).

    python -m tools.cotton_gown.results results/test/usual.csv results/test/real.csv ...
"""
import csv
import sys
from math import comb

import numpy as np

from tools.cotton_gown.run import good


def f(r, k):
    return float(r.get(k) or 0)


def low(r, k='low'):
    return min(f(r, k + '_l'), f(r, k + '_r'))


def why(r, most):
    """The first thing that went wrong."""
    if r['error']:
        return 'error'
    if good(r, most):
        return 'good'
    if min(f(r, 'held_l'), f(r, 'held_r')) <= 0.12:
        return 'a sleeve not up'
    if r['locked'] != '1':
        return 'lock open'
    if low(r) <= 0:
        return 'a sleeve slid down'
    return 'too hard: ' + r['what'].split(':')[0]


def share(k, n):
    """Rate with its 95 % interval (Wilson)."""
    if not n:
        return '-'
    p, z = k / n, 1.96
    c, h = (p + z * z / 2 / n) / (1 + z * z / n), z / (1 + z * z / n) * np.sqrt(p * (1 - p) / n + z * z / 4 / n / n)
    return '%d of %d (%.0f %%, %.0f to %.0f)' % (k, n, 100 * p, 100 * (c - h), 100 * (c + h))


def pairs(a, b, most):
    return pairs_by(a, b, most, good)


def pairs_by(a, b, most, count):
    """The same people in two ways: better with the first, worse, p (exact McNemar)."""
    both = [(count(a[k], most), count(b[k], most)) for k in a if k in b]
    up, down = sum(x > y for x, y in both), sum(x < y for x, y in both)
    n, k = up + down, min(up, down)
    return len(both), up, down, min(1.0, 2 * sum(comb(n, i) for i in range(k + 1)) / 2 ** n) if n else 1.0


def main():
    rows = []
    for p in sys.argv[1:]:
        with open(p) as x:
            rows += list(csv.DictReader(x))
    ways = {}
    for r in rows:
        ways.setdefault((r['way'], r['kind']), {})[int(r['person'])] = r
    for (way, kind), R in ways.items():
        v = list(R.values())
        print('\n== %s, %s bodies: %d people' % (way or 'ideal hands', kind, len(v)))
        for most in (10, 15):
            print('good at %d N: %s;' % (most, share(sum(good(r, most) for r in v), len(v))), ', '.join('%d %s' % (sum(why(r, most) == w for r in v), w) for w in sorted({why(r, most) for r in v} - {'good'})))
        print('closed %d; never over 10 N %d; an arm or a tool pressed over 10 N %d' % (sum(r['locked'] == '1' for r in v), sum(f(r, 'peak') <= 10 for r in v), sum(max(f(r, 'tool_n'), f(r, 'arm_n')) > 10 for r in v)))
        P, S = [f(r, 'peak') for r in v], [r for r in v if r['locked'] == '1']
        print('peak N: median %.1f, 90 %% %.1f, most %.1f; seconds: median %.0f, most %.0f' % (np.median(P), np.percentile(P, 90), max(P), np.median([f(r, 'seconds') - 10 for r in v]), max(f(r, 'seconds') - 10 for r in v)))
        if S:
            print('lower sleeve, middle on the upper arm: closed %.2f, 10 s later %.2f (least in the 10 s: over 0 for %d, 0.1 for %d, 0.2 for %d, 0.6 for %d of %d); its seam 10 s later %.2f; press alone %.1f N' % (np.median([low(r, 'lock') for r in S]), np.median([low(r, 'after') for r in S]),
                  *(sum(low(r) >= x for r in S) for x in (1e-9, 0.1, 0.2, 0.6)), len(S), np.median([low(r, 'hem') for r in S]), np.median([f(r, 'n_alone') for r in S])))
        for name, key in (('impairment', lambda r: r['impairment']), ('sex', lambda r: r['gender']), ('arm, cm round', lambda r: '%d to %d' % ((f(r, 'round_cm') // 4) * 4, (f(r, 'round_cm') // 4) * 4 + 4))):
            print(name + ':', '; '.join('%s %d/%d of %d' % (g, sum(good(r, 10) for r in w), sum(good(r, 15) for r in w), len(w)) for g in sorted({key(r) for r in v}) for w in [[r for r in v if key(r) == g]]))
    k = list(ways)
    for i in range(len(k)):
        for j in range(i + 1, len(k)):
            for most in (10, 15):
                n, up, down, p = pairs(ways[k[i]], ways[k[j]], most)
                if n:
                    print('%d N, %s / %s against %s / %s: the same %d people, %d better, %d worse, p = %.3g' % (most, *k[i], *k[j], n, up, down, p))


if __name__ == '__main__':
    main()
