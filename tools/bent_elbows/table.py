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
        print('%-46s %s' % ({NEW: 'new', OLD: 'before', SIMPLE: 'simple'}.get(m, m)[:200], line(list(v.values()))))
    names = list(T)
    for a in names:
        for b in names[names.index(a) + 1:]:
            print('   %s -> %s: 10 N %s; 15 N %s' % (a[:30], b[:60], versus(T[a], T[b], 'good'), versus(T[a], T[b], 'good15')))
    for m, v in T.items() if misses else ():
        for p, r in sorted(v.items()):
            if r['good'] != '1':
                j = r['j']
                print('     miss | %s | %d %s %s | bend %s | on %s, %s N, %s | took %s' % ({NEW: 'new', OLD: 'before'}.get(m, m[:20]), p, r['robot'], r['cond'], j.get('bend'), r['up'], r['peak_n'], max(('down_n', 'reach_n', 'pull_n'), key=lambda k: j.get(k) or 0), j.get('took')))


def marks(folder):
    good = lambda v, k='good': sum(int(r[k] or 0) for r in v.values())                                    # noqa: E731
    met = lambda x: 'met' if x else 'MISSED'                                                             # noqa: E731
    for skin in ('moist', 'dry'):
        T, S = read('%s/%s.csv' % (folder, skin)), read('%s/%s_simple.csv' % (folder, skin))[SIMPLE]
        new, old = T[NEW], T[OLD]
        assert new.keys() == old.keys()
        n, P = len(new), new.keys() & S.keys()
        up, down = (sum((int(new[p]['good']) - int(old[p]['good'])) * s > 0 for p in new) for s in (1, -1))
        su, sd = (sum((int(new[p]['good']) - int(S[p]['good'])) * s > 0 for p in P) for s in (1, -1))
        over = [sum(number(r, 'peak_n') > 15 for r in v.values()) for v in (new, old)]
        if skin == 'moist':
            print('1. moist: before %d, new %d of %d; %d better, %d worse, p = %.2g: %s' % (good(old), good(new), n, up, down, sign(up, down), met(up > down and sign(up, down) < 0.01)))
            print('2. moist: %d of %d, %.0f %%: %s' % (good(new), n, 100 * good(new) / n, met(good(new) >= 0.8 * n)))
        else:
            print('4. dry: before %d, new %d of %d; %d better, %d worse: %s' % (good(old), good(new), n, up, down, met(good(new) >= good(old) - 1)))
        print('3. %s: over 15 N new %d (%.1f %%), before %d of %d: %s' % (skin, over[0], 100 * over[0] / n, over[1], n, met(over[0] <= 0.05 * n)))
        print('5. %s: new %d, simple %d of %d; %d better, %d worse, p = %.2g: %s' % (skin, sum(int(new[p]['good']) for p in P), sum(int(S[p]['good']) for p in P), len(P), su, sd, sign(su, sd), met(su > sd and sign(su, sd) < 0.01)))


if __name__ == '__main__':
    if '--marks' in sys.argv:
        marks(sys.argv[-1])
    else:
        for p in [x for x in sys.argv[1:] if not x.startswith('--')]:
            show(p, '--misses' in sys.argv)
