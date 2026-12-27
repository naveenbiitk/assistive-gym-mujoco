"""Card 493's one test: does card 450's path cover fewer faces than the path before it? Goes on where it stopped.

    export ASSISTIVE_FRICTION=true ASSISTIVE_BODY=real ASSISTIVE_CHEST=measured
    python -m tools.larger_blanket.face_test --out rows.csv                # new people, each once a path and a skin
    python -m tools.larger_blanket.face_test --table rows.csv

Every person on the back of both groups, and of those on the side the first half: on the side the two paths are nearly always the same run. The new path runs first. Where it did nothing that the old one would not do (``acted`` is 0), the old path's run is the same
step for step, and its row is a copy (``copied`` is 1). Every tenth person runs both paths all the same, as a check.
"""
import argparse
import csv
import math
import multiprocessing as mp
import os

os.environ.setdefault('OMP_NUM_THREADS', '1')

import numpy as np                                                                                       # noqa: E402

from tools.blanket_cover.scene import POSES                                                              # noqa: E402
from tools.larger_blanket.run import FIELDS, NEW_493, episode                                            # noqa: E402

GROUPS = {'real': range(730000, 730700), 'usual': range(731000, 731700)}
SIDE = ('left side', 'right side', 'curled up')
SKINS, OLD, STAYS = ('moist', 'dry'), '|%s|softer|bath70', '|%s|softer|bath70|stays'
ROW = (*FIELDS, 'copied')


def pose(seed):
    return list(POSES)[seed % len(POSES)]


def people():
    """(body, person), the two bodies in turn."""
    return [(b, g[i]) for i in range(700) for b, g in GROUPS.items() if pose(g[i]) not in SIDE or i < 350]


def pair(job):
    """The rows of one person on one skin."""
    body, seed, skin = job
    new = dict(episode((body, STAYS % skin, seed)), copied=0)
    if new['acted'] or new['error'] or seed % 10 == 3:
        return [new, dict(episode((body, OLD % skin, seed)), copied=0)]
    return [new, dict(new, way=OLD % skin, copied=1)]


def chance(b, c):
    """The exact paired test, two-sided: ``b`` changed one way and ``c`` the other."""
    n = b + c
    return min(1.0, 2 * sum(math.comb(n, i) for i in range(min(b, c) + 1)) / 2 ** n) if n else 1.0


def most(k, n):
    """Upper and lower end of the 95 % interval of k of n (Clopper-Pearson), by halving."""
    def tail(p, lo, hi):
        return sum(math.exp(math.lgamma(n + 1) - math.lgamma(i + 1) - math.lgamma(n - i + 1) + (i * math.log(p) if i else 0) + ((n - i) * math.log1p(-p) if n - i else 0)) for i in range(lo, hi + 1))

    def solve(f):
        a, b = 1e-12, 1 - 1e-12
        for _ in range(60):
            m = (a + b) / 2
            a, b = (m, b) if f(m) else (a, m)
        return a
    return (solve(lambda p: 1 - tail(p, 0, k - 1) < 0.025) if k else 0.0), (solve(lambda p: tail(p, 0, k) > 0.025) if k < n else 1.0)


def number(r, k):
    return float(r[k] or 0)


HAS = {'face counts as a miss': lambda r: 'face' in r['why'],
       'over 2 % of the head after letting go': lambda r: number(r, 'face_after') > 0.02,
       'over 5 % after letting go': lambda r: number(r, 'face_after') > 0.05,
       'over 10 % of the head at any time': lambda r: number(r, 'face') > 0.10,
       'over 2 % at any time': lambda r: number(r, 'face') > 0.02,
       'touches the head at all': lambda r: number(r, 'face') > 0,
       'good at 10 N': lambda r: int(r['good']) == 1,
       'good at 15 N': lambda r: int(r['good15']) == 1,
       'at least 90 % covered': lambda r: not r['error'] and number(r, 'share') >= 0.9,
       'cloth over 10 N': lambda r: number(r, 'peak_n') > 10,
       'cloth over 15 N': lambda r: number(r, 'peak_n') > 15,
       'robot over 1 N on the person': lambda r: number(r, 'robot_person_n') > 1,
       'stopped or not started': lambda r: bool(r['error'])}


def compare(name, by, keys, what=HAS):
    """Runs and people with each thing, old and new path; a person has it when it happens on one of the two skins (for 'good' and 'covered': on both)."""
    who = sorted({k[:2] for k in keys})
    print('\n## %s: %d people, %d runs a path' % (name, len(who), len(keys)))
    for w, f in what.items():
        a, b = ({k: bool(f(by[(*k, p)])) for k in keys} for p in ('old', 'new'))
        both = all if w.startswith(('good', 'at least')) else any
        A, B = ({q: both(x[k] for k in keys_of) for q, keys_of in ((q, [k for k in ((*q, s) for s in SKINS) if k in x]) for q in who)} for x in (a, b))
        gone, more = sum(A[q] and not B[q] for q in who), sum(B[q] and not A[q] for q in who)
        lo, hi = most(sum(b.values()), len(keys))
        print('%-40s runs %4d -> %4d (%5.2f -> %5.2f %%, new %.2f to %.2f) | people %4d -> %4d: %d no longer, %d newly, p = %.2g' % (
            w, sum(a.values()), sum(b.values()), 100 * sum(a.values()) / len(keys), 100 * sum(b.values()) / len(keys), 100 * lo, 100 * hi, sum(A.values()), sum(B.values()), gone, more, chance(gone, more)))


