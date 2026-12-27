"""The marks of card #516's test (PLAN.md): python -m tools.over_hand.marks FOLDER"""
import sys

from tools.compare.run import sign
from tools.over_hand.table import NEAR, number, read, same_in_both

NEW, OLD = 'script, both ends|slow=0.03', 'script|slow=0.03'
SIMPLE = 'follows|speed=0.0962|over=0.124|high=0.154|cuff=0|steps=700|slow=0.03'


def main(folder):
    W = same_in_both(read(['%s/%s.csv' % (folder, x) for x in ('dry_off_the_chair', 'dry_as_asked', 'moist_off_the_chair', 'dry_soft_end', 'dry_bone')]))
    get = lambda skin, wet, where, m: W['%s, wrist' % skin, wet, where, m]                                # noqa: E731
    good = lambda r, k='good': int(r[k] or 0)                                                            # noqa: E731
    off = 'arm off the chair'
    a, b = get('arm', 'dry', 'arm as asked', NEW), get('arm', 'dry', off, NEW)
    P = [p for p in a.keys() & b.keys() if a[p]['room'] < NEAR]
    up, down = sum(good(b[p]) > good(a[p]) for p in P), sum(good(b[p]) < good(a[p]) for p in P)
    print('1. less than 13 mm of room, new way, dry: as asked %d, off the chair %d of %d; %d better, %d worse, p = %.2g: %s' % (sum(good(a[p]) for p in P), sum(good(b[p]) for p in P), len(P), up, down, sign(up, down), 'met' if up > down and sign(up, down) < 0.01 else 'MISSED'))
    for wet, least in (('dry', 0.8), ('moist', 0.7)):
        n, s = get('arm', wet, off, NEW), get('arm', wet, off, SIMPLE)
        P = n.keys() & s.keys()
        up, down = sum(good(n[p]) > good(s[p]) for p in P), sum(good(n[p]) < good(s[p]) for p in P)
        print('2. %s: new %d, simple searched again %d of %d; %d better, %d worse, p = %.2g: %s' % (wet, sum(good(n[p]) for p in P), sum(good(s[p]) for p in P), len(P), up, down, sign(up, down), 'met' if up > down and sign(up, down) < 0.01 else 'MISSED'))
        k, over = sum(good(r) for r in n.values()), sum(number(r, 'peak_n') > 15 for r in n.values())
        print('3. %s: %d of %d, %.1f %%: %s' % (wet, k, len(n), 100 * k / len(n), 'met' if k / len(n) >= least else 'MISSED'))
        print('4. %s: over 15 N %d of %d, %.1f %%: %s' % (wet, over, len(n), 100 * over / len(n), 'met' if over / len(n) <= 0.05 else 'MISSED'))
    for end in ('soft end', 'bone'):
        x = get(end, 'dry', off, NEW)
        P = x.keys() & b.keys()
        n, m = sum(good(x[p]) for p in P), sum(good(b[p]) for p in P)
        print('5. %s: %d, arm %d of %d (15 N: %d, %d); largest press %.0f and %.0f N: %s' % (end, n, m, len(P), sum(good(x[p], 'good15') for p in P), sum(good(b[p], 'good15') for p in P), max(number(x[p], 'peak_n') for p in P), max(number(b[p], 'peak_n') for p in P), 'met' if abs(n - m) <= 2 else 'MISSED'))


if __name__ == '__main__':
    main(sys.argv[1])
