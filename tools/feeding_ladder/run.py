"""Run the feeding ladder on paired scenes and write one CSV row per episode.

    python -m tools.feeding_ladder.run --first 161000 --count 60 --out out.csv

``free``: the spoon alone, on the Jaco's scenes. Other arms: a scripted controller on every robot.
A simulator failure is kept as a failed episode with its message.
"""
import argparse
import csv
import os
import time
from concurrent.futures import ProcessPoolExecutor

os.environ.setdefault('OMP_NUM_THREADS', '1')

import gymnasium as gym
import numpy as np

from tools.feeding_ladder.controller import BASELINE, FOOD_OFFSET, LADDER, LADDER2, Controller, outward

ROBOTS = ('Jaco', 'PR2', 'Baxter', 'Sawyer', 'Panda')
ARMS = {'baseline': BASELINE, 'ladder': LADDER, 'ladder2': LADDER2}
FREE_SPEED, SUCCESS = 0.25, 6
FIELDS = ('arm', 'robot', 'seed', 'success', 'eaten', 'on_spoon', 'peak_n', 'peak_robot_body_n',
          'peak_substep_n', 'min_gap_m', 'reset_retries', 'impairment', 'error')


def make(robot):
    from assistive_mujoco.train_sb3 import RetryFailedReset, register_envs
    register_envs('assistive_mujoco')
    return RetryFailedReset(gym.make(f'assistive_mujoco/Feeding{robot}-v0'), 10)


def robot_episode(env, seed, options):
    b = env.unwrapped
    retries = env.reset(seed=seed)[1]['reset_retries']
    c, tool, body, gap, error = Controller(b, options), [0.], [0.], [1.], ''
    try:
        for _ in range(b.EPISODE_STEPS):
            action = c.action()
            if not np.isfinite(action).all():
                raise RuntimeError('nonfinite action')
            env.step(action)
            r, t = b.get_total_force()
            tool.append(t + r)
            body.append(r)
            gap.append(np.linalg.norm(c.goal() - b.sim.data.site_xpos[b.tool_tip_site]))
    except RuntimeError as e:
        error = str(e)
    return b, retries, max(tool), max(body), float('nan'), min(gap), error


def free_episode(env, free, seed):
    b = env.unwrapped
    retries = env.reset(seed=seed)[1]['reset_retries']
    free.reset_from(b)
    _, start = free.spoon_pose()
    end, sub, gap, error = [0.], [0.], [1.], ''
    try:
        for _ in range(free.EPISODE_STEPS):
            goal = free.target_pos - FOOD_OFFSET + LADDER.standoff * outward(free.sim, free.head_id)
            e, s = free.step(goal, start, FREE_SPEED)
            end.append(e)
            sub.append(s)
            gap.append(np.linalg.norm(goal - free.spoon_pose()[0]))
    except RuntimeError as e:
        error = str(e)
    return free, retries, max(end), 0., max(sub), min(gap), error


def work(job):
    arm, robot, seeds = job
    env, rows, free = make(robot), [], None
    if arm == 'free':
        from tools.feeding_ladder.spoon_only import SpoonOnly
        free = SpoonOnly()
    for seed in seeds:
        out = free_episode(env, free, seed) if free else robot_episode(env, seed, ARMS[arm])
        s, retries, peak, body, sub, gap, error = out
        rows.append((arm, 'none' if free else robot, seed, int(s.task_success >= SUCCESS and not error), s.task_success,
                     len(s.particles_in_play), round(peak, 3), round(body, 3), round(sub, 3), round(gap, 4), retries,
                     s.impairment, error))
    env.close()
    return rows


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--first', type=int, required=True)
    p.add_argument('--count', type=int, required=True)
    p.add_argument('--arms', default='free,baseline,ladder')
    p.add_argument('--workers', type=int, default=6)
    p.add_argument('--out', required=True)
    a = p.parse_args()
    if os.path.exists(a.out):
        p.error('output exists')
    seeds, t = list(range(a.first, a.first + a.count)), time.time()
    parts = [seeds[i:i + 6] for i in range(0, len(seeds), 6)]
    jobs = [(arm, r, s) for s in parts for arm in a.arms.split(',') for r in (('Jaco',) if arm == 'free' else ROBOTS)]
    with ProcessPoolExecutor(a.workers) as ex:
        rows = sorted(r for out in ex.map(work, jobs) for r in out)
    with open(a.out, 'x', newline='') as f:
        w = csv.writer(f)
        w.writerow(FIELDS)
        w.writerows(rows)
    print(summary(rows))
    print('%.0f s' % (time.time() - t))


def summary(rows):
    lines = ['| arm | robot | success | misses by lost food | other misses | peak N median | 95th pct | max | over 10 N |',
             '|---|---|---:|---:|---:|---:|---:|---:|---:|']
    for arm, robot in sorted({(r[0], r[1]) for r in rows}):
        r = [x for x in rows if x[:2] == (arm, robot)]
        fails, peak = [x for x in r if not x[3]], np.array([x[6] for x in r])
        lost = sum(8 - x[4] - x[5] > 2 for x in fails)   # too many pieces gone (over 10 cm away) to reach 6
        lines.append('| %s | %s | %d/%d | %d | %d | %.1f | %.1f | %.1f | %d |' % (
            arm, robot, len(r) - len(fails), len(r), lost, len(fails) - lost, np.median(peak), np.quantile(peak, .95),
            peak.max(), (peak > 10).sum()))
    return '\n'.join(lines)


if __name__ == '__main__':
    main()
