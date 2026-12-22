"""One Baxter and both sleeves: python -m tools.one_robot_sleeves.run --people 3000-3005 --bends 0 --workers 2 --out x.csv
Rows: both sleeves on at the end (benchmark's test and whole ring), how far up, forces. ``--gif person`` also films one person."""
import argparse
import csv
import multiprocessing as mp
import os
import time

os.environ.setdefault('OMP_NUM_THREADS', '1')

import numpy as np

from tools.two_robot_sleeves.end import look

SIDES = ('left', 'right')
FIELDS = ('person', 'bend', 'best_left', 'best_right', 'end_left', 'end_right', 'ring_left', 'ring_right', 'up_left', 'up_right', 'cloth_n', 'arms_n', 'person_n', 'chair_n',
          'behind_cm', 'preview_err_cm', 'preview_near_cm', 'preview_arms_cm', 'trunk_steps', 'cloth_every_n', 'seconds', 'error')


def episode(job, watch=None):
    from tools.one_robot_sleeves.scene import OneRobot
    p, bend = job
    OneRobot.pull_to = float(os.environ['PULL_TO']) if os.environ.get('PULL_TO') else None                # card on pulling further
    OneRobot.reach = 0.9 if OneRobot.pull_to else None
    OneRobot.own_trunk = 'lower' if os.environ.get('OWN_TRUNK') else False                          # after the test, for the review: PLAN.md's runs are without
    t = time.time()
    try:
        g, lag = OneRobot(bend, p), []
        g.reset(p)
        for i in range(200):
            if watch:
                watch(g, i, look(g))
            done = g.step('adaptive')
            if i >= 30:
                lag += [float(np.linalg.norm(g.goals[s] - g.hands[s])) for s in SIDES if not done[s]]
        e = look(g)
        if watch:
            watch(g, 200, e)
        if not np.isfinite(g.env.sim.data.qpos).all():
            raise FloatingPointError('nonfinite')
        need, v = g.env.config('task_success_threshold'), g.preview
        n = lambda x: round(float(x), 3)                                                             # noqa: E731
        return [p, bend, *(int(g.best[s] >= need) for s in SIDES), *(int(e[s][0]) for s in SIDES), *(int(e[s][1]) for s in SIDES), *(n(e[s][2]) for s in SIDES),
                n(g.peak), *(n(g.touch[k]) for k in ('robots', 'person', 'chair')), n(100 * max(lag, default=0)), n(100 * max(v[s][1] for s in SIDES)),
                n(100 * min(v[s][2][:3].min() for s in SIDES)), n(100 * v['gap']), g.trunk_steps, n(g.peak_every), round(time.time() - t), '']
    except Exception as x:
        return [p, bend, *[''] * 18, round(time.time() - t), '%s: %s' % (type(x).__name__, str(x)[:120])]


def main():
    a = argparse.ArgumentParser(description=__doc__)
    a.add_argument('--people', required=True)
    a.add_argument('--bends', default='0')
    a.add_argument('--workers', type=int, default=2)
    a.add_argument('--out', required=True)
    a = a.parse_args()
    lo, hi = map(int, (a.people + '-' + a.people).split('-')[:2])
    with open(a.out, 'x', newline='') as f, mp.Pool(a.workers, maxtasksperchild=4) as pool:
        w = csv.writer(f)
        w.writerow(FIELDS)
        for r in pool.imap_unordered(episode, [(p, float(b)) for b in a.bends.split(',') for p in range(lo, hi + 1)]):
            w.writerow(r)
            f.flush()


if __name__ == '__main__':
    main()
