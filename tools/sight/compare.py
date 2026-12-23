"""The ways of giving a drink on the same people (card 364, PLAN.md).

``MUJOCO_GL=egl python tools/sight/compare.py --people still --ways told,sight --first 810000 --n 300 --out <folder>``
"""
import argparse
import json
import os
import platform
import subprocess
import time

os.environ.setdefault('MUJOCO_GL', 'egl')
os.environ.setdefault('OMP_NUM_THREADS', '1')

import mujoco
import numpy as np

from tools.drinking.episode import run

# way: (which arm or hand, its settings)
WAYS = {
    'told': ('told', {}),                                                   # is told the face and the body exactly
    'sight': ('sight', {}),                                                 # the one that counts
    'once': ('sight', dict(blind_after=0.0)),                               # looks before it starts, then never again
    'uncorrected': ('sight', dict(calibrate=False, watch_cup=False)),       # believes where its camera and cup should be
    'no-cup-watch': ('sight', dict(watch_cup=False)),
    'average': ('average', {}),                                             # never looks: the mouth of the average person
    'hand-told': ('hand', {}),                                              # an ideal hand without a robot
    'hand-sight': ('hand-sight', {}),
}
STEPS = {'still': 300, 'turning': 300, 'gym-heads': 300}      # 30 s; the gym's own 20 s are reported beside it (``drank_at``)
EMPTY = dict(slip_mm='', slip_deg='', dropped='', planned_clear='', yaw='', pauses='', swings='', stage='', mouth_mm_start='', mouth_mm='',
             mouth_to_cup_mm='', mouth_to_cup_mm_90='', merit='', trust_least='', open='', blind='', waited='')


def good(r):
    """Card 360's good drink: 48 of 64 g drunk (the gym's rule), never more than 10 N, at most 6 g lost, at most 25 g in
    any 2 s."""
    return int(r['success'] and r['force_peak'] <= 10 and r['lost'] <= 6 and r['gulp'] <= 25)


def one(job):
    way, people, seed, other = job
    from tools.drinking.grip import GripEnv
    from tools.drinking.ideal import IdealHandSlantedCupEnv
    from tools.sight.person import gym_heads, turning, with_faces
    from tools.sight.robot import AverageArm, PatientArm, SeeingArm
    from tools.sight.hand import PatientHand, SeeingHand
    kind, settings = WAYS[way]
    settings = dict(settings, **{k: float(v) for k, v in (x.split('=') for x in other.split(',') if x)})
    base = IdealHandSlantedCupEnv if kind.startswith('hand') else GripEnv
    env = {'still': with_faces, 'turning': turning, 'gym-heads': gym_heads}[people](base)()
    env.EPISODE_STEPS = STEPS[people]
    controller = {'told': PatientArm, 'sight': SeeingArm, 'average': AverageArm, 'hand': PatientHand, 'hand-sight': SeeingHand}[kind]
    made, enough = [], []
    note = lambda e, k: enough.append(k) if e.task_success >= 48 and not enough else None
    row = run(env, seed, lambda e: made.append(controller(e, **settings)) or made[0], on_step=note)
    row['drank_at'] = round(0.1 * (enough[0] + 1), 1) if enough else -1.0            # s until 48 g were drunk
    getattr(made[0], 'close', lambda: None)()
    env.close()
    row = dict(way=way, people=people, good=good(row), **{k: v for k, v in EMPTY.items() if k not in row}, **row)
    return {k: v.item() if hasattr(v, 'item') else v for k, v in row.items()}


def main():
    import csv
    from concurrent.futures import ProcessPoolExecutor
    p = argparse.ArgumentParser()
    p.add_argument('--ways', required=True); p.add_argument('--people', default='still', choices=list(STEPS))
    p.add_argument('--first', type=int, required=True); p.add_argument('--n', type=int, required=True)
    p.add_argument('--out', required=True); p.add_argument('--workers', type=int, default=4)
    p.add_argument('--show', action='store_true'); p.add_argument('--set', default='', help='practice only: other settings, as first=5,press=3')
    a = p.parse_args()
    os.makedirs(a.out, exist_ok=True)
    git = lambda *x: subprocess.run(('git',) + x, capture_output=True, text=True).stdout.strip()
    with ProcessPoolExecutor(a.workers) as pool:
        for way in a.ways.split(','):
            t = time.time()
            rows = list(pool.map(one, [(way, a.people, s, a.set) for s in range(a.first, a.first + a.n)]))
            name = os.path.join(a.out, '%s-%s' % (a.people, way))
            keys = list(rows[0])
            with open(name + '.csv', 'w', newline='') as f:
                w = csv.DictWriter(f, keys, lineterminator='\n')
                w.writeheader()
                w.writerows({k: r[k] for k in keys} for r in rows)
            info = dict(way=way, settings=a.set, people=a.people, first=a.first, n=a.n, mujoco=mujoco.__version__, python=platform.python_version(),
                        commit=git('rev-parse', 'HEAD'), changed_files=git('status', '--short', '--', 'tools/sight/*.py', 'tools/drinking/*.py', 'assistive_mujoco'),
                        minutes=round((time.time() - t) / 60, 1))
            with open(name + '.json', 'w') as f:
                json.dump(info, f, indent=1)
            q = lambda k: np.array([r[k] if r[k] != '' else np.nan for r in rows], float)
            print('%-10s %-14s good %d drank %d of %d | over 10 N %d, too fast %d, spilt %d | drank within 20 s %d | %.1f min' % (
                a.people, way, q('good').sum(), q('success').sum(), a.n, (q('force_peak') > 10).sum(), (q('gulp') > 25).sum(),
                (q('lost') > 6).sum(), ((q('drank_at') > 0) & (q('drank_at') <= 20)).sum(), info['minutes']), flush=True)
            if a.show:
                for r in rows:
                    if not r['good'] or (r['mouth_to_cup_mm'] != '' and r['mouth_to_cup_mm'] > 8):
                        print('   ', {k: r[k] for k in ('seed', 'impairment', 'good', 'drunk', 'lost', 'gulp', 'cup_peak', 'robot_peak', 'first',
                                                        'planned_clear', 'pauses', 'stage', 'mouth_mm_start', 'mouth_mm', 'mouth_to_cup_mm', 'merit', 'trust_least', 'open', 'waited', 'yaw')})


if __name__ == '__main__':
    main()
