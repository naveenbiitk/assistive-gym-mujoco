"""Train and evaluate RL improvement arms across Assistive Gym MuJoCo tasks.

Supports:
  - ppo       : Standard PPO (optional soft contact penalty)
  - sac       : Standard SAC
  - bc_ppo    : Behavioral cloning from geometric teacher -> PPO fine-tuning
  - demo_sac  : Demo-seeded SAC replay buffer + BC actor warm-start -> SAC fine-tuning

Evaluated models ALWAYS use standard environment observations only (no teacher/privileged state).
"""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import shutil
import sys
import time

import gymnasium as gym
import numpy as np
import torch
import torch.nn as nn
import yaml
from stable_baselines3 import PPO, SAC
from stable_baselines3.common.callbacks import BaseCallback
from stable_baselines3.common.monitor import Monitor
from stable_baselines3.common.vec_env import DummyVecEnv, VecNormalize

REPO = Path(__file__).resolve().parent.parent
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from assistive_mujoco.train_sb3 import (  # noqa: E402
    EVAL_SEED_OFFSET, RetryFailedReset, TimeLimitIsTerminal, load_config,
    load_policy_for_eval, obs_normalizer, register_envs,
)
from tools.rl_teachers import make_teacher  # noqa: E402
from tools.rl_wrappers import HistoryObsWrapper, TrainingProgressWrapper  # noqa: E402

EVAL_FIELDS = (
    'seed', 'task_success', 'task_progress', 'return',
    'peak_newtons', 'mean_newtons', 'reset_retries', 'start_sha256',
)


def _make_base_env(pair, history=False):
    register_envs('assistive_mujoco')
    env = RetryFailedReset(gym.make(f'assistive_mujoco/{pair}-v0'), 10)
    return HistoryObsWrapper(env) if history else env


def _make_train_vec_env(pair, seed, penalty=0.0, threshold_n=2.0, monitor_dir=None,
                        norm_reward=True, history=True, dense_shaping=True):
    def _init():
        register_envs('assistive_mujoco')
        env = RetryFailedReset(gym.make(f'assistive_mujoco/{pair}-v0'), 10)
        if penalty > 0.0 or dense_shaping:
            env = TrainingProgressWrapper(env, penalty=penalty, threshold_n=threshold_n, dense_shaping=dense_shaping)
        if history:
            env = HistoryObsWrapper(env)
        env = TimeLimitIsTerminal(env)
        if monitor_dir is not None:
            os_dir = Path(monitor_dir)
            os_dir.mkdir(parents=True, exist_ok=True)
            env = Monitor(env, str(os_dir / '0'), info_keywords=('task_success',))
        env.reset(seed=seed)
        env.action_space.seed(seed)
        return env

    venv = DummyVecEnv([_init])
    return VecNormalize(venv, norm_obs=True, norm_reward=norm_reward, clip_obs=10.0, clip_reward=10.0)


def _save_run_artifacts(out_dir, model, vec_env, cfg):
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    model.save(str(out_dir / 'model.zip'))
    if vec_env is not None:
        vec_env.save(str(out_dir / 'vecnormalize.pkl'))
    (out_dir / 'config.yaml').write_text(yaml.safe_dump(cfg, sort_keys=False))


def _bootstrap_ci(values, draws=2000, seed=20261214):
    arr = np.asarray(values, dtype=np.float64)
    if len(arr) <= 1:
        m = float(np.mean(arr)) if len(arr) else 0.0
        return m, m
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(arr), size=(draws, len(arr)))
    means = arr[idx].mean(axis=1)
    return float(np.percentile(means, 2.5)), float(np.percentile(means, 97.5))


