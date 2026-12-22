"""Scores CURVE_PLAN.md: python -m tools.arm_error.curve results/curve.csv"""
import sys
from collections import defaultdict

import numpy as np

from tools.arm_error.report import MEASURES, UNIT, load, third
from tools.dressing_path.run import sign_test

WAYS = (('script', ''), ('script', '2,2,0'), ('policy', ''))
NAMES = ('script', 'script, 2 cm margin', 'policy')


def main(path):
    cells = load(path)
    get = lambda who, kind, size, fix: {(e, *k): r for e in ('usual', 'bent') for k, r in cells[e, who, kind if size else 'none', float(size), fix].items()}    # noqa: E731
    table = {(kind, s, w): get(*w[:1], kind, s, w[1]) for kind, sizes in (('offset', (0, 1, 2, 3, 4, 6)), ('shake', (0, 1, 2, 4))) for s in sizes
             for w in WAYS if not (kind == 'shake' and w[1])}
    n = {len(c) for c in table.values()}
    rows = [r for c in cells.values() for r in c.values()]
    print('runs %d, per setting %s, errors %d, seeds %d' % (len(rows), n, sum(bool(r['error']) for r in rows), len({r['seed'] for r in rows})))
    print('no start pose per setting: %s' % {sum(bool(r['error']) for r in c.values()) for c in table.values()})
    for kind in ('offset', 'shake'):
        ways = [w for w in WAYS if (kind, 0, w) in table]
        print('\n%s, dressed / within the limit / median peak N\n| cm | %s |' % (kind, ' | '.join(NAMES[WAYS.index(w)] for w in ways)))
        for s in sorted({k[1] for k in table if k[0] == kind}):
            print('| %d | ' % s + ' | '.join('%d / %d / %.1f' % (*(sum(map(f, table[kind, s, w].values())) for f in MEASURES.values()),
                                                                np.median([float(r['peak_n']) for r in table[kind, s, w].values() if r['peak_n']])) for w in ways) + ' |')
    f = MEASURES['within limit']

    def compare(a, b):
        d = [f(a[k]) - f(b[k]) for k in a]
        seeds = defaultdict(int)
        for k, v in zip(a, d):
            seeds[k[2]] += v
        up, down = sum(v > 0 for v in seeds.values()), sum(v < 0 for v in seeds.values())
        p, q = sign_test(d.count(1), d.count(-1)), sign_test(up, down)
        print('  %d against %d; runs better %d, worse %d, p = %.2g; seeds better %d, worse %d, p = %.2g' % (sum(map(f, a.values())), sum(map(f, b.values())), d.count(1), d.count(-1), p, up, down, q))
        return sum(d), p

    plain, margin, policy = WAYS
    print('\nbar 1, exact arm: margin against none')
    print('  ' + ('pass' if compare(table['offset', 0, margin], table['offset', 0, plain])[0] >= -10 else 'MISSED'))
    print('bar 2, margin against none at 2 and 4 cm')
    got = [compare(table['offset', s, margin], table['offset', s, plain]) for s in (2, 4)]
    print('  ' + ('pass' if all(d > 0 and p < 0.01 for d, p in got) else 'MISSED'))
    print('bar 3, policy: 2 cm against exact')
    d, p = compare(table['offset', 2, policy], table['offset', 0, policy])
    print('  ' + ('pass' if d < 0 and p < 0.01 else 'MISSED'))
    print('\na third fewer than with the exact arm (5 to 95 % of 2,000 draws of the 30 seeds)')
    rng = np.random.default_rng(0)
    for kind in ('offset', 'shake'):
        sizes = [float(s) for s in sorted({k[1] for k in table if k[0] == kind})]
        for w in WAYS:
            if (kind, 0, w) not in table:
                continue
            for m, g in MEASURES.items():
                seeds = sorted({k[2] for k in table[kind, 0, w]})
                ok = np.array([[sum(g(r) for k, r in table[kind, int(s), w].items() if k[2] == x) for s in sizes] for x in seeds])
                say = lambda x: 'over %g' % sizes[-1] if x is None or x > sizes[-1] else '%.1f' % x                          # noqa: E731
                draws = [third(sizes, ok[rng.integers(0, len(ok), len(ok))].sum(axis=0)) or 1e9 for _ in range(2000)]
                print('  %s, %s, %s: %s %s (%s to %s)' % (kind, NAMES[WAYS.index(w)], m, say(third(sizes, ok.sum(axis=0))), UNIT[kind], *map(say, np.percentile(draws, (5, 95)))))
    for e in ('usual', 'bent'):
        print(e, {s: tuple(sum(f(r) for k, r in table['offset', s, w].items() if k[0] == e) for w in WAYS) for s in (0, 2, 4, 6)}, 'of', sum(k[0] == e for k in table['offset', 0, plain]))


if __name__ == '__main__':
    main(*sys.argv[1:])
