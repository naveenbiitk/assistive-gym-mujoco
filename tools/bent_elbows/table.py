"""Tables of card #524: python -m tools.bent_elbows.table FILE.csv ... [--misses]; the marks of its one test: python -m tools.bent_elbows.table --marks FOLDER

Rows of tools/bent_elbows/many.py. A person whose sleeve was not on at the start doesn't count, for any method, as in card #516.
"""
import csv
import json
import sys

from tools.compare.run import sign
from tools.over_hand.table import line, number, versus

OLD = 'script, both ends|slow=0.03'
NEW = "script, both ends|slow=0.03|up_there=True|then={'retry':6,'straight':0.08,'stop':8.0}|first=(100,{'ahead':0.10,'speed':0.5,'times':3,'enough':3,'quit':8.0,'off':0.04,'loop':0.03,'drop':0.24,'behind':1.0,'feel':5.0},{'quit':8.0},3)"
SIMPLE = 'follows|speed=0.0962|over=0.124|high=0.154|cuff=0|steps=700|slow=0.03'


def read(path):
    T = {}
    with open(path) as f:
        for r in csv.DictReader(f):
            if not r['start']:
                r['j'] = json.loads(r['raw'] or '{}')
                r['room'] = r['j'].get('room_as_asked_mm')
                T.setdefault(r['method'], {})[int(r['person'])] = r
    return T


def show(path, misses=False):
    print('\n## %s   (good at 10 N | at 15 N)' % path.split('/')[-1])
    T = read(path)
    for m, v in T.items():
        print('%-46s %s' % ({NEW: 'new', OLD: 'earlier', SIMPLE: 'simple'}.get(m, m)[:200], line(list(v.values()))))
    names = list(T)
    for a in names:
        for b in names[names.index(a) + 1:]:
            print('   %s -> %s: 10 N %s; 15 N %s' % (a[:30], b[:60], versus(T[a], T[b], 'good'), versus(T[a], T[b], 'good15')))
    for m, v in T.items() if misses else ():
        for p, r in sorted(v.items()):
            if r['good'] != '1':
                j = r['j']
                print('     miss | %s | %d %s %s | bend %s | on %s, %s N, %s | took %s' % ({NEW: 'new', OLD: 'earlier'}.get(m, m[:20]), p, r['robot'], r['cond'], j.get('bend'), r['up'], r['peak_n'], max(('down_n', 'reach_n', 'pull_n'), key=lambda k: j.get(k) or 0), j.get('took')))


def against(a, b, better):
    """On the people of both: how many have ``better`` in b and not in a, the other way round, and the sign test."""
    P = a.keys() & b.keys()
    up, down = (sum(better(y[p]) and not better(x[p]) for p in P) for x, y in ((a, b), (b, a)))
    return len(P), sum(better(a[p]) for p in P), sum(better(b[p]) for p in P), up, down, sign(up, down)


def marks(folder):
    good, soft = (lambda r: r['good'] == '1'), (lambda r: not r['error'] and number(r, 'peak_n') <= 10)      # noqa: E731
    met = lambda x: 'met' if x else 'MISSED'                                                             # noqa: E731
    T = {k: read('%s/%s.csv' % (folder, k)) for k in ('moist_today', 'dry_today', 'moist_half_step', 'moist_fine', 'dry_fine')}
    n, x, y, up, down, p = against(T['moist_half_step'][OLD], T['moist_fine'][OLD], soft)
    print('1. moist, earlier way, pressed with at most 10 N: today\'s mesh at half the step %d, finer mesh %d of %d; %d better, %d worse, p = %.2g: %s' % (x, y, n, up, down, p, met(up > down and p < 0.05)))
    for skin in ('moist', 'dry'):
        R = list(T[skin + '_fine'][OLD].values())
        k, over = sum(map(good, R)), sum(bool(r['error']) or number(r, 'peak_n') > 15 for r in R)
        print('2. %s, earlier way, finer mesh: good %d of %d, %.0f %%: %s' % (skin, k, len(R), 100 * k / len(R), met(k >= 0.8 * len(R))))
        print('3. %s, earlier way, finer mesh: over 15 N %d of %d, %.1f %%: %s' % (skin, over, len(R), 100 * over / len(R), met(over <= 0.05 * len(R))))
    n, x, y, up, down, p = against(T['moist_fine'][OLD], T['moist_fine'][NEW], good)
    print('4. moist, finer mesh: earlier way %d, new way %d of %d; %d better, %d worse, p = %.2g: %s' % (x, y, n, up, down, p, met(y - x <= 2)))
    n, x, y, up, down, p = against(T['moist_today'][OLD], T['moist_today'][NEW], good)
    print('5. moist, today\'s mesh: earlier way %d, new way %d of %d; %d better, %d worse, p = %.2g: %s' % (x, y, n, up, down, p, met(up > down and p < 0.01)))
    n, x, y, up, down, p = against(T['dry_today'][OLD], T['dry_today'][NEW], good)
    print('6. dry, today\'s mesh: earlier way %d, new way %d of %d; %d better, %d worse, p = %.2g: %s' % (x, y, n, up, down, p, met(y >= x - 1)))


if __name__ == '__main__':
    if '--marks' in sys.argv:
        marks(sys.argv[-1])
    else:
        for p in [x for x in sys.argv[1:] if not x.startswith('--')]:
            show(p, '--misses' in sys.argv)
