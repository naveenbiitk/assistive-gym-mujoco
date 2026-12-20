"""Run the generalization study (PLAN.md): existing policies on the development or the held-out split.

    python tools/generalization/run_split.py --split dev  --models <project>/assistive-rl/2026-12-13-task-pilot/models
    python tools/generalization/run_split.py --split heldout --models ...      # needs results/limits.json
    python tools/generalization/run_split.py --summarize

One CSV row per episode in results/<split>_episodes.csv. After the dev split, results/limits.json holds each cell's
contact limit (95th percentile of the teacher's dev peak force, rounded up to a newton). The held-out split refuses
to run until that file exists.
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

DEG = math.pi / 180
POSTURE = {'j_neck': 8.6 * DEG, 'j_head_x': 10 * DEG, 'j_head_z': 10 * DEG, 'j_right_shoulder_x': 15 * DEG,
           'j_right_elbow': 15 * DEG, 'j_left_shoulder_x': -15 * DEG, 'j_left_elbow': 15 * DEG}
DEV_SEEDS = list(range(171000, 171050))
HELDOUT_SEEDS = list(range(172000, 172050))
CONDITIONS = {
    'dev': [('nominal', 1.0, 1.0, {})],
    'heldout': [('nominal', 1.0, 1.0, {}), ('small', 0.9, 0.9, {}), ('large', 1.1, 1.1, {}),
                ('posture+', 1.0, 1.0, POSTURE), ('posture-', 1.0, 1.0, {k: -v for k, v in POSTURE.items()})],
}
TEACHER_PAIRS = ['DressingBaxter', 'DressingJaco', 'DressingPR2', 'DressingPanda', 'DressingSawyer',
                 'FeedingBaxter', 'FeedingJaco', 'FeedingPR2', 'FeedingSawyer',
                 'ScratchItchBaxter', 'ScratchItchPR2', 'ScratchItchPanda', 'ScratchItchSawyer',
                 'ArmManipulationBaxter']
BLOCKED = {'ArmManipulationBaxter': 'bed task: BedSettler settles the person at the default size; not resized'}
LEARNED = {  # policy name -> (pair, algo, folder relative to the models dir)
    'ppo_pilot_s0': [('FeedingPR2', 'ppo', 'pilot/FeedingPR2-s0'), ('FeedingJaco', 'ppo', 'pilot/FeedingJaco-s0'),
                     ('DressingJaco', 'ppo', 'pilot/DressingJaco-s0'),
                     ('ScratchItchPanda', 'ppo', 'pilot/ScratchItchPanda-s0')],
    'sac_s1': [('FeedingJaco', 'sac', 'efficiency/sac/FeedingJaco-s1')],
}
FIELDS = ('split', 'condition', 'policy', 'pair', 'seed', 'gender', 'task_success', 'task_progress', 'return',
          'peak_newtons', 'mean_newtons', 'steps', 'seconds', 'error')

_W = {}


def _env(pair, cond):
    key = (pair, cond[0])
    if key not in _W:
        import assistive_mujoco  # noqa: F401
        from tools.generalization import variants
        _, h, r, delta = cond
        _W[key] = variants.make('assistive_mujoco/%s-v0' % pair, h, r, delta)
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
    split, cond, policy, pair, seed, models_dir, folder, algo = job
    out = dict(split=split, condition=cond[0], policy=policy, pair=pair, seed=seed, error='')
    t0 = time.time()
    try:
        env = _env(pair, cond)
        base = env.unwrapped
        obs, info = env.reset(seed=seed)
        if policy == 'teacher':
            from tools.rl_teachers import make_teacher
            teacher = make_teacher(base)
            act_fn = lambda o: np.clip(teacher.action(), -1.0, 1.0)  # noqa: E731
        else:
            model, vn = _learned(models_dir, folder, algo, env)
            act_fn = lambda o: model.predict(vn.normalize_obs(np.asarray(o)[None]), deterministic=True)[0][0]  # noqa
        forces, ret, steps = [], 0.0, 0
        while True:
            obs, rew, term, trunc, info = env.step(act_fn(obs))
            steps += 1
            forces.append(float(info.get('total_force_on_human_newtons', info.get('total_force_on_human', 0.0))))
            ret += float(rew)
            if term or trunc:
                break
        out.update(gender=base.gender, task_success=int(bool(info['task_success'])),
                   task_progress=float(base.task_success), **{'return': ret}, peak_newtons=max(forces),
                   mean_newtons=float(np.mean(forces)), steps=steps)
    except Exception as e:  # an unstable episode counts as a failure, and is listed
        out.update(gender='', task_success=0, task_progress=float('nan'), **{'return': float('nan')},
                   peak_newtons=float('nan'), mean_newtons=float('nan'), steps=0,
                   error='%s: %s' % (type(e).__name__, str(e)[:160]))
        _W.pop((pair, cond[0]), None)
    out['seconds'] = round(time.time() - t0, 2)
    return out


def jobs(split, models_dir):
    seeds = DEV_SEEDS if split == 'dev' else HELDOUT_SEEDS
    out = []
    for cond in CONDITIONS[split]:
        for pair in TEACHER_PAIRS:
            if pair in BLOCKED:
                continue
            out += [(split, cond, 'teacher', pair, s, models_dir, None, None) for s in seeds]
        for policy, entries in LEARNED.items():
            for pair, algo, folder in entries:
                out += [(split, cond, policy, pair, s, models_dir, folder, algo) for s in seeds]
    # group by env so each worker reuses its compiled model
    return sorted(out, key=lambda j: (j[1][0], j[3], j[2], j[4]))


def write_limits():
    rows = read(os.path.join(RESULTS, 'dev_episodes.csv'))
    limits = {}
    for pair in TEACHER_PAIRS:
        if pair in BLOCKED:
            continue
        peaks = [float(r['peak_newtons']) for r in rows if r['pair'] == pair and r['policy'] == 'teacher'
                 and r['error'] == '']
        limits[pair] = float(math.ceil(np.percentile(peaks, 95)))
    with open(os.path.join(RESULTS, 'limits.json'), 'w') as f:
        json.dump({'rule': '95th percentile of the scripted teacher peak force on the 50 development episodes, '
                           'rounded up to the next newton', 'limits_newtons': limits}, f, indent=1)
    return limits


def read(path):
    with open(path) as f:
        return list(csv.DictReader(f))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--split', choices=['dev', 'heldout'])
    ap.add_argument('--models', default='/mnt/project-files/assistive-rl/2026-12-13-task-pilot/models')
    ap.add_argument('--workers', type=int, default=4)
    ap.add_argument('--resume', action='store_true', help='append the episodes missing from the CSV')
    args = ap.parse_args()
    os.makedirs(RESULTS, exist_ok=True)
    if args.split == 'heldout' and not os.path.exists(os.path.join(RESULTS, 'limits.json')):
        sys.exit('results/limits.json is missing: run and commit the dev split first')
    todo = jobs(args.split, args.models)
    path = os.path.join(RESULTS, '%s_episodes.csv' % args.split)
    if args.resume and os.path.exists(path):
        done = {(r['condition'], r['policy'], r['pair'], int(r['seed'])) for r in read(path)}
        todo = [j for j in todo if (j[1][0], j[2], j[3], j[4]) not in done]
        print('resuming: %d episodes done, %d to run' % (len(done), len(todo)), flush=True)
    t0 = time.time()
    # a worker caches one compiled model per variant; restart workers often so memory stays bounded
    with open(path, 'a' if args.resume else 'w', newline='') as f, \
            Pool(args.workers, maxtasksperchild=60) as pool:
        w = csv.DictWriter(f, FIELDS)
        if not args.resume:
            w.writeheader()
        for i, row in enumerate(pool.imap(episode, todo, chunksize=10)):
            w.writerow(row)
            if (i + 1) % 250 == 0:
                f.flush()
                print('%d/%d episodes, %.0f s' % (i + 1, len(todo), time.time() - t0), flush=True)
    print('wrote %s (%d episodes, %.0f s)' % (path, len(todo), time.time() - t0))
    if args.split == 'dev':
        print('limits', write_limits())


if __name__ == '__main__':
    main()
