"""Tables of card 472 (sleeve off without single hard presses): python -m tools.moist_skin.softly FILE.csv ... [--misses]

New: 'script, softly'. Old: card 463's way, 'script, lifts'. Simple: the simple controller searched again in card 463. A person whose sleeve was not on does not count; a stopped run is a miss.
"""
import csv
import json
import sys

from tools.compare.run import sign
from tools.moist_skin.both import skin

NAMES = {'script, softly|slow=0.03': 'new', 'script, lifts|slow=0.03': 'old', 'gives way, both skins|slow=0.03': 'simple'}
PHASES = dict(down_n='first move and ways round the elbow', reach_n='coming to the cuff', pull_n='pulling')


def read(paths):
    W = {}
    for path in paths:
        with open(path) as f:
            for r in csv.DictReader(f):
                if not r['start']:
                    W.setdefault((r.get('friction') or skin(r), NAMES.get(r['method'], r['method'])), {})[r['person']] = r
    return W


def force(r):
    return 0.0 if r['error'] else float(r['peak_n'])                     # a stopped run is a miss, not a press (corrected after the moist part of the test: before, it counted as 99 N, for every way alike)


def line(name, R):
    f, n = sorted(map(force, R), reverse=True), len(R)
    t = sorted(json.loads(r['raw']).get('off_steps', 0) / 10 for r in R)
    own = sorted((float(r['robot_n'] or 0) for r in R), reverse=True)
    print('%-14s 10 N %d of %d (%.1f %%) | 15 N %d (%.1f %%) | over 15 N %d | robot itself over 10 N %d, most %.1f, touched %d | sleeve still on %d | middle %.1f, largest %s N | %.0f s, at most %.0f | stopped %d' % (
        name, sum(int(r['good']) for r in R), n, 100 * sum(int(r['good']) for r in R) / n, sum(int(r['good15']) for r in R), 100 * sum(int(r['good15']) for r in R) / n, sum(x > 15 for x in f), sum(x > 10 for x in own), own[0], sum(x > 0.5 for x in own),
        sum(r['up'] not in ('', '0') for r in R), f[n // 2], ', '.join('%.1f' % x for x in f[:4]), t[n // 2], t[-1], sum(bool(r['error']) for r in R)))


def versus(a, b, what, pick):
    P = a.keys() & b.keys()
    better, worse = sum(pick(b[p]) > pick(a[p]) for p in P), sum(pick(b[p]) < pick(a[p]) for p in P)
    return '%s: %d and %d of %d, %d better, %d worse, p = %.2g' % (what, sum(pick(a[p]) for p in P), sum(pick(b[p]) for p in P), len(P), better, worse, sign(better, worse))


def main(paths, misses):
    W = read(paths)
    skins, names = sorted({s for s, _ in W}), sorted({m for _, m in W})
    W.update({('both', m): {(s, p): r for s in skins for p, r in W.get((s, m), {}).items()} for m in names})
    for s in (*skins, 'both'):
        for who, has in (('all arms', lambda r: True), ('low arms', lambda r: 'low' in r['cond'])):
            print('\n## %s, %s' % (s, who))
            T = {m: {p: r for p, r in W[s, m].items() if has(r)} for m in names if W.get((s, m))}
            for m, v in T.items():
                line(m, list(v.values()))
            for a in ('old', 'simple'):
                if a in T and 'new' in T:
                    print('   %s -> new' % a)
                    for what, pick in (('good at 10 N', lambda r: int(r['good'])), ('good at 15 N', lambda r: int(r['good15'])), ('not over 15 N', lambda r: int(force(r) <= 15)), ('robot itself not over 10 N', lambda r: int(float(r['robot_n'] or 0) <= 10))):
                        print('      ' + versus(T[a], T['new'], what, pick))
            if 'simple' in T and 'new' in T:                             # the simple controller ran on fewer people
                line('new, its people', [T['new'][p] for p in T['new'].keys() & T['simple'].keys()])
    if misses:
        print()
        for (s, m), v in sorted(W.items(), key=str):
            for p, r in sorted(v.items(), key=lambda kv: -force(kv[1])) if s != 'both' else ():
                if force(r) > (10 if m == 'new' else 15) or r['up'] not in ('', '0') or float(r['robot_n'] or 0) > 10:
                    j = json.loads(r['raw'])
                    print(m, s, *(r[k] for k in ('person', 'robot', 'cond', 'up', 'peak_n', 'cloth_n', 'robot_n', 'error')), max(PHASES, key=lambda k: j.get(k) or 0), j.get('touch') or '', j.get('took'), sep=' | ')


if __name__ == '__main__':
    main([p for p in sys.argv[1:] if not p.startswith('--')], '--misses' in sys.argv)