def evaluate_model(pair, checkpoint_dir, first_seed=130000, count=50, out_csv=None, algo=None):
    """Evaluate a saved SB3 checkpoint (or 'zero'/'random' baseline) on unmodified task dynamics."""
    if first_seed < EVAL_SEED_OFFSET:
        raise ValueError(f'first_seed={first_seed} must be >= {EVAL_SEED_OFFSET}')
    use_history = False
    ckpt = None if checkpoint_dir in ('zero', 'random') else Path(checkpoint_dir)
    if ckpt is not None:
        model_path = ckpt / 'model.zip'
        cfg = load_config(ckpt / 'config.yaml') if (ckpt / 'config.yaml').exists() else {
            'algo': algo or 'ppo', 'device': 'cpu', 'normalize': {'obs': (ckpt / 'vecnormalize.pkl').exists()}
        }
        use_history = bool(cfg.get('history_wrapper', False))
        model = load_policy_for_eval(cfg, str(model_path), device='cpu')
        normalize = obs_normalizer(cfg, str(model_path))
    else:
        model = checkpoint_dir
        normalize = None

    env = _make_base_env(pair, history=use_history)
    base = env.unwrapped
    rows = []
    try:
        for idx in range(count):
            seed = first_seed + idx
            obs, info = env.reset(seed=seed)
            if model == 'random':
                env.action_space.seed(seed)
            if not np.isfinite(obs).all():
                raise FloatingPointError(f'Nonfinite reset obs for {pair} seed {seed}')
            retries = int(info.get('reset_retries', 0))
            start_sha = hashlib.sha256(np.asarray(obs, dtype=np.float64).tobytes()).hexdigest()
            forces = []
            ret = 0.0
            last_info = {'task_success': 0}
            while True:
                if model == 'zero':
                    act = np.zeros(env.action_space.shape, dtype=np.float32)
                elif model == 'random':
                    act = env.action_space.sample()
                else:
                    act, _ = model.predict(normalize(obs), deterministic=True)
                obs, reward, term, trunc, last_info = env.step(act)
                f = float(last_info.get('total_force_on_human_newtons', last_info.get('total_force_on_human', 0.0)))
                if not (np.isfinite(obs).all() and np.isfinite([f, reward]).all()):
                    raise FloatingPointError(f'Nonfinite step for {pair} seed {seed}')
                forces.append(f)
                ret += float(reward)
                if term or trunc:
                    break
            rows.append((
                seed, int(bool(last_info['task_success'])), float(base.task_success),
                ret, float(max(forces)), float(np.mean(forces)), retries, start_sha,
            ))
    finally:
        env.close()

    if out_csv is not None:
        out_csv = Path(out_csv)
        out_csv.parent.mkdir(parents=True, exist_ok=True)
        with out_csv.open('w', newline='') as f:
            w = csv.writer(f)
            w.writerow(EVAL_FIELDS)
            w.writerows(rows)

    succ = [r[1] for r in rows]
    prog = [r[2] for r in rows]
    rets = [r[3] for r in rows]
    peaks = [r[4] for r in rows]
    means = [r[5] for r in rows]
    ci_lo, ci_hi = _bootstrap_ci(succ)
    return {
        'pair': pair,
        'first_seed': first_seed,
        'count': count,
        'successes': int(sum(succ)),
        'success_rate': float(np.mean(succ)),
        'success_ci95': [ci_lo, ci_hi],
        'mean_progress': float(np.mean(prog)),
        'mean_return': float(np.mean(rets)),
        'std_return': float(np.std(rets)),
        'mean_peak_n': float(np.mean(peaks)),
        'p95_peak_n': float(np.percentile(peaks, 95)),
        'mean_force_n': float(np.mean(means)),
    }


