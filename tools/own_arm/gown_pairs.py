"""The gown of card #425 on the same 40 people in the body as it was and in the repaired one (hub card #453).

    python -m tools.own_arm.gown_pairs
"""
import csv

from tools.cotton_gown.results import pairs, why

BEFORE, AFTER, PRESSED = 'tools/cotton_gown/results/test/arms.csv', 'tools/own_arm/results/gown/used_repaired.csv', 'tools/cotton_gown/results/test/own_arm.csv'


def rows(path):
    with open(path) as f:
        return {int(r['person']): r for r in csv.DictReader(f) if r['kind'] == 'real' and r.get('way', 'robot=1') == 'robot=1'}


if __name__ == '__main__':
    A, B, O = rows(BEFORE), rows(AFTER), {k: float(r['own_n']) for k, r in rows(PRESSED).items()}
    size = lambda p: float(B[p]['round_cm'])                                                             # noqa: E731
    groups = {'all': list(B)}
    groups.update(('arm %g to %g cm' % (lo, hi), [p for p in B if lo <= size(p) < hi]) for lo, hi in ((0, 31.4), (31.4, 35), (35, 38), (38, 50)))
    groups.update({'was free': [p for p in B if O[p] < 1], 'was pressed with 33 to 151 N': [p for p in B if 1 <= O[p] < 1000], 'was pressed with over 4000 N': [p for p in B if O[p] >= 1000]})
    for name, P in groups.items():
        print('%-30s %2d | 10 N %2d -> %2d | 15 N %2d -> %2d' % (name, len(P), *(sum(why(R[p], m) == 'good' for p in P) for m in (10, 15) for R in (A, B))))
    for name, R in (('before', A), ('repaired', B)):
        print(name, {w: sum(why(r, 10) == w for r in R.values()) for w in sorted({why(r, 10) for r in R.values()})}, 'a tool or arm over 10 N: %d; longest run %.1f h' % (sum(max(float(r['tool_n'] or 0), float(r['arm_n'] or 0)) > 10 for r in R.values()), max(float(r['wall']) for r in R.values()) / 3600))
    print('better, worse, p at 10 and 15 N:', pairs(B, A, 10)[1:], pairs(B, A, 15)[1:])
