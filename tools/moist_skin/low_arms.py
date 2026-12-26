"""Tables of card 454 (sleeve off, low arms): python -m tools.moist_skin.low_arms FILE.csv ... [--misses]

A person whose sleeve was not on does not count; a stopped run is a miss. Low: the arm hangs low, straight at the elbow as in the start or bent further ('low', 'bent and low').
"""
import csv
import sys

from tools.moist_skin.both import pair, skin

OLD, NEW, SIMPLE = 'script, both skins|slow=0.03', 'script, both ends|slow=0.03', 'follows, both skins|slow=0.03'


def main(paths, misses):
    W = {}
    for path in paths:
        with open(path) as f:
            for r in csv.DictReader(f):
                if not r['start']:
                    W.setdefault((skin(r), 'PPO' if r['method'].startswith('rl=') else r['method']), {})[r['person']] = r
    for who, has in (('all arms', lambda r: True), ('low arms', lambda r: 'low' in r['cond']), ('other arms', lambda r: 'low' not in r['cond'])):
        print('\n## ' + who)
        T = {k: {p: r for p, r in v.items() if has(r)} for k, v in W.items()}
        for (s, m), v in sorted(T.items()):
            f = sorted((float(r['peak_n']) for r in v.values() if r['peak_n'] not in ('', '99.0')), reverse=True)
            n = lambda k: sum(int(r[k]) for r in v.values())            # noqa: B023, E731
            print('%-4s %-30s 10 N %d of %d (%.0f %%) | 15 N %d (%.0f %%) | sleeve still on %d | force: middle %.1f, largest %s N | over 15 N %d | robot itself over 10 N %d, most %.1f | stopped %d' % (
                s, m, n('good'), len(v), 100 * n('good') / len(v), n('good15'), 100 * n('good15') / len(v), sum(r['up'] not in ('', '0') for r in v.values()), f[len(f) // 2], ', '.join('%.1f' % x for x in f[:3]), sum(x > 15 for x in f),
                sum(float(r['robot_n'] or 0) > 10 for r in v.values()), max(float(r['robot_n'] or 0) for r in v.values()), sum(bool(r['error']) for r in v.values())))
        few = lambda v, k: {p: int(r[k]) for p, r in v.items()}          # noqa: E731
        for s in sorted({s for s, _ in T}):
            for a in (OLD, SIMPLE, 'PPO'):
                if (s, a) in T and (s, NEW) in T:
                    print('   %-4s %s -> new, %d people: %s' % (s, a, len(T[s, a].keys() & T[s, NEW].keys()), '; '.join('%s %s' % (n, pair(few(T[s, a], k), few(T[s, NEW], k))) for k, n in (('good', '10 N'), ('good15', '15 N')))))
        for m in (OLD, NEW, SIMPLE):
            if ('dry', m) in T and ('0.65', m) in T:
                print('   dry -> moist, %s: %s' % (m, pair(few(T['dry', m], 'good'), few(T['0.65', m], 'good'))))
    if misses:
        for (s, m), v in sorted(W.items()):
            if m == NEW:
                for r in v.values():
                    if not int(r['good']):
                        print(s, *(r[k] for k in ('person', 'robot', 'cond', 'up', 'peak_n', 'cloth_n', 'robot_n', 'error')), sep=' | ')


if __name__ == '__main__':
    main([p for p in sys.argv[1:] if not p.startswith('--')], '--misses' in sys.argv)