def collect_demos(pair, n_episodes=40, max_attempts=80, seed_base=50000, penalty=0.0, threshold_n=2.0, history=True):
    """Collect geometric teacher demonstrations on training seeds (< 100000)."""
    env = _make_base_env(pair, history=history)
    base = env.unwrapped
    episodes = []
    try:
        for attempt in range(max_attempts):
            seed = seed_base + attempt
            obs, _ = env.reset(seed=seed)
            teacher = make_teacher(base)
            ep_obs, ep_next_obs, ep_act, ep_rew, ep_done = [], [], [], [], []
            raw_ret = 0.0
            last_info = {'task_success': 0}
            while True:
                act = np.clip(teacher.action(), -1.0, 1.0).astype(np.float32)
                next_obs, r, term, trunc, last_info = env.step(act)
                f = float(last_info.get('total_force_on_human_newtons', last_info.get('total_force_on_human', 0.0)))
                shaped_r = float(r) - (penalty * max(0.0, f - threshold_n) if penalty > 0.0 else 0.0)
                done = bool(term or trunc)
                ep_obs.append(obs.astype(np.float32))
                ep_next_obs.append(next_obs.astype(np.float32))
                ep_act.append(act)
                ep_rew.append(shaped_r)
                ep_done.append(done)
                raw_ret += float(r)
                obs = next_obs
                if done:
                    break
            episodes.append({
                'seed': seed,
                'success': int(bool(last_info['task_success'])),
                'progress': float(base.task_success),
                'return': raw_ret,
                'obs': np.asarray(ep_obs, dtype=np.float32),
                'next_obs': np.asarray(ep_next_obs, dtype=np.float32),
                'act': np.asarray(ep_act, dtype=np.float32),
                'rew': np.asarray(ep_rew, dtype=np.float32),
                'done': np.asarray(ep_done, dtype=bool),
            })
            if sum(e['success'] for e in episodes) >= n_episodes and len(episodes) >= n_episodes:
                break
    finally:
        env.close()

    # Keep top n_episodes sorted by (success, progress, return)
    episodes.sort(key=lambda e: (e['success'], e['progress'], e['return']), reverse=True)
    kept = episodes[:n_episodes]
    succ_count = sum(e['success'] for e in kept)
    return kept, {
        'attempts': len(episodes),
        'kept': len(kept),
        'demo_successes': succ_count,
        'demo_mean_return': float(np.mean([e['return'] for e in kept])),
        'demo_mean_progress': float(np.mean([e['progress'] for e in kept])),
    }


def _init_vec_norm_from_demos(vec_env, demos):
    all_obs = np.concatenate([e['obs'] for e in demos], axis=0).astype(np.float64)
    vec_env.obs_rms.mean = all_obs.mean(axis=0)
    vec_env.obs_rms.var = np.maximum(all_obs.var(axis=0), 1e-4)
    vec_env.obs_rms.count = float(len(all_obs))


def _fit_actor_mse(obs_arr, act_arr, predict_fn, params, epochs=70, batch_size=256, lr=2e-3):
    opt = torch.optim.Adam(params, lr=lr)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, max(epochs, 1))
    mse = nn.MSELoss()
    n = len(obs_arr)
    rng = np.random.default_rng(0)
    final_loss = 0.0
    for _ in range(epochs):
        perm = rng.permutation(n)
        losses = []
        for i in range(0, n, batch_size):
            idx = perm[i:i + batch_size]
            ob = torch.as_tensor(obs_arr[idx], dtype=torch.float32)
            ac = torch.as_tensor(act_arr[idx], dtype=torch.float32)
            loss = mse(predict_fn(ob), ac)
            opt.zero_grad()
            loss.backward()
            torch.nn.utils.clip_grad_norm_(params, 1.0)
            opt.step()
            losses.append(loss.item())
        sched.step()
        final_loss = float(np.mean(losses))
    return final_loss


