"""Card 326: rates, pairs against the exact position, and the cause of each failure. Run in the root of the repository:
    python tools/blanket_cover/wrong_place.py"""
import csv
import math
import os
import sys

sys.path.insert(0, os.getcwd())
from tools.bib_place.run import good as bib_good                     # noqa: E402
from tools.blanket_cover.run import good as blanket_good             # noqa: E402

read = lambda p: list(csv.DictReader(open(p)))                       # noqa: E731


def causes(r, task):
    if r['error']:
        return ['stopped, stuck']
    v = lambda k: float(r[k])                                        # noqa: E731
    if task == 'blanket':
        t = [('body less than 90 % covered', v('cover_min') < .9), ('head covered', v('head_max') > .10 or v('head_after') > .02), ('cloth over 20 N', v('cloth_n') > 20),
             ('robot presses', max(v('robot_person_n'), v('robots_n')) > 1 or v('robot_bed_n') > 5)]
    else:
        t = [('chest less than 90 % covered', v('cover_min') < .9), ('face covered', v('face_max') > .02), ('neck over 2 N', v('neck_n') > 2), ('cloth over 12 N', v('cloth_n') > 12),
             ('robot presses', max(v('robot_person_n'), v('robots_n'), v('robot_chair_n')) > 1)]
    return [n for n, x in t if x] or ['other']


for task, good in (('blanket', blanket_good), ('bib', bib_good)):
    base = {r['person']: r for r in read('tools/%s/results/test.csv' % dict(blanket='blanket_cover', bib='bib_place')[task]) if r['way'] == 'ours'}
    rows = read('tools/blanket_cover/results/wrong_place_%s.csv' % task)
    for way in ['ours'] + sorted({r['way'] for r in rows}):
        L = {r['person']: r for r in (base.values() if way == 'ours' else rows) if r['way'] == way}
        n = sum(map(good, L.values()))
        gain = sum(good(L[p]) and not good(base[p]) for p in L)
        loss = sum(good(base[p]) and not good(L[p]) for p in L)
        p = min(1., 2 * sum(math.comb(gain + loss, k) for k in range(min(gain, loss) + 1)) / 2 ** (gain + loss)) if gain + loss else 1.
        why = {}
        for r in L.values():
            if not good(r):
                for c in causes(r, task):
                    why[c] = why.get(c, 0) + 1
        print('%-8s %-16s good %3.0f %% (%d of %d) | against exact: %d better, %d worse, p %.2g | %s' % (task, way, 100 * n / len(L), n, len(L), gain, loss, p, ', '.join('%s %d' % c for c in sorted(why.items(), key=lambda c: -c[1]))))
