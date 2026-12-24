"""Are both sleeves on at the same time, and at the end? run.py counts the best moment of each arm (found by Dot, review of PR 35); this runs the same people again and looks at every step.

    python -m tools.two_robot_sleeves.end --seeds 4000-4029 --who ideal,jaco+sawyer --workers 6 --out end.csv
    python -m tools.two_robot_sleeves.end --summarize end.csv
"""
import argparse
import csv
import multiprocessing as mp
import os

os.environ.setdefault('OMP_NUM_THREADS', '1')

import numpy as np

from assistive_mujoco.envs.dressing import dressing_reward
from assistive_mujoco.envs.human_params import human_params
from assistive_mujoco.envs.util import sleeve_on_arm
from tools.dressing_path.ring import through
from tools.two_robot_sleeves import run

SIDES = ('left', 'right')
FIELDS = ('who', 'bend', 'seed', 'best_left', 'best_right', 'steps_both', 'steps_both_ring', 'end_left', 'end_right', 'ring_left', 'ring_right', 'up_left', 'up_right', 'cloth_n', 'error')


def look(g):
    """Per side: over the task's threshold now by the benchmark's test, the same with the whole ring, and how far up the upper arm (0: not on it)."""
    r, need, out = human_params(g.env.gender).hand_radius, g.env.config('task_success_threshold'), {}
    for s in SIDES:
        a, v = g.arm(s), g.sleeves[s]
        state = sleeve_on_arm(*v.triangle_points(), a.shoulder, a.elbow, a.wrist, r, r, r)
        ring = v.positions().reshape(-1, 3)[v.RING * v.N_AROUND:(v.RING + 1) * v.N_AROUND]
        net, at = through(ring, np.array([a.shoulder, a.elbow, a.wrist, a.wrist + 2 * r * a.along]))
        on = bool(net) and any(k == 0 for k, _ in at)
        up = state['distance_along_upperarm'] / state['upperarm_length'] if on else 0.0
        out[s] = dressing_reward(state) >= need, dressing_reward(dict(state, upperarm_in_sleeve=True)) >= need if on else dressing_reward(state) >= need, up
    return out


def one(job):
    seen = []
    row = run.episode(job, watch=lambda g, i: seen.append(look(g)))
    r = dict(zip(run.FIELDS, row))
    if r['error'] or not seen:
        return [*job, r['left'], r['right'], *[''] * 9, r['error'] or 'nothing seen']
    e = seen[-1]
    return [*job, r['left'], r['right'], *(sum(x['left'][k] and x['right'][k] for x in seen) for k in (0, 1)), *(int(e[s][k]) for k in (0, 1) for s in SIDES), *(round(float(e[s][2]), 3) for s in SIDES), r['cloth_n'], '']


def summarize(path):
    with open(path) as f:
        rows = list(csv.DictReader(f))
    print('| Elbows | Hands | each arm at its best moment (published) | both at the same moment | both at the end | the same, whole ring | both 60 % up at the end, whole ring |\n|---|---|---:|---:|---:|---:|---:|')
    for k in sorted({(float(r['bend']), r['who']) for r in rows}):
        v = [r for r in rows if (float(r['bend']), r['who']) == k]
        ok = [r for r in v if not r['error']]
        pc = lambda f: '%.0f %% (%d)' % (100 * sum(map(f, ok)) / len(v), sum(map(f, ok)))              # noqa: E731
        two = lambda c: lambda r: r[c + '_left'] == '1' and r[c + '_right'] == '1'                    # noqa: E731
        print('| %s | %s | %s | %s | %s | %s | %s |' % ('about 90' if k[0] == 0 else 'about 105', k[1], pc(two('best')), pc(lambda r: int(r['steps_both']) > 0), pc(two('end')), pc(two('ring')), pc(lambda r: min(float(r['up_left']), float(r['up_right'])) >= 0.6)))
    print(len(rows), 'rows,', sum(bool(r['error']) for r in rows), 'errors')


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('--seeds')
    a.add_argument('--who', default='ideal,jaco+sawyer')
    a.add_argument('--workers', type=int, default=6)
    a.add_argument('--out')
    a.add_argument('--summarize')
    a = a.parse_args()
    if a.summarize:
        return summarize(a.summarize)
    lo, hi = map(int, a.seeds.split('-'))
    with open(a.out, 'x', newline='') as f, mp.Pool(a.workers, maxtasksperchild=4) as pool:
        w = csv.writer(f)
        w.writerow(FIELDS)
        for row in pool.imap_unordered(one, [(who, b, s) for b in (0.0, 1.0) for who in a.who.split(',') for s in range(lo, hi + 1)]):
            w.writerow(row)
            f.flush()
    summarize(a.out)


if __name__ == '__main__':
    main()