def _dagger_collect(pair, vec_env, model, n_episodes, seed_base, penalty=0.0, threshold_n=2.0,
                    noise_std=0.0, history=True):
    """Roll out the current policy and query the teacher at visited states (DAgger)."""
    env = _make_base_env(pair, history=history)
    base = env.unwrapped
    rng = np.random.default_rng(seed_base)
    episodes = []
    try:
        for i in range(n_episodes):
            obs, _ = env.reset(seed=seed_base + i)
            teacher = make_teacher(base)
            ep_obs, ep_next, ep_tact, ep_eact, ep_rew, ep_done = [], [], [], [], [], []
            raw_ret = 0.0
            last_info = {'task_success': 0}
            while True:
                t_act = np.clip(teacher.action(), -1.0, 1.0).astype(np.float32)
                nobs = vec_env.normalize_obs(obs)
                p_act, _ = model.predict(nobs, deterministic=True)
                if noise_std > 0.0:
                    p_act = np.clip(p_act + rng.normal(0.0, noise_std, size=p_act.shape), -1.0, 1.0).astype(np.float32)
                next_obs, r, term, trunc, last_info = env.step(p_act)
                f = float(last_info.get('total_force_on_human_newtons', last_info.get('total_force_on_human', 0.0)))
                shaped_r = float(r) - (penalty * max(0.0, f - threshold_n) if penalty > 0.0 else 0.0)
                done = bool(term or trunc)
                ep_obs.append(obs.astype(np.float32))
                ep_next.append(next_obs.astype(np.float32))
                ep_tact.append(t_act)
                ep_eact.append(np.asarray(p_act, dtype=np.float32))
                ep_rew.append(shaped_r)
                ep_done.append(done)
                raw_ret += float(r)
                obs = next_obs
                if done:
                    break
            episodes.append({
                'obs': np.asarray(ep_obs, dtype=np.float32),
                'next_obs': np.asarray(ep_next, dtype=np.float32),
                'act': np.asarray(ep_tact, dtype=np.float32),
                'exec_act': np.asarray(ep_eact, dtype=np.float32),
                'rew': np.asarray(ep_rew, dtype=np.float32),
                'done': np.asarray(ep_done, dtype=bool),
                'success': int(bool(last_info['task_success'])),
                'return': raw_ret,
            })
    finally:
        env.close()
    return episodes


def _fit_ppo_critic(model, vec_env, episodes, gamma=0.99, epochs=25, batch_size=256):
    obs_list, ret_list = [], []
    for e in episodes:
        obs_list.append(vec_env.normalize_obs(e['obs']))
        g = 0.0
        rets = np.zeros_like(e['rew'], dtype=np.float32)
        for t in reversed(range(len(e['rew']))):
            g = float(e['rew'][t]) + gamma * g
            rets[t] = g
        ret_list.append(rets)
    obs_arr = np.concatenate(obs_list, axis=0).astype(np.float32)
    ret_arr = np.concatenate(ret_list, axis=0).astype(np.float32)
    # Seed VecNormalize ret_rms so PPO reward scaling starts calibrated
    vec_env.ret_rms.mean = float(np.mean(ret_arr))
    vec_env.ret_rms.var = max(float(np.var(ret_arr)), 1.0)
    vec_env.ret_rms.count = float(len(ret_arr))
    ret_norm = np.clip(ret_arr / np.sqrt(vec_env.ret_rms.var + 1e-8), -10.0, 10.0).astype(np.float32)

    policy = model.policy
    v_params = list(policy.mlp_extractor.value_net.parameters()) + list(policy.value_net.parameters())
    opt = torch.optim.Adam(v_params, lr=1e-3)
    mse = nn.MSELoss()
    rng = np.random.default_rng(1)
    policy.set_training_mode(True)
    for _ in range(epochs):
        perm = rng.permutation(len(obs_arr))
        for i in range(0, len(obs_arr), batch_size):
            idx = perm[i:i + batch_size]
            ob = torch.as_tensor(obs_arr[idx], dtype=torch.float32)
            rt = torch.as_tensor(ret_norm[idx], dtype=torch.float32).unsqueeze(-1)
            loss = mse(policy.predict_values(ob), rt)
            opt.zero_grad()
            loss.backward()
            torch.nn.utils.clip_grad_norm_(v_params, 1.0)
            opt.step()
    policy.set_training_mode(False)


