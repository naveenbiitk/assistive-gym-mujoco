"""The whole towel task of a bed bath: lay, fold back, lay again, take off (tools/towel/cycle.py).

    python -m tools.towel.cycle_run --people 5000-5034 --ways 'ours' --workers 8 --out rows.csv
    python -m tools.towel.cycle_run --summarize rows.csv
"""
import argparse
import ast
import csv
import json
import multiprocessing as mp
import os
import time

os.environ.setdefault('OMP_NUM_THREADS', '1')

import numpy as np                                                                                       # noqa: E402

from tools.towel.run import people_of                                                                    # noqa: E402
from tools.towel.run import way_of as lay_way                                                            # noqa: E402

FIELDS = ('person', 'target', 'way', 'good', 'gender', 'height', 'radius', 'pose', 'cover_min', 'lay_cloth_n', 'lay_robot_n', 'lay_good', 'bare_min', 'on_bed', 'rest_y', 'drawn', 'again_min', 'left_on', 'face_max', 'cloth_n', 'grip_n',
          'robot_person_n', 'touch_steps', 'mended', 'near_mm', 'robot_bed_n', 'inside_mm', 'robots_n', 'low_z', 'late_min', 'on_mattress', 'on_table', 'seconds_task', 'done', 'fail', 'peaks', 'grips', 'seconds', 'error', 'mattress')
LENGTH = {'middle': 0.8}                    # the towel's length, m; the rest 0.7. In card 338 the middle had 0.9: folded back, that slid off the foot end more often
WAYS = {'ours': {}, 'backwards': dict(grip='backwards'), 'ideal hands': dict(hands='ideal', grip='same', tight=1.0)}


def way_of(name):
    """'ours' or a change of it: 'ours|room=0.05|lay.length=0.9' (``lay.``: a setting of the first laying)."""
    base, *more = name.split('|')
    moves, lay = dict(WAYS[base]), {}
    for k, v in (m.split('=') for m in more):
        (lay if k.startswith('lay.') else moves)[k.split('.')[-1]] = ast.literal_eval(v)
    return moves, lay


def episode(job, watch=None):
    from tools.towel.cycle import Cycle, Moves
    from tools.towel.scene import Way, person
    seed, target, name = job
    t, p, c = time.time(), person(seed), None
    row = dict(person=seed, target=target, way=name, gender=p.gender, height=round(p.height, 3), radius=round(p.radius, 3), pose=p.pose, error='')
    try:
        moves, lay = way_of(name)
        w = lay_way('ours')
        w.pop('lengths')
        w['length'] = LENGTH.get(target, Way.length)
        row['mattress'] = lay.get('mattress', Way.mattress) or 2.5
        c = Cycle(seed, target, Way(**dict(w, **lay)), Moves(**moves))
        r = c.run(watch)
        row.update({k: round(v, 4) if isinstance(v, float) else v for k, v in r.items() if k in FIELDS})
    except Exception as x:                                                                               # noqa: BLE001
        row['error'] = '%s: %s' % (type(x).__name__, str(x)[:160])
    if c is not None:
        row.update(peaks=json.dumps({k: round(v, 1) for k, v in c.by_phase.items() if k}), grips=json.dumps(c.grips_at))
    row['seconds'], row['good'] = round(time.time() - t), int(not why_not(row))
    return row


def why_not(r):
    """What is wrong with this run, by the marks of CYCLE_PLAN.md; empty: good."""
    if r['error']:
        return ['error']
    f, bad = lambda k: float(r[k]), []
    if r['done'] != 'taken off':
        bad.append({'': 'not folded back', 'folded': 'not laid again', 'laid again': 'not taken off'}[r['done']])
    if r['done'] and (f('bare_min') < 0.9 or f('on_bed') < 0.5):
        bad.append('not bare')
    if r['done'] in ('laid again', 'taken off') and f('again_min') < 0.9:
        bad.append('not covered again')
    if r['done'] == 'taken off' and f('left_on') > 0:
        bad.append('left on')
    if f('low_z') < 0.1:
        bad.append('on the floor')
    if f('face_max') > 0.02:
        bad.append('face')
    if f('cloth_n') > 10:
        bad.append('over 10 N')
    if f('touch_steps') > 0 or f('robot_person_n') > 0:
        bad.append('robot touches')
    if f('robot_bed_n') > 5 or f('inside_mm') > 2 or f('robots_n') > 1:
        bad.append('robot on bed or robot')
    return bad


def summarize(path, detail=False):
    with open(path) as f:
        rows = list(csv.DictReader(f))
    for way in dict.fromkeys(r['way'] for r in rows):
        v = [r for r in rows if r['way'] == way]
        bad = [why_not(r) for r in v]
        print('%s: good %.0f %% (%d of %d), and also the first laying good %d' % (way, 100 * np.mean([not b for b in bad]), sum(not b for b in bad), len(v), sum(not b and r.get('lay_good', '1') == '1' and float(r['cover_min']) >= 0.9 for r, b in zip(v, bad))))
        for target in dict.fromkeys(r['target'] for r in v):
            q = [(r, b) for r, b in zip(v, bad) if r['target'] == target]
            z = [r for r, _ in q if not r['error']]
            a = lambda k: np.array([float(r[k]) for r in z if r.get(k, '') not in ('', 'nan')])          # noqa: E731
            why = {}
            for _, b in q:
                for x in b:
                    why[x] = why.get(x, 0) + 1
            print('   %-10s good %3.0f %% (%d of %d) | folded %d, laid again %d, taken off %d | towel median %.1f, most %.1f N | closest robot %.0f mm | not good: %s' % (
                target, 100 * np.mean([not b for _, b in q]), sum(not b for _, b in q), len(q), sum(r['done'] != '' for r in z), sum(r['done'] in ('laid again', 'taken off') for r in z), sum(r['done'] == 'taken off' for r in z),
                np.median(a('cloth_n')), a('cloth_n').max(), a('near_mm').min(), ', '.join('%s %d' % x for x in sorted(why.items(), key=lambda x: -x[1]))))
        print('   poses:', ', '.join('%s %d of %d' % (p, sum(not b for r, b in zip(v, bad) if r['pose'] == p), sum(r['pose'] == p for r in v)) for p in dict.fromkeys(r['pose'] for r in v)))
        if detail:
            for r, b in zip(v, bad):
                if b:
                    print('     ', r['person'], r['target'], r['pose'], '|', ', '.join(b), '|', r['fail'], '| bare %s again %s face %s towel %s N low %s' % tuple(r[k] for k in ('bare_min', 'again_min', 'face_max', 'cloth_n', 'low_z')), r['error'])


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('--people')
    a.add_argument('--targets', default='chest;middle;lower legs')
    a.add_argument('--ways', default='ours')
    a.add_argument('--workers', type=int, default=1)
    a.add_argument('--out')
    a.add_argument('--summarize')
    a.add_argument('--detail', action='store_true')
    a = a.parse_args()
    if a.summarize:
        return summarize(a.summarize, a.detail)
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
