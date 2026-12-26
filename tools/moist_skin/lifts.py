"""Tables of card 463 (sleeve off, one way for 10 and for 15 N): python -m tools.moist_skin.lifts FILE.csv ... [--misses]

A person whose sleeve was not on does not count; a stopped run is a miss. Low: the arm hangs low ('low', 'bent and low'), as in card 454.
"""
import csv
import json
import sys

from tools.moist_skin.both import pair, skin

NAMES = {'script, lifts|slow=0.03': 'new', 'script, both ends|slow=0.03': 'script', 'follows, both skins|slow=0.03': 'simple', 'follows, searched at 0.005|slow=0.03': 'simple, searched again'}


def read(paths):
    W = {}
    for path in paths:
        with open(path) as f:
            for r in csv.DictReader(f):
                if not r['start']:
                    W.setdefault((skin(r), NAMES.get(r['method'], r['method'])), {})[r['person']] = r
    return W


def main(paths, misses):
    W = read(paths)
    few = lambda v, k: {p: int(r[k]) for p, r in v.items()}              # noqa: E731
    for who, has in (('all arms', lambda r: True), ('low arms', lambda r: 'low' in r['cond']), ('other arms', lambda r: 'low' not in r['cond'])):
        print('\n## ' + who)
        T = {k: {p: r for p, r in v.items() if has(r)} for k, v in W.items()}
        for (s, m), v in sorted(T.items()):
            f = sorted((float(r['peak_n']) for r in v.values() if r['peak_n'] not in ('', '99.0')), reverse=True)
            t = sorted(json.loads(r['raw']).get('off_steps', 0) / 10 for r in v.values())
            n = lambda k: sum(int(r[k]) for r in v.values())            # noqa: B023, E731
            print('%-4s %-22s 10 N %d of %d (%.0f %%) | 15 N %d (%.0f %%) | sleeve still on %d | force: middle %.1f, largest %s N | over 15 N %d | robot itself over 10 N %d, most %.1f | %.0f s, at most %.0f | stopped %d' % (
                s, m, n('good'), len(v), 100 * n('good') / len(v), n('good15'), 100 * n('good15') / len(v), sum(r['up'] not in ('', '0') for r in v.values()), f[len(f) // 2], ', '.join('%.1f' % x for x in f[:3]), sum(x > 15 for x in f),
                sum(float(r['robot_n'] or 0) > 10 for r in v.values()), max(float(r['robot_n'] or 0) for r in v.values()), t[len(t) // 2], t[-1], sum(bool(r['error']) for r in v.values())))
        for s in sorted({s for s, _ in T}):
            for a in ('script', 'simple', 'simple, searched again'):
                if (s, a) in T and (s, 'new') in T:
                    print('   %-4s %s -> new, %d people: %s' % (s, a, len(T[s, a].keys() & T[s, 'new'].keys()), '; '.join('%s %s' % (n, pair(few(T[s, a], k), few(T[s, 'new'], k))) for k, n in (('good', '10 N'), ('good15', '15 N')))))
        for m in sorted({m for _, m in T}):
            if ('dry', m) in T and ('0.65', m) in T:
                print('   dry -> moist, %s: %s' % (m, pair(few(T['dry', m], 'good'), few(T['0.65', m], 'good'))))
    if misses:
        for (s, m), v in sorted(W.items()):
            if m == 'new':
                for r in v.values():
                    if not int(r['good']):
                        print(s, *(r[k] for k in ('person', 'robot', 'cond', 'up', 'peak_n', 'cloth_n', 'robot_n', 'error')), json.loads(r['raw']).get('took'), sep=' | ')


if __name__ == '__main__':
    main([p for p in sys.argv[1:] if not p.startswith('--')], '--misses' in sys.argv)
