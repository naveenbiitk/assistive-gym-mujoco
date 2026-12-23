"""    python -m tools.towel.run --people 3000-3034 --targets 'chest;middle;lower legs' --ways 'plain' --workers 6 --out rows.csv
    python -m tools.towel.run --summarize rows.csv
"""
import argparse
import csv
import multiprocessing as mp
import os
import time

os.environ.setdefault('OMP_NUM_THREADS', '1')

import numpy as np                                                                                       # noqa: E402

from tools.blanket_cover.run import WAYS as BLANKET_WAYS                                                 # noqa: E402
from tools.blanket_cover.run import people_of                                                            # noqa: E402

FIELDS = ('person', 'target', 'way', 'gender', 'height', 'radius', 'pose', 'target_end', 'target_min', 'rest_covered', 'head_max', 'head_after', 'cloth_n', 'cloth_rest_n', 'robot_person_n', 'robot_bed_n',
          'robots_n', 'grip_n', 'seconds_task', 'seconds', 'error', 'mattress')
SAME = {k: v for k, v in BLANKET_WAYS['ours'].items() if k not in ('width', 'length', 'inset', 'edge')}      # how the hands move: the blanket's script, unchanged
WAYS = {'first': dict(SAME, chin=None), 'plain': SAME, 'even': dict(SAME, evenly=True)}
# Both free ends equally long, pulled straighter, the edge 7 cm below the chin; over a body on its side the hands let go 30 cm above the mattress instead of pressing the towel down.
WAYS['ours'] = dict(WAYS['even'], chin=0.07, taut=0.08, ridge=0.06, lay_ridge=0.3, lengths={'middle': 0.9})      # the middle is up to 0.78 m long and needs a longer towel


def way_of(name):
    """'plain' or a change of it: 'plain|edge=-0.1'."""
    import ast
    base, *more = name.split('|')
    return dict(WAYS[base], **{k: ast.literal_eval(v) for k, v in (m.split('=') for m in more)})


def episode(job, watch=None, pilot=None):
    from tools.towel.scene import Lay, Way, person
    seed, target, way = job
    t, p, lay = time.time(), person(seed), None
    row = dict(person=seed, target=target, way=way, mattress=way_of(way).get('mattress', Way.mattress) or 2.5, gender=p.gender, height=round(p.height, 3), radius=round(p.radius, 3), pose=p.pose, error='')
    try:
        w = way_of(way)
        w['length'] = w.pop('lengths', {}).get(target, w.get('length', Way.length))
        lay = Lay(seed, target, Way(**w))
        r = lay.run(watch, pilot)
        r = dict(r, target_end=r['cover_end'], target_min=r['cover_min'])
        row.update({k: round(float(v), 4) for k, v in r.items() if k in FIELDS})
    except Exception as x:                                                                               # noqa: BLE001
        row['error'] = '%s: %s' % (type(x).__name__, str(x)[:120])
        if lay is not None:
            row.update({k + '_n': round(float(v), 4) for k, v in lay.peak.items()})
    row['seconds'] = round(time.time() - t)
    return row


def good(r, share=0.9, force=10.0):
    """At least ``share`` of the target covered all the time after letting go, the head free then (at most 2 %) and at most a tenth of it covered on the way, nobody pressed."""
    return not r['error'] and float(r['target_min']) >= share and float(r['head_max']) <= 0.10 and float(r['head_after']) <= 0.02 and float(r['cloth_n']) <= force and max(float(r[k]) for k in ('robot_person_n', 'robots_n')) <= 1 and float(r['robot_bed_n']) <= 5


def summarize(path):
    with open(path) as f:
        rows = list(csv.DictReader(f))
    for way in dict.fromkeys(r['way'] for r in rows):
        v = [r for r in rows if r['way'] == way]
        print('%s: good %.0f %% (%d of %d)' % (way, 100 * np.mean([good(r) for r in v]), sum(map(good, v)), len(v)))
        for target in dict.fromkeys(r['target'] for r in v):
            q = [r for r in v if r['target'] == target]
            z = [r for r in q if not r['error']]
            a = lambda k: np.array([float(r[k]) for r in z])                                             # noqa: E731
            print('   %-10s good %3.0f %% (%d of %d), %d stopped | target covered: mean %.0f, least %.0f %%, under 90: %d | rest covered %.0f %% | head: on the way %d, after %d | towel median %.1f, most %.1f N, over 10: %d | robot on person %d, bed %d' % (
                target, 100 * np.mean([good(r) for r in q]), sum(map(good, q)), len(q), len(q) - len(z), 100 * a('target_min').mean(), 100 * a('target_min').min(), (a('target_min') < 0.9).sum(), 100 * a('rest_covered').mean(),
                (a('head_max') > 0.1).sum(), (a('head_after') > 0.02).sum(), np.median(a('cloth_n')), a('cloth_n').max(), (a('cloth_n') > 10).sum(), (a('robot_person_n') > 1).sum(), (a('robot_bed_n') > 5).sum()))
        print('   poses:', ', '.join('%s %d of %d' % (p, sum(good(r) for r in v if r['pose'] == p), sum(r['pose'] == p for r in v)) for p in dict.fromkeys(r['pose'] for r in v)))


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('--people')
    a.add_argument('--targets', default='chest;middle;lower legs')
    a.add_argument('--ways', default='plain')
    a.add_argument('--workers', type=int, default=1)
    a.add_argument('--out')
    a.add_argument('--summarize')
    a = a.parse_args()
    if a.summarize:
        return summarize(a.summarize)
    jobs = [(p, t, w) for p in people_of(a.people) for t in a.targets.split(';') for w in a.ways.split(';')]
    with open(a.out, 'x', newline='') as f, mp.get_context('spawn').Pool(a.workers, maxtasksperchild=8) as pool:
        w = csv.DictWriter(f, FIELDS)
        w.writeheader()
        for r in pool.imap_unordered(episode, jobs):
            w.writerow(r)
            f.flush()
    summarize(a.out)


if __name__ == '__main__':
    main()