def _bc_train_ppo(pair, model, vec_env, demos, epochs=80, dagger_rounds=3, dagger_eps=25,
                  seed_base=52000, penalty=0.0, threshold_n=2.0, history=True):
    policy = model.policy
    actor_params = list(policy.mlp_extractor.policy_net.parameters()) + list(policy.action_net.parameters())
    all_eps = list(demos)
    obs_chunks = [vec_env.normalize_obs(e['obs']) for e in demos]
    act_chunks = [e['act'] for e in demos]

    policy.set_training_mode(True)
    mse = _fit_actor_mse(
        np.concatenate(obs_chunks, axis=0).astype(np.float32),
        np.concatenate(act_chunks, axis=0).astype(np.float32),
        lambda ob: policy.get_distribution(ob).distribution.mean,
        actor_params, epochs=epochs,
    )
    policy.set_training_mode(False)

    for r in range(dagger_rounds):
        rollouts = _dagger_collect(
            pair, vec_env, model, dagger_eps, seed_base + r * 500,
            penalty=penalty, threshold_n=threshold_n, noise_std=0.04 if r == 0 else 0.0,
            history=history,
        )
        all_eps.extend(rollouts)
        obs_chunks.extend(vec_env.normalize_obs(e['obs']) for e in rollouts)
        act_chunks.extend(e['act'] for e in rollouts)
        policy.set_training_mode(True)
        mse = _fit_actor_mse(
            np.concatenate(obs_chunks, axis=0).astype(np.float32),
            np.concatenate(act_chunks, axis=0).astype(np.float32),
            lambda ob: policy.get_distribution(ob).distribution.mean,
            actor_params, epochs=epochs,
        )
        policy.set_training_mode(False)

    _fit_ppo_critic(model, vec_env, all_eps)
    with torch.no_grad():
        policy.log_std.data.fill_(-2.1)
    return mse


def _add_episodes_to_replay(model, vec_env, episodes, use_exec_act=False):
    for e in episodes:
        o = vec_env.normalize_obs(e['obs']).astype(np.float32)
        no = vec_env.normalize_obs(e['next_obs']).astype(np.float32)
        ac = e['exec_act'] if (use_exec_act and 'exec_act' in e) else e['act']
        for i in range(len(o)):
            model.replay_buffer.add(
                o[i:i + 1], no[i:i + 1], ac[i:i + 1],
                e['rew'][i:i + 1], e['done'][i:i + 1], [{'TimeLimit.truncated': False}],
            )


def _bc_train_sac(pair, model, vec_env, demos, epochs=80, dagger_rounds=3, dagger_eps=25,
                  seed_base=52000, penalty=0.0, threshold_n=2.0, critic_warmup=300, lr=1e-4, history=True):
    actor = model.policy.actor
    obs_chunks = [vec_env.normalize_obs(e['obs']) for e in demos]
    act_chunks = [e['act'] for e in demos]

    actor.set_training_mode(True)
    mse = _fit_actor_mse(
        np.concatenate(obs_chunks, axis=0).astype(np.float32),
        np.concatenate(act_chunks, axis=0).astype(np.float32),
        lambda ob: actor(ob, deterministic=True),
        list(actor.parameters()), epochs=epochs,
    )
    actor.set_training_mode(False)
    _add_episodes_to_replay(model, vec_env, demos, use_exec_act=False)

    for r in range(dagger_rounds):
        rollouts = _dagger_collect(
            pair, vec_env, model, dagger_eps, seed_base + r * 500,
            penalty=penalty, threshold_n=threshold_n, noise_std=0.04 if r == 0 else 0.0,
            history=history,
        )
        _add_episodes_to_replay(model, vec_env, rollouts, use_exec_act=True)
        obs_chunks.extend(vec_env.normalize_obs(e['obs']) for e in rollouts)
        act_chunks.extend(e['act'] for e in rollouts)
        actor.set_training_mode(True)
        mse = _fit_actor_mse(
            np.concatenate(obs_chunks, axis=0).astype(np.float32),
            np.concatenate(act_chunks, axis=0).astype(np.float32),
            lambda ob: actor(ob, deterministic=True),
            list(actor.parameters()), epochs=epochs,
        )
        actor.set_training_mode(False)

    # Warm up SAC critic while keeping actor LR=0 so random Q never wrecks BC weights
    if critic_warmup > 0:
        model._setup_learn(total_timesteps=critic_warmup, reset_num_timesteps=True)
        for pg in model.actor.optimizer.param_groups:
            pg['lr'] = 0.0
        model.train(gradient_steps=critic_warmup, batch_size=256)
        for pg in model.actor.optimizer.param_groups:
            pg['lr'] = lr
    return mse


