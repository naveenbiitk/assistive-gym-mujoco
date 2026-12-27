"""Tables of card 429: python -m tools.larger_blanket.table tools/larger_blanket/results/test_*.csv [--misses]"""
import csv
import sys

from tools.base_clear.table import number, paired

PAIRS = (('|moist|softer', '|moist|softer|bath70'), ('|dry|softer', '|dry|softer|bath70'), ('|moist|softer|old light', '|moist|softer|bath70'), ('|moist|softer', '|moist|softer|old light'),
         ('|moist|softer|bath70', '|moist|softer|bath70|stays'), ('|dry|softer|bath70', '|dry|softer|bath70|stays'), ('|moist|softer', '|moist|softer|bath70|stays'), ('|dry|softer', '|dry|softer|bath70|stays'))       # the last four: card 450


def line(v):
    n, f = len(v), sorted(number(r, 'peak_n') for r in v)
    count = lambda w: sum(w in r['why'] for r in v)                                                      # noqa: E731
    return '10 N %3.0f %% (%d of %d), 15 N %3.0f %% (%d) | over 10 N %d, too little %d, face %d, stopped or not started %d | cloth: middle %.1f, most %.1f N | robot on the person: most %.1f N' % (
        100 * sum(int(r['good']) for r in v) / n, sum(int(r['good']) for r in v), n, 100 * sum(int(r['good15']) for r in v) / n, sum(int(r['good15']) for r in v), sum(x > 10 for x in f), count('too little'), count('face'), sum(bool(r['error']) for r in v),
        f[n // 2], f[-1], max(number(r, 'robot_person_n') for r in v))


def main(paths, misses):
    for path in paths:
        with open(path) as f:
            rows = [dict(r, face_free=int('face' not in r['why'])) for r in csv.DictReader(f)]
        print('\n##', path, len(rows), 'rows')
        for body in dict.fromkeys(r['body'] for r in rows):
            by = {w: {r['person']: r for r in rows if (r['body'], r['way']) == (body, w)} for w in sorted({r['way'] for r in rows if r['body'] == body})}
            for w, v in by.items():
                print('%-6s %-26s %s' % (body, w, line(list(v.values()))))
                if body == 'real':
                    for key in ('good', 'good15'):
                        print('        %s, waist %s' % ('10 N' if key == 'good' else '15 N', ', '.join('%s %d of %d' % (name, sum(int(r[key]) for r in q), len(q)) for name, lo, hi in (('under 95', 0, 95), ('95 to 110', 95, 110), ('over 110 cm', 110, 999))
                              for q in [[r for r in v.values() if lo <= float(r['waist_cm'] or 0) < hi]])))
            for a, b in PAIRS:
                if a in by and b in by:
                    both = by[a].keys() & by[b].keys()
                    x, y = ({k: by[w][k] for k in both} for w in (a, b))
                    print('    %s -> %s, %d people: %s' % (a, b, len(both), '; '.join('%s %d better, %d worse, p = %.2g' % (n, *paired(x, y, k)) for k, n in (('good', '10 N'), ('good15', '15 N'), ('face_free', 'face')))))
        if misses:
            for r in rows:
                if not int(r['good']):
                    print('   ', *(r[k] for k in ('body', 'way', 'person', 'pose', 'gender', 'waist_cm', 'share', 'peak_n', 'above', 'beside', 'face', 'face_after', 'why', 'error')), sep=' | ')


if __name__ == '__main__':
    main([p for p in sys.argv[1:] if not p.startswith('--')], '--misses' in sys.argv)
