"""Is force missed between the control steps? The sleeve script's runs once more, force read at every physics step.

    python -m tools.tuned_script.every_step --people 403000-403059 --ways 'hand,hand|thread=0.08' --workers 8 --out rows.csv
    python -m tools.tuned_script.every_step --summarize rows.csv

Our runs read the force once per control step (0.1 s). Here, of the same run: that reading (``seen_n``), the largest force of any physics
step (``peak_n``) and the largest mean over a control step (``mean_n``).
"""
import argparse
import csv
import multiprocessing as mp
import os

os.environ.setdefault('OMP_NUM_THREADS', '1')

import numpy as np                                                                                       # noqa: E402

from tools.dressing_path.run import ROBOTS, SIX                                                          # noqa: E402
from tools.tuned_script.run import HAND, SLEEVES, env_of, episode                                                 # noqa: E402

FIELDS = ('robot', 'cond', 'way', 'person', 'up', 'seen_n', 'mean_n', 'peak_n', 'over_ms', 'error')


def measure(job):
    robot, cond, way, person = job
    u, F = env_of(robot, cond).unwrapped, []

    def read():
        F.append(sum(np.linalg.norm(f) for _, _, f, _ in u.sleeve.contacts(u.human_geoms)) + sum(f for _, _, _, f in u.sim.contacts(u.robot_geoms, u.human_geoms)))
    real = u.step

    def step(action):                                                   # only the run counts, not the reset
        u.sim.on_substep = read
        try:
            return real(action)
        finally:
            u.sim.on_substep = None
    u.step = step
    try:
        r = episode((robot, cond, way, person, tuple(HAND)))
    finally:
        del u.step
    n = len(F) // r[6] if r[6] else 1
    F = np.array(F or [99.0])
    whole = F[:len(F) // n * n].reshape(-1, n).mean(axis=1)
    return robot, cond, way, person, r[4], r[5], round(float(whole.max()), 2), round(float(F.max()), 2), round(1000 * float((F > 10).sum()) * u.sim.model.opt.timestep), r[7]


def summarize(path):
    with open(path) as f:
        R = [r for r in csv.DictReader(f) if not r['error']]
    for way in dict.fromkeys(r['way'] for r in R):
        v = [r for r in R if r['way'] == way]
        a = lambda k: np.array([float(r[k]) for r in v])                                                 # noqa: E731
        up = a('up') >= 0.6
        print('%s: %d runs' % (way, len(v)))
        for k, name in (('seen_n', 'read once per 0.1 s'), ('mean_n', 'largest mean over 0.1 s'), ('peak_n', 'largest of any physics step')):
            print('   %-30s good %3.0f %% (%d) | over 10 N: %d | median %.1f N' % (name, 100 * np.mean(up & (a(k) <= 10)), (up & (a(k) <= 10)).sum(), (a(k) > 10).sum(), np.median(a(k))))
        t = a('over_ms')[(a('seen_n') <= 10) & (a('peak_n') > 10)]
        print('   over 10 N in some physics step but not in our reading: %d runs, for %s ms in the middle one, at most %s ms' % (len(t), np.median(t) if len(t) else 0, t.max() if len(t) else 0))


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('--people')
    a.add_argument('--ways', default='hand')
    a.add_argument('--robots', help='only these, in turn')
    a.add_argument('--sleeves', action='store_true', help='eight kinds of sleeve instead of the six kinds of arm')
    a.add_argument('--workers', type=int, default=8)
    a.add_argument('--out')
    a.add_argument('--summarize')
    a = a.parse_args()
    if a.summarize:
        return summarize(a.summarize)
    lo, hi = map(int, a.people.split('-'))
    conds, only = tuple(SLEEVES) if a.sleeves else SIX, a.robots.split(',') if a.robots else None
    scene = (lambda p: (only[p % len(only)], conds[p // len(only) % len(conds)])) if only else (lambda p: (ROBOTS[p % 5], conds[p % len(conds)]))
    jobs = sorted((*scene(p), w, p) for p in range(lo, hi + 1) for w in a.ways.split(','))      # the scenes of run.py --each
    with open(a.out, 'x', newline='') as f, mp.get_context('spawn').Pool(a.workers, maxtasksperchild=20) as pool:
        w = csv.writer(f)
        w.writerow(FIELDS)
        for r in pool.imap_unordered(measure, jobs):
            w.writerow(r)
            f.flush()
    summarize(a.out)


if __name__ == '__main__':
    main()
