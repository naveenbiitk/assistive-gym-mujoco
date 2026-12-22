"""Scores PLAN_FURTHER.md: python -m tools.one_robot_sleeves.score_further old.csv new.csv"""
import csv
import math
import sys

LIMIT = 15.0


def load(path):
    with open(path) as f:
        return {(r['person'], r['bend']): r for r in csv.DictReader(f)}


def up(r):
    return not r['error'] and min(float(r['up_left']), float(r['up_right'])) >= 0.6


def soft(r):
    return not r['error'] and float(r['cloth_every_n'] or r['cloth_n']) <= LIMIT


def ring(r):
    return not r['error'] and r['ring_left'] == r['ring_right'] == '1'


def main():
    old, new = map(load, sys.argv[1:3])
    assert old.keys() == new.keys(), 'not the same people'
    share = lambda f, v: '%.0f %% (%d)' % (100 * sum(map(f, v)) / len(v), sum(map(f, v)))                # noqa: E731
    marks, touched, worst = {}, 0, 0.0
    for bend, name in (('0.0', 'about 90'), ('1.0', 'about 105')):
        ks = [k for k in old if k[1] == bend]
        print('elbows', name, '-', len(ks), 'people')
        for way, R in (('old stop', old), ('to 70 %', new)):
            v = [R[k] for k in ks]
            c = sorted(float(r['cloth_every_n']) for r in v if not r['error'])
            print('  %-9s good %s | both 60 %% up, any force %s | both on, whole ring %s | cloth over %g N %s, median %.1f, most %.0f N | no start %d' % (
                way, share(lambda r: up(r) and soft(r), v), share(up, v), share(ring, v), LIMIT, share(lambda r: not r['error'] and not soft(r), v), c[len(c) // 2], c[-1], sum(bool(r['error']) for r in v)))
        g = {w: {k: up(R[k]) and soft(R[k]) for k in ks} for w, R in (('old', old), ('new', new))}
        a, b = sum(g['new'][k] and not g['old'][k] for k in ks), sum(g['old'][k] and not g['new'][k] for k in ks)
        p = min(1.0, 2 * sum(math.comb(a + b, i) for i in range(min(a, b) + 1)) / 2 ** (a + b))
        print('  good: better %d, worse %d, p = %.2g' % (a, b, p))
        if bend == '0.0':
            marks[1], marks[2] = sum(g['new'].values()) >= 30, a > b and p < 0.01
        marks[3] = marks.get(3, True) and sum(ring(old[k]) for k in ks) - sum(ring(new[k]) for k in ks) <= 4
    for r in new.values():
        if not r['error']:
            t = max(float(r['person_n']), float(r['chair_n']))
            touched, worst = touched + (t > 0), max(worst, t)
    marks[4] = touched <= 4 and worst <= 20
    print('touched the person or the chair in %d of %d runs, most %.1f N' % (touched, len(new), worst))
    for k in sorted(marks):
        print('mark', k, 'passes' if marks[k] else 'MISSED')


if __name__ == '__main__':
    main()
