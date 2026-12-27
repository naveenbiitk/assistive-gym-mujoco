"""Tables of card #516: python -m tools.over_hand.table FILE.csv ... [--misses]

One line for every scene (arm as the task has it, or off the armrest), skin, contact and method. 'On the chair': less than 13 mm between the arm and the wheelchair in the posture as the task asks for it, a trembling arm at the worst end of
its swing. A person whose sleeve was not on at the start doesn't count, for any method. A person whom the garment presses with more than 10 N before the robot comes counts; how many there are stands beside it.
"""
import csv
import json
import sys

from tools.compare.run import sign

NEAR = 13.0


def read(paths):
    W = {}
    for path in paths:
        with open(path) as f:
            for r in csv.DictReader(f):
                if r['start']:
                    continue
                j = json.loads(r['raw'] or '{}')
                r['room'] = j.get('room_as_asked_mm')
                r['j'] = j
                W.setdefault(((r['skin'] or 'arm') + (', wrist' if r.get('wrist') else ''), 'moist' if r['moist'] else 'dry', 'arm off the chair' if r['clear'] else 'arm as asked', r['method']), {})[int(r['person'])] = r
    return W


def same_in_both(W):
    """Whoever has 30 mm of room as the task asks is the same person in both scenes and ran once, off the chair."""
    for (skin, wet, where, m), v in list(W.items()):
        if where == 'arm off the chair' and (skin, wet, 'arm as asked', m) in W:
            for p, r in v.items():
                if r['room'] is not None and r['room'] >= 30:
                    W[skin, wet, 'arm as asked', m].setdefault(p, r)
    return W


def number(r, k):
    return float(r[k]) if r.get(k) not in ('', None) else 0.0


def line(R):
    n = len(R)
    f = sorted((number(r, 'peak_n') for r in R if not r['error']), reverse=True)
    share = lambda k: '%d (%.0f %%)' % (sum(int(r[k] or 0) for r in R), 100 * sum(int(r[k] or 0) for r in R) / max(n, 1))                       # noqa: E731
    return '%s | %s | of %d | old count %d, %d | still on %d | through %d | over 10 N %d, over 15 N %d | robot itself over 10 N %d, most %.1f | middle %.1f, largest %s N | pressed before the robot came %d | stopped %d' % (
        share('good'), share('good15'), n, sum(int(r['old10'] or 0) for r in R), sum(int(r['old15'] or 0) for r in R), sum(r['up'] not in ('', '0') for r in R), sum(number(r, 'through') > 1 for r in R), sum(x > 10 for x in f), sum(x > 15 for x in f),
        sum(number(r, 'robot_n') > 10 for r in R), max([number(r, 'robot_n') for r in R] or [0]), f[len(f) // 2] if f else 0, ', '.join('%.0f' % x for x in f[:3]), sum(number(r, 'before_n') > 10 for r in R), sum(bool(r['error']) for r in R))


def versus(a, b, key):
    P = a.keys() & b.keys()
    up, down = sum(int(b[p][key] or 0) > int(a[p][key] or 0) for p in P), sum(int(b[p][key] or 0) < int(a[p][key] or 0) for p in P)
    return '%d and %d of %d, %d better, %d worse, p = %.2g' % (sum(int(a[p][key] or 0) for p in P), sum(int(b[p][key] or 0) for p in P), len(P), up, down, sign(up, down))


def main(paths, misses):
    W = same_in_both(read(paths))
    for where in dict.fromkeys(k[:3] for k in W):
        print('\n## contact %s, %s skin, %s   (good at 10 N | at 15 N)' % where)
        T = {k[3]: v for k, v in W.items() if k[:3] == where}
        for m, v in T.items():
            print('%-60s %s' % (m, line(list(v.values()))))
            if any(r['room'] is not None and r['room'] < NEAR for r in v.values()):
                for name, some in (('on the chair as asked', [r for r in v.values() if (r['room'] or 0) < NEAR]), ('others', [r for r in v.values() if (r['room'] or 0) >= NEAR])):
                    print('     %-55s %s' % (name, line(some)))
        names = list(T)
        for a in names:
            for b in names[names.index(a) + 1:]:
                print('   %s -> %s: 10 N %s; 15 N %s' % (a, b, versus(T[a], T[b], 'good'), versus(T[a], T[b], 'good15')))
        if misses:
            for m, v in T.items():
                for p, r in sorted(v.items()):
                    if r['good'] != '1':
                        j = r['j']
                        print('     miss | %s | %d %s %s | room %s | on %s, %s N, %s | before %s | took %s | %s %s' % (m[:28], p, r['robot'], r['cond'], r['room'], r['up'], r['peak_n'], max(('down_n', 'reach_n', 'pull_n'), key=lambda k: j.get(k) or 0), r['before_n'], j.get('took'), r['left_at_cm'], r['error']))


if __name__ == '__main__':
    main([p for p in sys.argv[1:] if not p.startswith('--')], '--misses' in sys.argv)
