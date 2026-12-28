"""Card 510's one test: people on their side, a bed that goes 20 cm down for them and a stop that goes by the cloth's pull, against card 450's path. Card 530's (--card 530): the bed alone. Goes on where it stopped.

    export ASSISTIVE_FRICTION=true ASSISTIVE_BODY=real ASSISTIVE_CHEST=measured
    python -m tools.larger_blanket.side_test --out rows.csv                # new people, each once a path, half on moist and half on dry skin
    python -m tools.larger_blanket.side_test --table rows.csv

Both paths with the cloth contact of a measured arm (card 513; card 530 with a pressed corner's stiffness counted once, tools/skin_contact/spots.py) at half the plan's step (0.005 s). One skin a person: for the same computing that shows a difference in a rare thing better than two skins of the same person, which are much alike.
"""
import argparse
import csv
import multiprocessing as mp
import os

os.environ.setdefault('OMP_NUM_THREADS', '1')

import numpy as np                                                                                       # noqa: E402

from tools.larger_blanket.face_test import SIDE, chance, most, number, pose                              # noqa: E402
from tools.larger_blanket.side import episode, fields                                                    # noqa: E402

OLD = '|%s|softer|bath70|stays'
# card: people of each body, where they come from, the scene, the new path
CARDS = {510: (200, {'real': range(750000, 750700), 'usual': range(751000, 751700)}, 'arm:0.005', OLD + '|lower'),
         530: (400, {'real': range(780000, 782000), 'usual': range(782000, 784000)}, 'arm, shared:0.005', OLD + '|bed_side=0.2')}


def people(card=510):
    """(body, person, skin), the two bodies in turn; the skins take turns within a body, and so within each of the three poses."""
    each, groups = CARDS[card][:2]
    side = {b: [p for p in g if pose(p) in SIDE][:each] for b, g in groups.items()}
    return [(b, side[b][i], ('dry', 'moist')[i // len(SIDE) % 2]) for i in range(each) for b in groups]


def pair(job):
    card, body, seed, skin = job
    scene, new = CARDS[card][2:]
    return [episode((body, way % skin, seed, scene)) for way in (new, OLD)]


def failed(r):
    return bool(r['error']) or 'face' in r['why'] or number(r, 'peak_n') > 10 or number(r, 'robot_person_n') > 10


HAS = {'FACE OR FORCE: face a miss, over 10 N, or stopped': failed,
       'face counts as a miss': lambda r: 'face' in r['why'],
       'over 2 % of the head after letting go': lambda r: number(r, 'face_after') > 0.02,
       'over 10 % of the head at any time': lambda r: number(r, 'face') > 0.10,
       'cloth over 10 N': lambda r: number(r, 'peak_n') > 10,
       'cloth over 15 N': lambda r: number(r, 'peak_n') > 15,
       'robot over 1 N on the person': lambda r: number(r, 'robot_person_n') > 1,
       'stopped or not started': lambda r: bool(r['error']),
       'at least 90 % covered': lambda r: not r['error'] and number(r, 'share') >= 0.9,
       'good at 10 N': lambda r: int(r['good']) == 1,
       'good at 15 N': lambda r: int(r['good15']) == 1}


def compare(name, by, keys, card):
    n = len(keys)
    print('\n## %s: %d people' % (name, n))
    pick = np.random.default_rng(card).integers(n, size=(10000, n))
    for w, f in HAS.items():
        a, b = (np.array([bool(f(by[(*k, p)])) for k in keys]) for p in ('old', 'new'))
        gone, more, lo, hi = int((a & ~b).sum()), int((b & ~a).sum()), *most(int(b.sum()), n)
        d = 100 * (b.astype(float) - a)
        print('%-50s %3d -> %3d (%5.2f -> %5.2f %%, new %.2f to %.2f) | %d no longer, %d newly, p = %.2g | %+.2f points (%+.2f to %+.2f)' % (
            w, a.sum(), b.sum(), 100 * a.mean(), 100 * b.mean(), 100 * lo, 100 * hi, gone, more, chance(gone, more), d.mean(), *np.percentile(d[pick].mean(axis=1), (2.5, 97.5))))


def table(path, card):
    with open(path) as f:
        rows = list(csv.DictReader(f))
    by = {(r['body'], int(r['person']), r['way'].split('|')[1], 'old' if r['way'].endswith('stays') else 'new'): r for r in rows}
    keys = [k for k in people(card) if (*k, 'old') in by and (*k, 'new') in by]
    print('%d of %d pairs' % (len(keys), len(people(card))))
    compare('EVERYBODY (the main question)', by, keys, card)
    for b in CARDS[card][1]:
        compare(b, by, [k for k in keys if k[0] == b], card)
    for s in ('dry', 'moist'):
        compare(s, by, [k for k in keys if k[2] == s], card)
    for q in SIDE:
        compare(q, by, [k for k in keys if pose(k[1]) == q], card)
    wide = [k for k in keys if number(by[(*k, 'new')], 'waist_cm') > 110]
    if wide:
        compare('waist over 110 cm', by, wide, card)
    for p in ('old', 'new'):
        f = sorted(number(by[(*k, p)], 'peak_n') for k in keys)
        print('\n%s: cloth middle %.1f, most %.1f N; robot on the person at most %.2f N; cover, mean of the runs that ended: %.3f' % (p, f[len(f) // 2], f[-1], max(number(by[(*k, p)], 'robot_person_n') for k in keys), np.mean([number(by[(*k, p)], 'share') for k in keys if not by[(*k, p)]['error']])))
        for k in keys:
            r = by[(*k, p)]
            if failed(r):
                print('  ', *k, pose(k[1]), r['gender'], 'waist', r['waist_cm'], '| cloth %s N on the %s | face on the way %s, after %s | covered %s | %s' % (r['peak_n'], r['part'], r['face'], r['face_after'], r['share'], r['error'][:60]))


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('--card', type=int, default=510, choices=CARDS)
    a.add_argument('--workers', type=int, default=4)
    a.add_argument('--out')
    a.add_argument('--table')
    a = a.parse_args()
    if a.table:
        return table(a.table, a.card)
    assert os.environ.get('ASSISTIVE_BODY') == 'real' and os.environ.get('ASSISTIVE_FRICTION') == 'true' and os.environ.get('ASSISTIVE_CHEST') == 'measured'
    done, new = set(), not os.path.exists(a.out)
    if not new:
        with open(a.out) as f:
            done = {int(r['person']) for r in csv.DictReader(f)}
    jobs = [(a.card, *k) for k in people(a.card) if k[1] not in done]
    with open(a.out, 'a', newline='') as f, mp.get_context('spawn').Pool(a.workers, maxtasksperchild=4) as pool:
        w = csv.DictWriter(f, fields(), restval='', extrasaction='ignore')
        if new:
            w.writeheader()
        for i, rows in enumerate(pool.imap_unordered(pair, jobs)):      # a pair is written at once; nothing of the results is shown before the end
            w.writerows(rows)
            f.flush()
            if i % 20 == 19:
                print('%d of %d pairs' % (i + 1, len(jobs)), flush=True)


if __name__ == '__main__':
    main()
