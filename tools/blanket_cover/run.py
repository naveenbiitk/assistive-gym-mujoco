"""    python -m tools.blanket_cover.run --people 0-34 --ways 'dot;ours' --workers 6 --out rows.csv
    python -m tools.blanket_cover.run --summarize rows.csv
"""
import argparse
import ast
import csv
import multiprocessing as mp
import os
import time

os.environ.setdefault('OMP_NUM_THREADS', '1')

import numpy as np                                                                                       # noqa: E402

FIELDS = ('person', 'way', 'gender', 'height', 'radius', 'pose', 'cover_end', 'cover_min', 'head_max', 'head_after', 'neck_end', 'cloth_n', 'cloth_rest_n', 'robot_person_n', 'robot_bed_n', 'robots_n', 'grip_n', 'seconds_task',
          'bare_chest', 'bare_arms', 'bare_middle', 'bare_shins', 'bare_feet', 'seconds', 'error', 'mattress')
_A = dict(width=1.1, length=1.6, inset=0.1, taut=0.08, lay=0.10, spread=0.03, leave='out', edge=0.05, back=True, smooth=True, above_body=0.15, speed=0.1)
WAYS = {'dot': {}, 'gap': _A, 'soft': dict(_A, length=1.8, ridge=0.0, lay_ridge=0.2, centre=True)}
WAYS['ours'] = dict(WAYS['soft'], smooth=False, lay=0.2, taut=0.04)
WAYS['real'] = dict(WAYS['ours'], density=0.32, friction=0.45)                                        # real cloth values (card 328)
WAYS['wide'] = dict(WAYS['real'], width=1.3, inset=0.2)                                 # both sides hang down and hold it (card 337)


def way_of(name):
    """'gap' or a change of it: 'gap|taut=0|length=1.8'."""
    base, *more = name.split('|')
    return dict(WAYS[base], **{k: ast.literal_eval(v) for k, v in (m.split('=') for m in more)})


def people_of(text):
    """'0-20' or '3,4,30-34'."""
    return [p for part in text.split(',') for lo, hi in [(part.split('-') * 2)[:2]] for p in range(int(lo), int(hi) + 1)]


def episode(job, watch=None, pilot=None):
    from tools.blanket_cover.scene import Cover, Way, person
    seed, way = job
    t, p = time.time(), person(seed)
    cover = None
    row = dict(person=seed, way=way, mattress=way_of(way).get('mattress', Way.mattress) or 2.5, gender=p.gender, height=round(p.height, 3), radius=round(p.radius, 3), pose=p.pose, error='')
    try:
        cover = Cover(seed, Way(**way_of(way)))
        row.update({k: round(float(v), 4) for k, v in cover.run(watch, pilot).items()})
    except Exception as x:                                                                               # noqa: BLE001
        row['error'] = '%s: %s' % (type(x).__name__, str(x)[:120])
        if cover is not None:                                          # the largest forces until the stop
            row.update({k + '_n': round(float(v), 4) for k, v in cover.peak.items()})
    row['seconds'] = round(time.time() - t)
    return row


def good(r, share=0.9, force=20.0):
    """At least ``share`` of the body covered all the time after letting go, the head free then (at most 2 % of it, a strip at the chin) and
    never more than a tenth of it covered on the way, nobody pressed."""
    return not r['error'] and float(r['cover_min']) >= share and float(r['head_max']) <= 0.10 and float(r['head_after']) <= 0.02 and float(r['cloth_n']) <= force and max(float(r[k]) for k in ('robot_person_n', 'robots_n')) <= 1 and float(r['robot_bed_n']) <= 5


def summarize(path):
    with open(path) as f:
        rows = list(csv.DictReader(f))
    for way in dict.fromkeys(r['way'] for r in rows):
        v = [r for r in rows if r['way'] == way]
        ok = [r for r in v if not r['error']]
        a = lambda k: np.array([float(r[k]) for r in ok])                                                # noqa: E731
        print('%-28s %3d people, %d errors | good %3.0f %% (%d) | covered: mean %.1f, least %.1f %% | head covered on the way %d, after %d | cloth median %.1f, most %.1f N, over 20: %d | touch person %d, bed %d, robots %d | bare: %s' % (
            way, len(v), len(v) - len(ok), 100 * sum(map(good, v)) / len(v), sum(map(good, v)), 100 * a('cover_min').mean(), 100 * a('cover_min').min(), (a('head_max') > 0.10).sum(), (a('head_after') > 0.02).sum(), np.median(a('cloth_n')), a('cloth_n').max(),
            (a('cloth_n') > 20).sum(), (a('robot_person_n') > 1).sum(), (a('robot_bed_n') > 5).sum(), (a('robots_n') > 1).sum(), ', '.join('%s %.1f' % (k[5:], 100 * a(k).mean()) for k in FIELDS if k.startswith('bare_'))))
        for pose in dict.fromkeys(r['pose'] for r in v):
            q = [r for r in v if r['pose'] == pose]
            z = [r for r in q if not r['error']]
            print('    %-14s good %d of %d | covered %.0f %% | cloth %.0f N' % (pose, sum(map(good, q)), len(q), 100 * np.mean([float(r['cover_min']) for r in z] or [0]), np.max([float(r['cloth_n']) for r in z] or [0])))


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
