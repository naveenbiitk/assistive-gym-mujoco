"""Run the moving-person card (MOTION_PLAN.md): existing policies with a person who moves partway through.

    python tools/generalization/run_motion.py --smoke          # seeds 174900-174902, motion check only
    python tools/generalization/run_motion.py --run            # seeds 174000-174049, every cell and schedule
    python tools/generalization/run_motion.py --summarize

One CSV row per episode in results/motion_episodes.csv. Contact limits come from results/limits.json (PR 27, the
scripted teacher's development peak force on a still person), committed before this card.
"""
import argparse
import csv
import json
import math
import os
import sys
import time
from multiprocessing import Pool

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, REPO)
RESULTS = os.path.join(HERE, 'results')

SEEDS = list(range(174000, 174050))
SMOKE_SEEDS = [174900, 174901, 174902]
SCHEDULES = ['still', 'move+', 'move-', 'fidget-']
TEACHER_PAIRS = ['DressingBaxter', 'DressingJaco', 'DressingPR2', 'DressingPanda', 'DressingSawyer',
                 'FeedingBaxter', 'FeedingJaco', 'FeedingPR2', 'FeedingSawyer',
                 'ScratchItchBaxter', 'ScratchItchPR2', 'ScratchItchPanda', 'ScratchItchSawyer']
LEARNED = {
    'ppo_pilot_s0': [('FeedingPR2', 'ppo', 'pilot/FeedingPR2-s0'), ('FeedingJaco', 'ppo', 'pilot/FeedingJaco-s0'),
                     ('DressingJaco', 'ppo', 'pilot/DressingJaco-s0'),
                     ('ScratchItchPanda', 'ppo', 'pilot/ScratchItchPanda-s0')],
    'sac_s1': [('FeedingJaco', 'sac', 'efficiency/sac/FeedingJaco-s1')],
}
FIELDS = ('schedule', 'policy', 'pair', 'seed', 'gender', 'impairment', 'task_success', 'task_progress', 'return',
          'peak_newtons', 'mean_newtons', 'moved_deg', 'steps', 'seconds', 'error')
_W = {}


def _env(pair, schedule):
    key = (pair, schedule)
    if key not in _W:
        import assistive_mujoco  # noqa: F401
        from tools.generalization import motion
        _W[key] = motion.make('assistive_mujoco/%s-v0' % pair, schedule)
    return _W[key]


def _learned(models_dir, folder, algo, env):
    key = ('model', folder)
    if key not in _W:
        import torch
        torch.set_num_threads(1)
        from stable_baselines3 import PPO, SAC
        from stable_baselines3.common.vec_env import DummyVecEnv, VecNormalize
        path = os.path.join(models_dir, folder)
        model = (PPO if algo == 'ppo' else SAC).load(os.path.join(path, 'model.zip'), device='cpu')
        vn = VecNormalize.load(os.path.join(path, 'vecnormalize.pkl'), DummyVecEnv([lambda: env]))
        vn.training = False
        _W[key] = (model, vn)
    return _W[key]


def episode(job):
    schedule, policy, pair, seed, models_dir, folder, algo = job
    out = dict(schedule=schedule, policy=policy, pair=pair, seed=seed, error='')
    t0 = time.time()
    try:
        env = _env(pair, schedule)
        base = env.unwrapped
        obs, info = env.reset(seed=seed)
        if policy == 'teacher':
            from tools.rl_teachers import make_teacher
            teacher = make_teacher(base)
            act_fn = lambda o: np.clip(teacher.action(), -1.0, 1.0)  # noqa: E731
        else:
            model, vn = _learned(models_dir, folder, algo, env)
            act_fn = lambda o: model.predict(vn.normalize_obs(np.asarray(o)[None]), deterministic=True)[0][0]  # noqa
        h = base.human
        forces, ret, steps, q59, q120 = [], 0.0, 0, None, None
        qadr = np.asarray(h.qadr, dtype=int)
        while True:
            obs, rew, term, trunc, info = env.step(act_fn(obs))
            steps += 1
            if steps == 59:
                q59 = base.sim.data.qpos[qadr].copy()
            if steps == 120:
                q120 = base.sim.data.qpos[qadr].copy()
            forces.append(float(info.get('total_force_on_human_newtons', info.get('total_force_on_human', 0.0))))
            ret += float(rew)
            if term or trunc:
                break
        moved_deg = float(np.degrees(np.abs(q120 - q59).max())) if (q59 is not None and q120 is not None
                                                                     and len(qadr)) else float('nan')
        out.update(gender=base.gender, impairment=str(base.impairment), task_success=int(bool(info['task_success'])),
                   task_progress=float(base.task_success), **{'return': ret}, peak_newtons=max(forces),
                   mean_newtons=float(np.mean(forces)), moved_deg=moved_deg, steps=steps)
    except Exception as e:  # an unstable episode counts as a failure, and is listed
        out.update(gender='', impairment='', task_success=0, task_progress=float('nan'), **{'return': float('nan')},
                   peak_newtons=float('nan'), mean_newtons=float('nan'), moved_deg=float('nan'), steps=0,
                   error='%s: %s' % (type(e).__name__, str(e)[:160]))
        _W.pop((pair, schedule), None)
    out['seconds'] = round(time.time() - t0, 2)
    return out


def jobs(seeds, models_dir, schedules=SCHEDULES, learned=True):
    out = []
    for sch in schedules:
        for pair in TEACHER_PAIRS:
            out += [(sch, 'teacher', pair, s, models_dir, None, None) for s in seeds]
        if learned:
            for policy, entries in LEARNED.items():
                for pair, algo, folder in entries:
                    out += [(sch, policy, pair, s, models_dir, folder, algo) for s in seeds]
    return sorted(out, key=lambda j: (j[2], j[0], j[1], j[3]))


def read(path):
    with open(path) as f:
        return list(csv.DictReader(f))


def run(todo, path, workers, resume=False):
    t0 = time.time()
    with open(path, 'a' if resume else 'w', newline='') as f, Pool(workers, maxtasksperchild=60) as pool:
        w = csv.DictWriter(f, FIELDS)
        if not resume:
            w.writeheader()
        for i, row in enumerate(pool.imap(episode, todo, chunksize=10)):
            w.writerow(row)
            if (i + 1) % 200 == 0:
                f.flush()
                print('%d/%d episodes, %.0f s' % (i + 1, len(todo), time.time() - t0), flush=True)
    print('wrote %s (%d episodes, %.0f s)' % (path, len(todo), time.time() - t0), flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--smoke', action='store_true')
    ap.add_argument('--run', action='store_true')
    ap.add_argument('--models', default='/mnt/project-files/assistive-rl/2026-12-13-task-pilot/models')
    ap.add_argument('--workers', type=int, default=4)
    ap.add_argument('--resume', action='store_true')
    args = ap.parse_args()
    os.makedirs(RESULTS, exist_ok=True)
    if args.smoke:
        run(jobs(SMOKE_SEEDS, args.models, learned=False), os.path.join(RESULTS, 'motion_smoke.csv'), args.workers)
    if args.run:
        assert os.path.exists(os.path.join(RESULTS, 'limits.json'))
        path = os.path.join(RESULTS, 'motion_episodes.csv')
        todo = jobs(SEEDS, args.models)
        if args.resume and os.path.exists(path):
            done = {(r['schedule'], r['policy'], r['pair'], int(r['seed'])) for r in read(path)}
            todo = [j for j in todo if (j[0], j[1], j[2], j[3]) not in done]
        run(todo, path, args.workers, args.resume and os.path.exists(path))


if __name__ == '__main__':
    main()
