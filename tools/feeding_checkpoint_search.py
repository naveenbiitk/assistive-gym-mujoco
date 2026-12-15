"""Frozen gains and PPO warm-start experiments; evaluation always uses unmodified task dynamics/rewards."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import time

import gymnasium as gym
import numpy as np
import torch
import yaml
from stable_baselines3 import PPO
from stable_baselines3.common.vec_env import DummyVecEnv, VecNormalize

from assistive_mujoco.train_sb3 import (
    RetryFailedReset, TimeLimitIsTerminal, load_config, load_policy_for_eval, obs_normalizer, register_envs,
)

FIELDS = ('seed', 'success', 'food', 'return', 'peak_newtons', 'peak_legacy',
          'mean_newtons', 'over_5n_steps', 'min_distance_m', 'reset_retries', 'start_sha256')


def create_env(pair):
    register_envs('assistive_mujoco')
    return RetryFailedReset(gym.make(f'assistive_mujoco/{pair}-v0'), 10)


class ContactReward(gym.Wrapper):
    """Train with a soft cost above 2 N, and log the unchanged reward separately."""
    def __init__(self, env, penalty):
        super().__init__(env)
        self.penalty = penalty

    def step(self, action):
        obs, r, term, trunc, info = self.env.step(action)
        f = info['total_force_on_human_newtons']
        return obs, r - self.penalty * max(0., f - 2.), term, trunc, dict(info, unshaped_reward=r)


def action_with_gains(action, distance, food, gains, mask_after_success):
    """Two bounded gains; preserve deterministic policy at gains (1,1), mask off."""
    scale = gains[0] if distance > .10 else gains[1]
    if mask_after_success and food >= 6:
        return np.zeros_like(action)
    return np.clip(action * scale, -1., 1.)


def evaluate(a):
    path = a.checkpoint / 'model.zip'
    cfg = load_config(a.checkpoint / 'config.yaml')
    model = load_policy_for_eval(cfg, path, device='cpu')
    normalize = obs_normalizer(cfg, path)
    rows = []
    env = create_env(a.pair)
    base = env.unwrapped
    try:
        for seed in range(a.first, a.first + a.count):
            obs, info = env.reset(seed=seed)
            if not np.isfinite(obs).all():
                raise FloatingPointError(f'nonfinite reset: {seed}')
            retries = info['reset_retries']
            start = hashlib.sha256(np.asarray(obs, dtype=np.float64).tobytes()).hexdigest()
            forces, legacy, distances = [], [], []
            ret = 0.
            while True:
                distance = float(np.linalg.norm(obs[7:10]))
                act, _ = model.predict(normalize(obs), deterministic=True)
                act = action_with_gains(act, distance, base.task_success, a.gains, a.stop_at_six)
                obs, reward, done, trunc, info = env.step(act)
                f = float(info['total_force_on_human_newtons'])
                if not (np.isfinite(obs).all() and np.isfinite([f, reward]).all()):
                    raise FloatingPointError(f'nonfinite transition: {seed} step {len(forces)}')
                forces.append(f)
                legacy.append(float(info['total_force_on_human']))
                distances.append(float(np.linalg.norm(obs[7:10])))
                ret += reward
                if done or trunc:
                    break
            rows.append((seed, info['task_success'], base.task_success, ret, max(forces),
                         max(legacy), np.mean(forces), int(np.count_nonzero(np.asarray(forces) > 5.)),
                         min(distances), retries, start))
    finally:
        env.close()
    with a.out.open('x', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(FIELDS)
        writer.writerows(rows)


def tune(a):
    from stable_baselines3.common.callbacks import BaseCallback

    a.out.mkdir(exist_ok=False, parents=True)
    path = a.checkpoint / 'model.zip'
    cfg = load_config(a.checkpoint / 'config.yaml')
    assert cfg['algo'] == 'ppo'
    env = DummyVecEnv([lambda: TimeLimitIsTerminal(ContactReward(create_env(a.pair), a.penalty))])
    env = VecNormalize.load(str(a.checkpoint / 'vecnormalize.pkl'), env)

    class SaveAtBoundaries(BaseCallback):
        def _on_step(self):
            return True

        def _on_rollout_start(self):
            # At rollout start, the previous update is complete.
            if self.num_timesteps and self.num_timesteps % 21600 == 0:
                save(a.out / f'at-{self.num_timesteps}')

    def save(out):
        out.mkdir(exist_ok=False)
        model.save(out / 'model.zip')
        env.save(str(out / 'vecnormalize.pkl'))
        run_cfg = dict(cfg)
        run_cfg.pop('lr_schedule', None)
        run_cfg['total_timesteps'] = model.num_timesteps
        run_cfg['algo_kwargs'] = dict(cfg['algo_kwargs'], n_steps=3600, n_epochs=5, learning_rate=a.lr)
        (out / 'config.yaml').write_text(yaml.safe_dump(run_cfg, sort_keys=False))
        (out / 'tuning.json').write_text(json.dumps({
            'extra_steps': model.num_timesteps, 'train_seed': a.seed, 'penalty': a.penalty,
            'rollout': 3600, 'learning_rate': a.lr, 'epochs': 5,
            'parent_model_sha256': hashlib.sha256(path.read_bytes()).hexdigest(),
            'sb3_updates_including_parent': model._n_updates, 'seconds': time.monotonic()-t0,
        }, indent=2)+'\n')

    try:
        # Preserve actor, critic, Adam state and normalization. Reopen the completed
        # schedule at a small constant rate, and use identical hyperparameters in both arms.
        model = PPO.load(path, env=env, device='cpu', seed=a.seed, learning_rate=a.lr,
                         custom_objects={'learning_rate': a.lr, 'lr_schedule': None},
                         n_steps=3600, n_epochs=5)
        env.seed(a.seed)
        t0 = time.monotonic()
        model.learn(total_timesteps=a.steps, reset_num_timesteps=True, callback=SaveAtBoundaries())
        save(a.out / 'final')
    finally:
        env.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=['eval', 'tune'])
    parser.add_argument('--pair', default='FeedingPR2')
    parser.add_argument('--checkpoint', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--first', type=int, default=120000)
    parser.add_argument('--count', type=int, default=100)
    parser.add_argument('--gains', type=float, nargs=2, default=(1., 1.))
    parser.add_argument('--stop-at-six', action='store_true')
    parser.add_argument('--penalty', type=float, default=0.)
    parser.add_argument('--seed', type=int, default=723)
    parser.add_argument('--steps', type=int, default=64800)
    parser.add_argument('--lr', type=float, default=5e-5)
    args = parser.parse_args()
    if args.steps <= 0 or args.steps % 3600:
        parser.error('--steps must be a positive multiple of 3600')
    if args.count <= 0 or any(not 0 < g <= 2 for g in args.gains):
        parser.error('need positive count and gains in (0, 2]')
    torch.set_num_threads(1)
    (evaluate if args.mode == 'eval' else tune)(args)


if __name__ == '__main__':
    main()
