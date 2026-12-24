"""Tables of card 415: python -m tools.moist_skin.table tools/moist_skin/results/test_*.csv [--misses] [--poses]"""
import csv
import sys

from tools.base_clear.table import number, paired

PAIRS = (('|moist', '|moist|higher'), ('|dry', '|dry|higher'), ('|moist', '|moist|softer'), ('|dry', '|dry|softer'), ('|moist', '|moist|lies'), ('|moist|lies', '|moist|softer'), ('simple|moist', '|moist|higher'), ('simple|moist', '|moist|softer'),
         ('|dry', '|moist'), ('|dry|higher', '|moist|higher'), ('|dry|softer', '|moist|softer'))


def line(v):
    n, f = len(v), sorted(number(r, 'peak_n') for r in v)
    count = lambda w: sum(w in r['why'] for r in v)                                                      # noqa: E731
    return '10 N %3.0f %% (%d of %d), 15 N %3.0f %% (%d) | over 10 N %d, not in place %d, face %d, neck %d, stopped %d | cloth: middle %.1f, most %.1f N | robot on the person: most %.1f N' % (
        100 * sum(int(r['good']) for r in v) / n, sum(int(r['good']) for r in v), n, 100 * sum(int(r['good15']) for r in v) / n, sum(int(r['good15']) for r in v), sum(x > 10 for x in f), count('too little'), count('face'), count('neck'),
        sum(bool(r['error']) for r in v), f[n // 2], f[-1], max(number(r, 'robot_person_n') for r in v))


def main(paths, misses, poses):
    for path in paths:
        with open(path) as f:
            rows = list(csv.DictReader(f))
        print('\n##', path, len(rows), 'rows')
        for body in dict.fromkeys(r['body'] for r in rows):
            by = {w: {r['person']: r for r in rows if r['body'] == body and r['way'] == w} for w in sorted({r['way'] for r in rows if r['body'] == body}, key=lambda w: ('dry' not in w, 'moist' not in w, 'simple' in w, w))}
            for w, v in by.items():
                print('%-6s %-16s %s' % (body, w, line(list(v.values()))))
                if poses:
                    print('        ' + ', '.join('%s %d of %d' % (p, sum(int(r['good']) for r in v.values() if r['pose'] == p), sum(r['pose'] == p for r in v.values())) for p in sorted({r['pose'] for r in v.values()})))
            for a, b in PAIRS:
                if a in by and b in by:
                    both = by[a].keys() & by[b].keys()
                    x, y = ({k: by[w][k] for k in both} for w in (a, b))
                    print('    %s -> %s, %d people: %s' % (a, b, len(both), '; '.join('%s %d better, %d worse, p = %.2g' % (n, *paired(x, y, k)) for k, n in (('good', '10 N'), ('good15', '15 N')))))
        if misses:
            for r in rows:
                if not int(r['good']):
                    print('   ', *(r[k] for k in ('body', 'way', 'person', 'pose', 'gender', 'waist_cm', 'share', 'peak_n', 'robot_person_n', 'robot_scene_n', 'face', 'face_after', 'magnet', 'why', 'error')), sep=' | ')


if __name__ == '__main__':
    main([p for p in sys.argv[1:] if not p.startswith('--')], '--misses' in sys.argv, '--poses' in sys.argv)
