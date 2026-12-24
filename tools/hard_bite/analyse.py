"""Tables and pass marks from the csv files: ``python -m tools.hard_bite.analyse tools/hard_bite/results/test``"""
import csv
import glob
import os
import sys

import numpy as np

from tools.feed_faces.analyse import num, paired, share
from tools.hard_bite.people import GROUPS

ORDER = ('hand', 'told', 'sight', 'old', 'hand-own', 'sight-limits', 'sight-repaired', 'no-drop', 'gym-motors', 'grip', 'off10')


def load(folder):
    d = {}
    for name in sorted(glob.glob(os.path.join(folder, '*.csv'))):
        way, group = os.path.basename(name).rsplit('-', 3)[:2]
        d.setdefault(way, {}).setdefault(group, {}).update({int(r['seed']): r for r in csv.DictReader(open(name))})
    return d


def count(rows, f):
    return sum(bool(f(r)) for r in rows if r.get('eaten') not in (None, ''))


OUT, FOOD, ADDED, NET, DEEP = (lambda r: float(r['out_mm']) >= 10), (lambda r: int(r['eaten']) >= 6), (lambda r: float(r['added']) <= 10), (lambda r: float(r['net']) <= 10), (lambda r: float(r['deep_mm']) <= 55)
FED, STRICT = (lambda r: r['fed'] == '1'), (lambda r: r['good'] == '1')


def pairs(a, b, key='fed'):
    return paired({s: dict(good=r[key]) for s, r in a.items()}, {s: dict(good=r[key]) for s, r in b.items()})


def main(folder):
    d = load(folder)
    print('| Way | Group | Fed well | 6 of 8 in the mouth | Spoon out again | Added force never above 10 N | Push or pull on the head never above 10 N | Not too deep | Fed well by card 374\'s stricter count |\n|---|---|---|---|---|---|---|---|---|')
    for w in ORDER:
        for g in GROUPS:
            r = list(d.get(w, {}).get(g, {}).values())
            if r:
                n = len(r)
                pct = lambda f: '%.0f %% (%d)' % (100 * count(r, f) / n, count(r, f))
                print('| %s | %s | %s | %s |' % (w, g, share(count(r, FED), n), ' | '.join(pct(f) for f in (FOOD, OUT, ADDED, NET, DEEP, STRICT))))
                if any(x.get('error') for x in r):
                    print('| | | %d with an error, counted as not fed | | | | | | |' % sum(bool(x.get('error')) for x in r))
    print('\nForces, N, middle / 90 % / most, and how long the added force was above 10 N (ms, middle and most of those that were)\n')
    for w in ORDER[:7]:
        for g in GROUPS:
            r = [x for x in d.get(w, {}).get(g, {}).values() if x.get('added')]
            if r:
                over = [float(x['over_added_ms']) for x in r if float(x['over_added_ms']) > 0] or [0]
                p = lambda k: '%.1f / %.1f / %.1f' % tuple(np.percentile(num(r, k), [50, 90, 100]))
                print('* %s, %s: all %s; added %s; on the head as a whole %s; above 10 N in %d, for %.0f and %.0f ms; %.0f s' % (w, g, p('force'), p('added'), p('net'), sum(float(x['added']) > 10 for x in r), np.median(over), max(over), np.median(num(r, 'seconds'))))
    print('\nThe same people, paired (exact McNemar test)\n')
    for a, b in (('sight-repaired', 'sight'), ('told', 'old'), ('sight', 'old'), ('told', 'hand'), ('told', 'sight'), ('told', 'no-drop'), ('told', 'gym-motors'), ('told', 'grip'), ('told', 'off10')):
        for g in GROUPS:
            if g in d.get(a, {}) and g in d.get(b, {}):
                t, s = pairs(d[a][g], d[b][g]), pairs(d[a][g], d[b][g], 'good')
                print('* %s: %s %d, %s %d of %d: %+.0f points, %d better, %d worse, p = %.2g (by the stricter count %d and %d, p = %.2g)' % (g, a, t['a'], b, t['b'], t['n'], t['points'], t['only_a'], t['only_b'], t['p'], s['a'], s['b'], s['p']))
    print('\nWhy not fed\n')
    for w in [w for w in ('told', 'sight', 'old', 'sight-limits', 'sight-repaired') if w in d]:
        for g in GROUPS:
            r = [x for x in d.get(w, {}).get(g, {}).values() if x['fed'] != '1' and x.get('eaten')]
            print('* %s, %s: %d not fed; too little food %d, added force %d, push or pull %d, spoon not out %d, too deep %d, not sure of the face %d' % (
                w, g, len(r), *(sum(not f(x) for x in r) for f in (FOOD, ADDED, NET, OUT, DEEP)), sum(x.get('unsure') == '1' for x in r)))
    print('\nPass marks\n')
    rate = lambda w, g, f=FED: 100 * count(d[w][g].values(), f) / len(d[w][g])
    say = lambda k, what, ok: print('%s. %s: %s' % (k, what, 'met' if ok else 'MISSED'))
    if all(g in d.get(w, {}) for w in ('told', 'sight', 'old') for g in GROUPS):
        from tools.hard_bite.marks import TOLD, SIGHT, COMES_OUT, PUSH, BETTER
        say(1, 'told ' + ', '.join('%s %.0f (at least %d)' % (g, rate('told', g), TOLD[g]) for g in GROUPS), all(rate('told', g) >= TOLD[g] for g in GROUPS))
        say(2, 'by sight ' + ', '.join('%s %.0f (at least %d)' % (g, rate('sight', g), SIGHT[g]) for g in GROUPS), all(rate('sight', g) >= SIGHT[g] for g in GROUPS))
        out = [rate('sight', g, OUT) for g in GROUPS]
        say(3, 'by sight, spoon out again, %s (each at least %d)' % (' '.join('%.0f' % x for x in out), COMES_OUT), min(out) >= COMES_OUT)
        net = [rate('sight', g, NET) for g in GROUPS]
        say(4, 'by sight, push or pull on the head never above 10 N, %s (each at least %d)' % (' '.join('%.0f' % x for x in net), PUSH), min(net) >= PUSH)
        t = pairs(d['told']['early'], d['old']['early'])
        say(5, 'early closers, told, new against old: %+.0f points (at least %d), p = %.2g (below 0.01)' % (t['points'], BETTER, t['p']), t['points'] >= BETTER and t['p'] < 0.01)


if __name__ == '__main__':
    main(sys.argv[1])