class DevBestCallback(BaseCallback):
    """Periodically evaluate on dev (120000..), keep obs_rms frozen if requested, and warm up critic."""

    def __init__(self, pair, out_dir, cfg, vec_env, eval_every=36000, dev_start=120000, dev_count=16,
                 frozen_obs_rms=None, actor_warmup_steps=0):
        super().__init__()
        self.pair = pair
        self.out_dir = Path(out_dir)
        self.cfg = cfg
        self.vec_env = vec_env
        self.eval_every = eval_every
        self.dev_start = dev_start
        self.dev_count = dev_count
        self.next_eval = eval_every
        self.best_score = None
        self.history = []
        self.frozen_obs_rms = frozen_obs_rms
        self.actor_warmup_steps = actor_warmup_steps
        self._actor_frozen = False

    def _on_training_start(self):
        if self.actor_warmup_steps > 0 and hasattr(self.model.policy, 'action_net'):
            for p in list(self.model.policy.mlp_extractor.policy_net.parameters()) + \
                     list(self.model.policy.action_net.parameters()) + [self.model.policy.log_std]:
                p.requires_grad_(False)
            self._actor_frozen = True

    def _on_rollout_start(self):
        if self._actor_frozen and self.num_timesteps >= self.actor_warmup_steps:
            for p in list(self.model.policy.mlp_extractor.policy_net.parameters()) + \
                     list(self.model.policy.action_net.parameters()) + [self.model.policy.log_std]:
                p.requires_grad_(True)
            self._actor_frozen = False

    def _on_step(self):
        if self.frozen_obs_rms is not None:
            m, v, c = self.frozen_obs_rms
            self.vec_env.obs_rms.mean[:] = m
            self.vec_env.obs_rms.var[:] = v
            self.vec_env.obs_rms.count = c
        if self.num_timesteps >= self.next_eval:
            self._eval_and_save()
            self.next_eval += self.eval_every
        return True

    def _eval_and_save(self):
        snap = self.out_dir / '_latest_snap'
        _save_run_artifacts(snap, self.model, self.vec_env, self.cfg)
        was_training = self.vec_env.training
        self.vec_env.training = False
        try:
            res = evaluate_model(self.pair, snap, first_seed=self.dev_start, count=self.dev_count)
        finally:
            self.vec_env.training = was_training
        score = (res['successes'], res['mean_return'])
        res['timesteps'] = int(self.num_timesteps)
        self.history.append(res)
        (self.out_dir / 'dev_history.json').write_text(json.dumps(self.history, indent=2) + '\n')
        if self.best_score is None or score > self.best_score:
            self.best_score = score
            best_dir = self.out_dir / 'best'
            if best_dir.exists():
                shutil.rmtree(best_dir)
            shutil.copytree(snap, best_dir)
        print(f'  [{self.pair}] step={self.num_timesteps} dev_succ={res["successes"]}/{self.dev_count} '
              f'dev_ret={res["mean_return"]:.1f} peak={res["mean_peak_n"]:.1f}N', flush=True)


