"""Does the untouched blanket stay put, and if not, why? One row per scene.

    python tools/blanket_two_grips/scene_check.py --scenes before,long --seeds 9000-9029 --workers 4 --out look.csv

For the chest and the feet the row holds how far the blanket's edge lies beyond the outermost row of test points, after the
drape (``*_m0``) and 25 s later (``*_m1``), in cm. A small margin and little motion mean points right at the edge; a large
margin that goes away means sliding.
"""
import argparse
import csv
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

os.environ.setdefault('OMP_NUM_THREADS', '1')
ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / 'tools/blanket_benchmark'), str(ROOT)]

import numpy as np

# cloth (points, spacing) and its centre at the start; "before" is the task as it was until card 264
SCENES = {'before': (((11, 15), 0.09), (-0.15, -0.38, 1.05)),
          'up3': (((11, 15), 0.09), (-0.15, -0.35, 1.05)),
          'up6': (((11, 15), 0.09), (-0.15, -0.32, 1.05)),
          'long': (((11, 16), 0.09), (-0.15, -0.365, 1.05)),
          'longer': (((11, 17), 0.09), (-0.15, -0.41, 1.05)),
          'l18': (((11, 18), 0.09), (-0.15, -0.455, 1.05)),
          'l19': (((11, 19), 0.09), (-0.15, -0.50, 1.05))}
FIELDS = ('scene seed gender impairment rest0 rest1 rest_peak target1 head0 head1 n_rest chest0 pecs0 chest_m0 chest_m1 right_foot_m0 right_foot_m1 left_foot_m0 left_foot_m1 '
          'moved_mean moved_max elbow_x elbow_y wrist_x wrist_y lost seconds').split()
_E = {}


def env_of(scene):
    import assistive_mujoco  # noqa: F401
    from assistive_mujoco.envs.blanket_uncover_envs import BlanketUncoverJacoEnv
    if scene not in _E:
        kw = {} if scene == 'task' else dict(zip(('CLOTH', 'PLACE'), SCENES[scene]))
        _E[scene] = type('Scene_' + scene, (BlanketUncoverJacoEnv,), dict(kw, __module__=__name__))()
    return _E[scene]


def margin(env, part, upper):
    """cm from the row of the part's points to the blanket's edge at the same x; positive: the edge lies beyond them."""
    nx, ny = env.CLOTH[0]
    edge = env.vertices().reshape(nx, ny, 3)[:, -1 if upper else 0]
    p = env.body_points()[env.point_parts == part]
    y = np.interp(p[:, 0], edge[:, 0], edge[:, 1])
    return round(100 * float((y - p[:, 1]).min() if upper else (p[:, 1] - y).min()), 1)


def one(job):
    scene, seed = job
    t0 = time.time()
    env = env_of(scene)
    env.reset(seed=seed)
    look = lambda: [margin(env, k, k == 'chest') for k in ('chest', 'right_foot', 'left_foot')]      # noqa: E731
    v0, m0, e0, head0 = env.vertices().copy(), look(), env.exposure(), env.head_covered
    c0, peak = env.covered(), 0.0
    hold = np.zeros(env.action_robot_len + 1)
    hold[-1] = -1
    for _ in range(env.EPISODE_STEPS):
        info = env.step(hold)[-1]
        peak = max(peak, info['unintended_exposed'])
    m1, move = look(), np.linalg.norm(env.vertices() - v0, axis=1)
    lost = env.point_parts[env.other_initial & ~env.covered()]
    count = lambda part: int((c0 & np.isin(env.point_parts, part)).sum())                             # noqa: E731
    elbow, wrist = env.link_position('right_elbow'), env.link_position('right_wrist')
    return (scene, seed, env.gender, env.impairment, round(e0[1], 3), round(info['unintended_exposed'], 3), round(peak, 3), round(info['target_exposed'], 3), round(head0, 2),
            round(info['head_covered'], 2), int(env.other_initial.sum()), count(('chest',)), count(('left_pecs', 'right_pecs')), m0[0], m1[0], m0[1], m1[1], m0[2], m1[2],
            round(100 * float(move.mean()), 1), round(100 * float(move.max()), 1), *np.round([*elbow[:2], *wrist[:2]], 3),
            ' '.join('%s:%d' % (k, n) for k, n in zip(*np.unique(lost, return_counts=True))), round(time.time() - t0))


def seeds(s):
    """'9000-9029', or several of these joined by commas."""
    if ',' in s:
        return [k for part in s.split(',') for k in seeds(part)]
    a, _, b = s.partition('-')
    return list(range(int(a), int(b or a) + 1))


def main():
    a = argparse.ArgumentParser()
    a.add_argument('--scenes', default='task')
    a.add_argument('--seeds', required=True)
    a.add_argument('--workers', type=int, default=4)
    a.add_argument('--out', required=True)
    a = a.parse_args()
    jobs, rows = [(c, s) for c in a.scenes.split(',') for s in seeds(a.seeds)], []
    with open(a.out, 'x', newline='') as f, ProcessPoolExecutor(a.workers) as ex:
        w = csv.writer(f)
        w.writerow(FIELDS)
        for r in ex.map(one, jobs):
            rows.append(dict(zip(FIELDS, r)))
            w.writerow(r)
            f.flush()
    for c in a.scenes.split(','):
        v = [r for r in rows if r['scene'] == c]
        mean = lambda k: np.mean([r[k] for r in v])                                                      # noqa: E731
        print('%s: stays within the limit %d of %d | rest lost mean %.3f | chest margin %.1f -> %.1f cm (least %.1f) | feet %.1f/%.1f -> %.1f/%.1f cm | moved %.1f cm | head covered %d | chest covered at the start %d, pecs %d | target lost %d'
              % (c, sum(r['rest1'] <= 0.1 for r in v), len(v), mean('rest1'), mean('chest_m0'), mean('chest_m1'), min(r['chest_m1'] for r in v), mean('right_foot_m0'), mean('left_foot_m0'), mean('right_foot_m1'), mean('left_foot_m1'),
                 mean('moved_mean'), sum(max(r['head0'], r['head1']) > 0 for r in v), sum(r['chest0'] > 0 for r in v), sum(r['pecs0'] > 0 for r in v), sum(r['target1'] > 0 for r in v)), flush=True)


if __name__ == '__main__':
    main()
