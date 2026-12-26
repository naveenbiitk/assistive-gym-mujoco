"""Tables of card 432, dry and moist skin side by side: python -m tools.moist_skin.both FILE.csv ... [--misses] [--by]

One person counts once a line; the towel's three places are counted one by one and compared person by person. A person whom no robot could begin with, or whose sleeve was not on, counts as a miss in sleeve on and not at all in sleeve off, as in the common command.
"""
import csv
import sys

from tools.compare.run import sign

NEW = {'sleeve on': 'way, both skins', 'sleeve off': 'script, both skins|slow=0.03', 'towel': 'script, both skins'}
OLD = {'sleeve on': 'way', 'sleeve off': 'script|slow=0.03', 'towel': 'script, repaired'}
THICK = 'script, thick bodies|slow=0.03'                                 # sleeve off on real sizes: card 418's script, the same as 'script, both skins' there


def skin(r):
    return dict(x.split('=') for x in r['more'].split('|') if x).get('friction', 'dry')


def persons(v, k):
    n = {}
    for r in v.values():
        n[r['person']] = n.get(r['person'], 0) + int(r[k])
    return n


def pair(x, y):
    """How many people the second way has better and worse, and the exact p of the sign test."""
    b, w = sum(y[p] > x[p] for p in x if p in y), sum(y[p] < x[p] for p in x if p in y)
    return '%d better, %d worse, p = %.2g' % (b, w, sign(b, w))


def main(paths, misses, by):
    T = {}
    for path in paths:
        with open(path) as f:
            for r in csv.DictReader(f):
                if not r['start']:
                    T.setdefault((r['task'], r['sizes'] or 'usual'), {}).setdefault((r['method'], skin(r)), {})[r['person'], r['cond'] if r['task'] == 'towel' else ''] = r
    for (task, _), W in T.items():                                       # the towel's new way is the old one on the chest and the lower legs: where it ran over the hips only, it has the old way's rows there
        for s in {s for _, s in W} if task == 'towel' else ():
            if (NEW[task], s) in W and (OLD[task], s) in W:
                W[NEW[task], s] = {**{k: r for k, r in W[OLD[task], s].items() if k[1] != 'middle'}, **W[NEW[task], s]}
    for (task, sizes), W in T.items():
        print('\n## %s, %s body' % (task, sizes))
        name = lambda m: 'PPO' if m.startswith('rl=') else 'simple, both skins' if m.startswith('follows') and 'both skins' in m else 'simple' if m.startswith('follows') else m      # noqa: E731
        for (m, s), v in sorted(W.items(), key=lambda kv: (kv[0][1] != 'dry', kv[0][1], kv[0][0])):
            n, f, g = len(v), sorted(float(r['peak_n'] or 99) for r in v.values() if not r['error'] or r['peak_n'] not in ('', '99.0')), lambda k: sum(int(r[k]) for r in v.values())      # noqa: B023
            print('%-5s %-32s 10 N %3.0f %% (%d of %d) | 15 N %3.0f %% (%d) | force: middle %.1f, most %.1f N | robot itself: most %.1f N | over 10 N %d, stopped %d' % (
                s, name(m), 100 * g('good') / n, g('good'), n, 100 * g('good15') / n, g('good15'), f[len(f) // 2], f[-1], max(float(r['robot_n'] or 0) for r in v.values()), sum(x > 10 for x in f), sum(bool(r['error']) for r in v.values())))
            if by:
                for k in ('cond', 'robot'):
                    q = {}
                    for r in v.values():
                        q.setdefault(r[k], []).append(int(r['good']))
                    print('         ' + ', '.join('%s %d of %d' % (a, sum(b), len(b)) for a, b in sorted(q.items()) if a))
            if misses and m == NEW[task]:
                for r in v.values():
                    if not int(r['good']):
                        print('        ', *(r[k] for k in ('person', 'robot', 'cond', 'gender', 'up', 'peak_n', 'cloth_n', 'robot_n', 'error')), sep=' | ')
        old = THICK if (THICK, 'dry') in W or (THICK, '0.65') in W else OLD[task]
        others = [m for m, _ in W if m.startswith('follows')]
        for s in dict.fromkeys(s for _, s in W):
            for a, b in [(old, NEW[task]), *((m, NEW[task]) for m in dict.fromkeys(others))]:
                if (a, s) in W and (b, s) in W:
                    print('   %-5s %s -> %s: %s' % (s, name(a), name(b), '; '.join('%s %s' % (n, pair(persons(W[a, s], k), persons(W[b, s], k))) for k, n in (('good', '10 N'), ('good15', '15 N')))))
        if task == 'towel':
            for (m, s), v in sorted(W.items(), key=lambda kv: (kv[0][1], kv[0][0])):
                print('   %-5s %s: %s' % (s, name(m), ', '.join('%s %s' % (c, ' / '.join(str(sum(int(r[k]) for (_, x), r in v.items() if x == c)) for k in ('good', 'good15')) + ' of %d' % sum(x == c for _, x in v)) for c in ('chest', 'middle', 'lower legs'))))
            hips = lambda v: persons({k: r for k, r in v.items() if k[1] == 'middle'}, 'good')             # noqa: E731
            for s in dict.fromkeys(s for _, s in W):
                if (old, s) in W and (NEW[task], s) in W:
                    print('   %-5s over the hips only, %s -> %s: %s' % (s, old, NEW[task], pair(hips(W[old, s]), hips(W[NEW[task], s]))))
        for m in dict.fromkeys(m for m, _ in W):
            if (m, 'dry') in W and (m, '0.65') in W:
                print('   dry -> 0.65, %s: %s' % (name(m), pair(persons(W[m, 'dry'], 'good'), persons(W[m, '0.65'], 'good'))))


if __name__ == '__main__':
    main([p for p in sys.argv[1:] if not p.startswith('--')], '--misses' in sys.argv, '--by' in sys.argv)