def loss(by, keys, f):
    """New minus old, in points, with the 95 % interval over people (bootstrap)."""
    who = sorted({k[:2] for k in keys})
    d = np.array([[sum(int(f(by[(*q, s, 'new')])) - int(f(by[(*q, s, 'old')])) for s in SKINS if (*q, s) in keys), sum((*q, s) in keys for s in SKINS)] for q in who], float)
    pick = np.random.default_rng(493).integers(len(who), size=(10000, len(who)))
    many = 100 * d[pick, 0].sum(axis=1) / d[pick, 1].sum(axis=1)
    return 100 * d[:, 0].sum() / d[:, 1].sum(), *np.percentile(many, (2.5, 97.5))


def table(path):
    with open(path) as f:
        rows = list(csv.DictReader(f))
    by = {(r['body'], int(r['person']), r['way'].split('|')[1], 'new' if r['way'].endswith('stays') else 'old'): r for r in rows}
    every = [(b, p, s) for b, p in people() for s in SKINS]
    keys = {k for k in every if (*k, 'old') in by and (*k, 'new') in by}
    print('%d of %d pairs; %d of them copies' % (len(keys), len(every), sum(by[(*k, 'old')]['copied'] == '1' for k in keys)))
    twice = [k for k in keys if by[(*k, 'old')]['copied'] == '0' and by[(*k, 'new')]['acted'] == '0' and not by[(*k, 'new')]['error']]
    print('run twice although the new path did nothing: %d, not the same: %d' % (len(twice), sum(any(by[(*k, 'old')][c] != by[(*k, 'new')][c] for c in FIELDS if c not in ('way', 'seconds')) for k in twice)))
    back = {k for k in keys if pose(k[1]) not in SIDE}
    compare('ON THE BACK, both bodies (the main question)', by, back)
    for b in GROUPS:
        for s in SKINS:
            compare('on the back, %s, %s' % (b, s), by, {k for k in back if (k[0], k[2]) == (b, s)})
    for q in POSES:
        compare(q, by, {k for k in keys if pose(k[1]) == q}, {w: HAS[w] for w in list(HAS)[:7]})
    compare('on the side, both bodies', by, keys - back)
    print('\n## Good at 10 N, new minus old, points (95 % interval over people)')
    for name, q in (('on the back', back), *(('on the back, %s, %s' % (b, s), {k for k in back if (k[0], k[2]) == (b, s)}) for b in GROUPS for s in SKINS), ('on the side', keys - back)):
        print('%-28s %+.2f (%+.2f to %+.2f) | covered %+.2f (%+.2f to %+.2f)' % (name, *loss(by, q, HAS['good at 10 N']), *loss(by, q, HAS['at least 90 % covered'])))
    print('\n## Everybody: 4 of 7 on the back, 3 of 7 on the side')
    for w, f in HAS.items():
        for b in GROUPS:
            for s in SKINS:
                v = [100 * sum(g * np.mean([bool(f(by[(*k, p)])) for k in q if (k[0], k[2]) == (b, s)] or [0]) for g, q in ((4 / 7, back), (3 / 7, keys - back))) for p in ('old', 'new')]
                print('%-40s %-6s %-6s %6.2f -> %6.2f %%' % (w, b, s, *v))
    f = {p: sorted(number(by[(*k, p)], 'peak_n') for k in keys) for p in ('old', 'new')}
    print('\ncloth on the person: middle %.1f -> %.1f N, most %.1f -> %.1f N; robot on the person: most %.2f -> %.2f N' % (*(f[p][len(f[p]) // 2] for p in f), *(f[p][-1] for p in f), *(max(number(by[(*k, p)], 'robot_person_n') for k in keys) for p in f)))
    print('\n## Every run whose face counts as a miss')
    for k in sorted(keys):
        if any(HAS['face counts as a miss'](by[(*k, p)]) for p in f):
            print(*k, pose(k[1]), by[(*k, 'new')]['gender'], 'waist', by[(*k, 'new')]['waist_cm'], *('| %s: on the way %s, after %s, covered %s, %s N' % (p, *(by[(*k, p)][c] for c in ('face', 'face_after', 'share', 'peak_n'))) for p in f))


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('--workers', type=int, default=4)
    a.add_argument('--out')
    a.add_argument('--table')
    a = a.parse_args()
    if a.table:
        return table(a.table)
    assert os.environ.get('ASSISTIVE_BODY') == 'real' and os.environ.get('ASSISTIVE_FRICTION') == 'true' and os.environ.get('ASSISTIVE_CHEST') == 'measured'
    assert all(p in NEW_493 for _, p in people())
    done, new = {}, not os.path.exists(a.out)
    if not new:
        with open(a.out) as f:
            for r in csv.DictReader(f):
                done.setdefault((r['body'], int(r['person']), r['way'].split('|')[1]), []).append(r)
    jobs = [(b, p, s) for b, p in people() for s in SKINS if len(done.get((b, p, s), ())) < 2]
    with open(a.out, 'a', newline='') as f, mp.get_context('spawn').Pool(a.workers, maxtasksperchild=8) as pool:
        w = csv.DictWriter(f, ROW, restval='')
        if new:
            w.writeheader()
        for i, rows in enumerate(pool.imap_unordered(pair, jobs)):      # a pair is written at once; nothing of the results is shown before the end
            w.writerows(rows)
            f.flush()
            if i % 50 == 49:
                print('%d of %d pairs' % (i + 1, len(jobs)), flush=True)


if __name__ == '__main__':
    main()