def run_experiment(args):
    torch.set_num_threads(int(args.torch_threads))
    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    t0 = time.monotonic()

    method = args.method
    use_history = not getattr(args, 'no_history', False)
    is_sac = method in ('sac', 'demo_sac')
    algo = 'sac' if is_sac else 'ppo'
    net_arch = [256, 256] if method == 'bc_ppo' else ([128, 128] if is_sac else [64, 64])
    policy_kwargs_cfg = dict(net_arch=net_arch) if is_sac else dict(net_arch=dict(pi=net_arch, vf=net_arch))
    policy_kwargs_rt = dict(net_arch=net_arch, activation_fn=nn.Tanh) if method == 'demo_sac' else policy_kwargs_cfg

    cfg = {
        'env_id': f'assistive_mujoco/{args.pair}-v0',
        'env_module': 'assistive_mujoco',
        'algo': algo,
        'method': method,
        'history_wrapper': use_history,
        'total_timesteps': args.steps,
        'n_envs': 1,
        'device': 'cpu',
        'policy': 'MlpPolicy',
        'policy_kwargs': policy_kwargs_cfg,
        'normalize': {'obs': True, 'reward': not is_sac, 'clip_obs': 10.0, 'clip_reward': 10.0},
        'contact_penalty': args.penalty,
        'contact_threshold_n': args.threshold_n,
        'seed': args.seed,
    }

    vec_env = _make_train_vec_env(
        args.pair, seed=args.seed * 1000, penalty=args.penalty, threshold_n=args.threshold_n,
        monitor_dir=out_dir / 'monitor', norm_reward=not is_sac, history=use_history,
        dense_shaping=True,
    )

    demo_stats = None
    bc_dev_eval = None
    bc_mse = None
    frozen_obs = None
    cb = DevBestCallback(
        args.pair, out_dir, cfg, vec_env,
        eval_every=max(args.eval_every, 10800), dev_start=120000, dev_count=16,
        actor_warmup_steps=args.n_steps if method == 'bc_ppo' else 0,
    )
    try:
        if method in ('bc_ppo', 'demo_sac'):
            demos, demo_stats = collect_demos(
                args.pair, n_episodes=args.n_demos, max_attempts=max(args.n_demos * 2, 45),
                seed_base=50000 + args.seed * 1000, penalty=args.penalty, threshold_n=args.threshold_n,
                history=use_history,
            )
            _init_vec_norm_from_demos(vec_env, demos)
            frozen_obs = (vec_env.obs_rms.mean.copy(), vec_env.obs_rms.var.copy(), vec_env.obs_rms.count)
            cb.frozen_obs_rms = frozen_obs
            print(f'[{args.pair} {method}] collected {demo_stats["kept"]} demos '
                  f'({demo_stats["demo_successes"]}/{demo_stats["kept"]} succ, '
                  f'mean_ret={demo_stats["demo_mean_return"]:.1f})', flush=True)

        if is_sac:
            lr = args.lr if args.lr is not None else (1e-4 if method == 'demo_sac' else 3e-4)
            model = SAC(
                'MlpPolicy', vec_env,
                learning_rate=lr,
                buffer_size=max(args.steps + 40000, 180000),
                learning_starts=0 if method == 'demo_sac' else 2000,
                batch_size=256,
                tau=0.005,
                gamma=0.99,
                train_freq=8 if method == 'demo_sac' else 4,
                gradient_steps=1,
                ent_coef='auto',
                policy_kwargs=policy_kwargs_rt,
                seed=args.seed,
                device='cpu',
                verbose=0,
            )
            if method == 'demo_sac':
                bc_mse = _bc_train_sac(
                    args.pair, model, vec_env, demos, epochs=args.bc_epochs,
                    dagger_rounds=args.dagger_rounds, dagger_eps=args.dagger_eps,
                    seed_base=52000 + args.seed * 1000, penalty=args.penalty,
                    threshold_n=args.threshold_n, critic_warmup=args.critic_warmup, lr=lr,
                    history=use_history,
                )
                _save_run_artifacts(out_dir / 'bc_only', model, vec_env, cfg)
                cb.model = model
                cb._eval_and_save()
                bc_dev_eval = cb.history[-1]
                print(f'[{args.pair} {method}] DAgger-BC mse={bc_mse:.5f} dev: '
                      f'{bc_dev_eval["successes"]}/16 ret={bc_dev_eval["mean_return"]:.1f}', flush=True)
        else:
            lr = args.lr if args.lr is not None else (1.5e-5 if method == 'bc_ppo' else 3e-4)
            n_steps = args.n_steps
            model = PPO(
                'MlpPolicy', vec_env,
                learning_rate=lr,
                n_steps=n_steps,
                batch_size=min(225, n_steps),
                n_epochs=5 if method == 'bc_ppo' else 10,
                gamma=0.99,
                gae_lambda=0.95,
                clip_range=0.08 if method == 'bc_ppo' else 0.2,
                ent_coef=0.0002 if method == 'bc_ppo' else 0.0,
                vf_coef=0.25,
                max_grad_norm=0.5,
                policy_kwargs=policy_kwargs_rt,
                seed=args.seed,
                device='cpu',
                verbose=0,
            )
            if method == 'bc_ppo':
                bc_mse = _bc_train_ppo(
                    args.pair, model, vec_env, demos, epochs=args.bc_epochs,
                    dagger_rounds=args.dagger_rounds, dagger_eps=args.dagger_eps,
                    seed_base=52000 + args.seed * 1000, penalty=args.penalty, threshold_n=args.threshold_n,
                    history=use_history,
                )
                _save_run_artifacts(out_dir / 'bc_only', model, vec_env, cfg)
                cb.model = model
                cb._eval_and_save()
                bc_dev_eval = cb.history[-1]
                print(f'[{args.pair} {method}] DAgger-BC mse={bc_mse:.5f} dev: '
                      f'{bc_dev_eval["successes"]}/16 ret={bc_dev_eval["mean_return"]:.1f}', flush=True)

        reset_ts = (method != 'demo_sac')
        model.learn(total_timesteps=args.steps, reset_num_timesteps=reset_ts, callback=cb)
        cb._eval_and_save()
        _save_run_artifacts(out_dir / 'final', model, vec_env, cfg)
    finally:
        vec_env.close()

    snap = out_dir / '_latest_snap'
    if snap.exists():
        shutil.rmtree(snap)

    # Evaluate strictly dev-selected best (fallback final) once on the held-out block
    chosen_ckpt = 'best' if (out_dir / 'best' / 'model.zip').exists() else 'final'
    chosen_eval = evaluate_model(
        args.pair, out_dir / chosen_ckpt, first_seed=args.eval_start, count=args.eval_count,
        out_csv=out_dir / f'eval_{chosen_ckpt}.csv',
    )
    summary = {
        'pair': args.pair,
        'method': method,
        'algo': algo,
        'seed': args.seed,
        'steps': args.steps,
        'penalty': args.penalty,
        'wall_seconds': time.monotonic() - t0,
        'demo_stats': demo_stats,
        'bc_final_mse': bc_mse,
        'bc_dev_eval': bc_dev_eval,
        'chosen_checkpoint': chosen_ckpt,
        'chosen_eval': chosen_eval,
    }
    (out_dir / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n')
    print(f'[{args.pair} {method}] DONE in {summary["wall_seconds"]:.1f}s -> {chosen_ckpt}: '
          f'{chosen_eval["successes"]}/{args.eval_count} ({100*chosen_eval["success_rate"]:.1f}%) '
          f'ret={chosen_eval["mean_return"]:.1f} peak={chosen_eval["mean_peak_n"]:.1f}N', flush=True)
    return summary


def main():
    p = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    p.add_argument('--pair', required=True)
    p.add_argument('--method', choices=('ppo', 'sac', 'bc_ppo', 'demo_sac'), required=True)
    p.add_argument('--steps', type=int, default=144000)
    p.add_argument('--seed', type=int, default=0)
    p.add_argument('--n-demos', type=int, default=35)
    p.add_argument('--bc-epochs', type=int, default=80)
    p.add_argument('--dagger-rounds', type=int, default=3)
    p.add_argument('--dagger-eps', type=int, default=25)
    p.add_argument('--no-history', action='store_true')
    p.add_argument('--critic-warmup', type=int, default=300)
    p.add_argument('--n-steps', type=int, default=3600)
    p.add_argument('--lr', type=float, default=None)
    p.add_argument('--penalty', type=float, default=0.0)
    p.add_argument('--threshold-n', type=float, default=2.0)
    p.add_argument('--eval-start', type=int, default=130000)
    p.add_argument('--eval-count', type=int, default=50)
    p.add_argument('--eval-every', type=int, default=36000)
    p.add_argument('--torch-threads', type=int, default=1)
    p.add_argument('--out', required=True)
    a = p.parse_args()
    run_experiment(a)


if __name__ == '__main__':
    main()
