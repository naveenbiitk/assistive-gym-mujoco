"""    python -m tools.bib_place.run --people 0-34 --ways 'dot' --workers 6 --out rows.csv
    python -m tools.bib_place.run --summarize rows.csv
"""
import argparse
import ast
import csv
import multiprocessing as mp
import os
import time

os.environ.setdefault('OMP_NUM_THREADS', '1')

import numpy as np                                                                                       # noqa: E402

FIELDS = ('person', 'way', 'gender', 'height', 'radius', 'posture', 'cover_end', 'cover_min', 'face_max', 'cloth_n', 'cloth_rest_n', 'neck_n', 'robot_person_n', 'robot_chair_n', 'robots_n', 'grip_n', 'collar_end', 'magnet', 'magnet_n', 'seconds_task', 'lean_left', 'seconds', 'error')
WAYS = {'dot': {}, 'rod': dict(width=0.5, panel=0.45, straps=0.3, neck=0.075, mass=None, weights=0.12, inner=1, above=0.052, behind=0.399, apart=0.1, lower=-0.041, collar=0.0, speed=0.1, clear=0.03, close=0.12, rod=(0.2, 0.13))}
WAYS['low'] = dict(WAYS['rod'], panel=0.4, lower=-0.1)
WAYS['wide'] = dict(WAYS['rod'], width=0.6, inner=0, collar=-0.02, speed=0.13)
WAYS['ours'] = dict(WAYS['wide'], inner=2, chair=True, density=0.35, collar=-0.06, speed=0.1)

WAYS['shut'] = dict(WAYS['ours'], density=0.42, friction=0.45, weights=0.0, tabs=0.18)      # real cloth, and a magnet behind the neck


def way_of(name):
    """'gap' or a change of it: 'gap|taut=0|length=1.8'."""
    base, *more = name.split('|')
    return dict(WAYS[base], **{k: ast.literal_eval(v) for k, v in (m.split('=') for m in more)})


def people_of(text):
    """'0-20' or '3,4,30-34'."""
    return [p for part in text.split(',') for lo, hi in [(part.split('-') * 2)[:2]] for p in range(int(lo), int(hi) + 1)]


def episode(job, watch=None, pilot=None):
    from tools.bib_place.scene import Bib, Way, person
    seed, way = job
    t, p = time.time(), person(seed)
    bib = None
    row = dict(person=seed, way=way, gender=p.gender, height=round(p.height, 3), radius=round(p.radius, 3), posture=p.posture, error='')
    try:
        bib = Bib(seed, Way(**way_of(way)))
        row.update({k: round(float(v), 4) for k, v in bib.run(watch, pilot).items()})
    except Exception as x:                                                                               # noqa: BLE001
        row['error'] = '%s: %s' % (type(x).__name__, str(x)[:120])
        if bib is not None:                                            # the largest forces until the stop
            row.update({k + '_n': round(float(v), 4) for k, v in bib.peak.items() if k + '_n' in FIELDS})
    row['seconds'] = round(time.time() - t)
    return row


def good(r, share=0.9, force=12.0):
    """At least ``share`` of the chest covered all the time after letting go, the face free, the cloth on the neck with at most 2 N, nobody
    pressed. The limits for the cloth on the person (12 N), the robots and the chair are Dot's; Dot's limit for the neck was 0.1 N."""
    return not r['error'] and float(r['cover_min']) >= share and float(r['face_max']) <= 0.02 and float(r['neck_n']) <= 2.0 and float(r['cloth_n']) <= force and max(float(r[k]) for k in ('robot_person_n', 'robots_n')) <= 1 and float(r['robot_chair_n']) <= 5


def summarize(path):
    with open(path) as f:
        rows = list(csv.DictReader(f))
    for way in dict.fromkeys(r['way'] for r in rows):
        v = [r for r in rows if r['way'] == way]
        ok = [r for r in v if not r['error']]
        a = lambda k: np.array([float(r[k]) for r in ok] or [np.nan])                                    # noqa: E731
        print('%-60s %3d people, %d stopped | good %3.0f %% (%d) | chest covered: mean %.0f, least %.0f %%, under 90: %d | face %d | neck over 2 N %d | cloth median %.1f, most %.1f N, over 12: %d | robot on person %d, chair %d' % (
            way, len(v), len(v) - len(ok), 100 * sum(map(good, v)) / len(v), sum(map(good, v)), 100 * a('cover_min').mean(), 100 * a('cover_min').min(), (a('cover_min') < 0.9).sum(), (a('face_max') > 0.02).sum(),
            (a('neck_n') > 2.0).sum(), np.median(a('cloth_n')), a('cloth_n').max(), (a('cloth_n') > 12).sum(), (a('robot_person_n') > 1).sum(), (a('robot_chair_n') > 5).sum()))
        for k in ('posture', 'gender'):
            print('    ' + ', '.join('%s %d of %d' % (x, sum(good(r) for r in v if r[k] == x), sum(r[k] == x for r in v)) for x in dict.fromkeys(r[k] for r in v)))


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('--people')
    a.add_argument('--ways', default='dot')
    a.add_argument('--workers', type=int, default=1)
    a.add_argument('--out')
    a.add_argument('--summarize')
    a = a.parse_args()
    if a.summarize:
        return summarize(a.summarize)
    jobs = [(p, w) for p in people_of(a.people) for w in a.ways.split(';')]
    with open(a.out, 'x', newline='') as f, mp.get_context('spawn').Pool(a.workers, maxtasksperchild=8) as pool:
        w = csv.DictWriter(f, FIELDS)
        w.writeheader()
        for r in pool.imap_unordered(episode, jobs):
            w.writerow(r)
            f.flush()
    summarize(a.out)


if __name__ == '__main__':
    main()
