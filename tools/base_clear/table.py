"""Tables of card 424: python -m tools.base_clear.table tools/base_clear/results/test_*.csv [--misses]"""
import csv
import sys
from math import comb


def paired(a, b, key):
    """People better and worse with b than with a, and the two-sided sign test."""
    up, down = sum(int(b[k][key]) > int(a[k][key]) for k in b), sum(int(b[k][key]) < int(a[k][key]) for k in b)
    n = up + down
    return up, down, min(1.0, 2 * sum(comb(n, i) for i in range(min(up, down) + 1)) / 2 ** n) if n else 1.0


def number(r, k):
    return float(r[k]) if r.get(k) not in ('', None) else 0.0


def line(v):
    n = len(v)
    count = lambda w: sum(w in r['why'] for r in v)                                                      # noqa: E731
    robot = [number(r, 'robot_person_n') for r in v]
    return '%3.0f %% (%d of %d), 15 N %3.0f %% (%d) | too little %d, face %d, over 10 N %d, stopped or not started %d (not started %d) | robot on the person over 1 N %d, over 10 N %d, most %.0f N | cloth: middle %.1f, most %.1f N' % (
        100 * sum(int(r['good']) for r in v) / n, sum(int(r['good']) for r in v), n, 100 * sum(int(r['good15']) for r in v) / n, sum(int(r['good15']) for r in v), count('too little'), count('face'), sum(number(r, 'peak_n') > 10 for r in v),
        sum(bool(r['error']) for r in v), sum('not started' in r['error'] for r in v), sum(x > 1 for x in robot), sum(x > 10 for x in robot), max(robot), sorted(number(r, 'peak_n') for r in v)[n // 2], max(number(r, 'peak_n') for r in v))


def main(paths, misses):
    for path in paths:
        with open(path) as f:
            rows = list(csv.DictReader(f))
        print('\n##', path, len(rows), 'rows')
        for body in dict.fromkeys(r['body'] for r in rows):
            targets = sorted({r['target'] for r in rows})
            ways = sorted({r['way'] for r in rows if r['body'] == body}, key=lambda w: [x in w for x in ('light', 'after2', 'bed2', 'low2', 'clear2', 'down2', 'cut2')], reverse=True)
            for target in targets + ([None] if len(targets) > 1 else []):
                by = {w: {(r['person'], r['target']): r for r in rows if r['body'] == body and r['way'] == w and target in (None, r['target'])} for w in ways}
                full = max(map(len, by.values()))
                for w in ways:
                    if by[w] and (target or len(by[w]) == full):
                        print('%-11s %-11s %-12s %s' % (body, target or 'all', w, line(list(by[w].values()))))
                for i, w in enumerate(ways):
                    for u in ways[i + 1:]:
                        if by[w] and by[w].keys() == by[u].keys() and len(by[w]) == full:
                            print('    %s -> %s: %s' % (w, u, '; '.join('%s %d better, %d worse, p = %.4f' % (k, *paired(by[w], by[u], g)) for g, k in (('good', '10 N'), ('good15', '15 N')))))
                if body == 'real':
                    for lo, hi in ((0, 95), (95, 110), (110, 999)):
                        z = {w: [int(r['good']) for r in by[w].values() if lo <= float(r['waist_cm'] or 0) < hi] for w in ways}
                        print('    waist %d to %d cm: %s' % (lo, hi, ', '.join('%s %d of %d' % (w, sum(v), len(v)) for w, v in z.items() if v)))
        if misses:
            for r in rows:
                if not int(r['good']):
                    print('   ', *(r[k] for k in ('target', 'body', 'way', 'person', 'pose', 'gender', 'waist_cm', 'share', 'peak_n', 'robot_person_n', 'face_after', 'why', 'error')), sep=' | ')


if __name__ == '__main__':
    main([p for p in sys.argv[1:] if not p.startswith('--')], '--misses' in sys.argv)
