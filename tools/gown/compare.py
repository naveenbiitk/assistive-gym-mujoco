"""python -m tools.gown.compare rows.csv [more.csv ...]: every way, by impairment, and beside the first way named on the same people (two-sided sign test)."""
import csv
import sys
from collections import Counter
from math import comb

import numpy as np

from tools.gown.run import judge


def sign_test(a, b):
    n, k = a + b, min(a, b)
    return min(1.0, 2 * sum(comb(n, i) for i in range(k + 1)) / 2 ** n) if n else 1.0


def main(paths):
    ways = {}
    for path in paths:
        with open(path) as f:
            for r in csv.DictReader(f):
                ways.setdefault(r['way'], {})[int(r['person'])] = r
    for way, v in ways.items():
        J, peak = [judge(r) for r in v.values()], [float(r['peak']) for r in v.values()]
        low = [min(float(r['low_l']), float(r['low_r'])) for r in v.values()]
        late = [min(float(r['after_l']), float(r['after_r'])) for r in v.values()]
        n, s = len(J), {k: sum(j[k] for j in J) for k in ('good', 'up', 'closed', 'on', 'soft')}
        print('%s\n  good %d of %d (%.0f %%): up %d, closed %d, on %d, within 10 N %d (%.0f %%)' % (way or 'ideal hands, the script as it stands', s['good'], n, 100 * s['good'] / n, s['up'], s['closed'], s['on'], s['soft'], 100 * s['soft'] / n))
        print('  largest force: median %.1f, 95th of 100 %.1f, most %.1f N' % (np.median(peak), np.percentile(peak, 95), max(peak)))
        print('  after letting go: a third of the upper arm on both sides %d, 60 percent %d, median of the lower sleeve %.2f' % (sum(x >= 1 / 3 for x in low), sum(x >= 0.6 for x in late), np.median(low)))
        kinds = {k: [judge(r)['good'] for r in v.values() if r['impairment'] == k] for k in ('none', 'weakness', 'limits', 'tremor')}
        print('  ' + ', '.join('%s %d of %d' % (k, sum(x), len(x)) for k, x in kinds.items()))
        print('  what failed:', dict(Counter(' + '.join(k for k in ('up', 'closed', 'on', 'soft') if not j[k]) for j in J if not j['good'])))
        if any(float(r.get('near') or 0) for r in v.values()):
            x = lambda k: [float(r[k]) for r in v.values()]                                              # noqa: E731
            print('  the arms: touched the person in %d runs, most %.1f N; clamp at most %.2f m off its place; joint torque at most %.2f of the limit (median %.2f); arm on arm %.1f N'
                  % (sum(t > 0 for t in x('touch')), max(x('touch')), max(x('off')), max(x('load')), np.median(x('load')), max(x('arms'))))
    first, *rest = ways
    for way in rest:
        both = sorted(set(ways[first]) & set(ways[way]))
        a, b = ([judge(ways[w][k])['good'] for k in both] for w in (first, way))
        x, y = sum(p and not q for p, q in zip(a, b)), sum(q and not p for p, q in zip(a, b))
        print('"%s" beside "%s", the same %d people: %d and %d good; only the first %d, only the second %d, p = %.2g' % (first, way, len(both), sum(a), sum(b), x, y, sign_test(x, y)))


if __name__ == '__main__':
    main(sys.argv[1:])
