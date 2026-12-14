"""tools/task_pilot.py: the per-pair config, the evaluation file, and the summary's reading rule."""
import os
import sys

import numpy as np
import pytest

TOOLS = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), 'tools')
sys.path.insert(0, TOOLS)
import task_pilot  # noqa: E402


def test_pair_config_keeps_card73_settings():
    """Only the env id, the step total and the worker layout differ from card #73's config."""
    import yaml
    cfg = task_pilot.pair_config('FeedingSawyer')
    with open(os.path.join(task_pilot.ROOT, 'configs', 'card73_ppo_scratchitch_jaco_mujoco.yaml')) as f:
        card73 = yaml.safe_load(f)
    assert cfg['env_id'] == 'assistive_mujoco/FeedingSawyer-v0'
    assert cfg['total_timesteps'] % (cfg['n_envs'] * cfg['algo_kwargs']['n_steps']) == 0
    assert cfg['n_envs'] * cfg['algo_kwargs']['n_steps'] == card73['n_envs'] * card73['algo_kwargs']['n_steps']
    for key in ('algo', 'policy', 'policy_kwargs', 'lr_schedule', 'normalize', 'time_limit_is_terminal', 'torch_threads'):
        assert cfg[key] == card73[key], key
    assert cfg['reset_retries'] == task_pilot.RESET_RETRIES
    for key, value in card73['algo_kwargs'].items():
        if key != 'n_steps':
            assert cfg['algo_kwargs'][key] == value, key
    assert task_pilot.pair_config('FeedingSawyer', timesteps=7200)['total_timesteps'] == 7200


def test_pair_names_are_registered_envs():
    import gymnasium as gym
    import assistive_mujoco  # noqa: F401
    for pair in ('FeedingJaco', 'ArmManipulationJaco', 'DressingJaco', 'ScratchItchPanda'):
        assert task_pilot.env_id(pair) in gym.registry


def _evals(trained, zero, random, success=None):
    n = len(trained)
    out = {}
    for name, returns in (('trained', trained), ('zero', zero), ('random', random)):
        out[name] = {'seed': np.arange(100000, 100000 + n), 'start_sha256': ['h%d' % i for i in range(n)],
                     'return': np.asarray(returns, dtype=float), 'steps': np.full(n, 200.0),
                     'task_success': np.zeros(n), 'task_progress': np.zeros(n),
                     'mean_force': np.zeros(n), 'peak_force': np.zeros(n), 'reset_retries': np.zeros(n)}
    if success is not None:
        out['trained']['task_success'] = np.asarray(success, dtype=float)
    return out


def test_summary_compares_with_the_better_baseline():
    rng = np.random.default_rng(0)
    zero = rng.normal(-50, 5, 100)
    s = task_pilot.summarise(_evals(zero + 10, zero, zero - 40))
    assert s['better_baseline'] == 'zero'
    assert s['return_gain_over_better_baseline']['mean'] == pytest.approx(10)
    assert s['better_than_untrained'] is True
    # above random actions but not above the zero action: not "better than untrained"
    s = task_pilot.summarise(_evals(zero - 1, zero, zero - 40))
    assert s['better_baseline'] == 'zero' and s['better_than_untrained'] is False


def test_summary_needs_an_interval_above_zero():
    rng = np.random.default_rng(1)
    zero = rng.normal(-50, 5, 100)
    noise = rng.normal(0.5, 20, 100)   # a small mean gain that the episodes' spread does not support
    s = task_pilot.summarise(_evals(zero + noise, zero, zero - 40))
    gain = s['return_gain_over_better_baseline']
    assert gain['ci95_low'] < 0 < gain['ci95_high'] and s['better_than_untrained'] is False


def test_summary_counts_successes_gained_and_lost():
    zero = np.full(4, -50.0)
    ev = _evals(zero + 1, zero, zero - 1, success=[1, 1, 0, 0])
    ev['zero']['task_success'] = np.array([0.0, 1.0, 1.0, 0.0])
    s = task_pilot.summarise(ev)
    assert s['trained']['successes'] == 2 and s['successes_gained_lost_vs_better_baseline'] == [1, 1]


def test_summary_refuses_different_episodes():
    ev = _evals([1.0, 2.0], [0.0, 0.0], [0.0, 0.0])
    ev['random']['start_sha256'] = ['h0', 'other']
    with pytest.raises(ValueError):
        task_pilot.summarise(ev)


def test_rollout_file_round_trip(tmp_path):
    """Baseline rollouts on two held-out seeds: complete rows, the same start states for both policies, and the
    zero action reproduces itself."""
    seeds = [100000, 100001]
    zero = task_pilot.rollout('ScratchItchPanda', 'zero', seeds)
    random = task_pilot.rollout('ScratchItchPanda', 'random', seeds)
    path = str(tmp_path / 'zero.csv')
    task_pilot.write_eval(path, zero)
    ev = task_pilot.read_eval(path)
    assert list(ev['seed']) == seeds and list(ev['steps']) == [200.0, 200.0]
    assert ev['start_sha256'] == [r[-1] for r in random] and list(ev['reset_retries']) == [0.0, 0.0]
    assert [r[1] for r in task_pilot.rollout('ScratchItchPanda', 'zero', seeds)] == [r[1] for r in zero]
    assert [r[1] for r in random] != [r[1] for r in zero]
    with open(path, 'a') as f:
        f.write('100005,0,200,0,0,0,0,0,x\n')
    with pytest.raises(ValueError):
        task_pilot.read_eval(path)


DRESSING_SEED_WITHOUT_START_POSE = 76   # DressingJaco: reset(seed=76) raises InitialPoseError (3 of the seeds 0-399 do)


def test_retry_on_a_real_failed_reset():
    """The trainer's reset_retries on the env and seed that stopped the first DressingJaco run: the bare env raises, the
    wrapped one starts the stream's next scene, also when that reset is the env's very first, and does so repeatably."""
    import gymnasium as gym
    import assistive_mujoco  # noqa: F401
    from assistive_mujoco import train_sb3
    from assistive_mujoco.envs.agents.robot import InitialPoseError
    env = gym.make(task_pilot.env_id('DressingJaco'))
    with pytest.raises(InitialPoseError):
        env.reset(seed=DRESSING_SEED_WITHOUT_START_POSE)
    env.close()
    seen = []
    for _ in range(2):
        env = train_sb3.RetryFailedReset(gym.make(task_pilot.env_id('DressingJaco')), task_pilot.RESET_RETRIES)
        obs, info = env.reset(seed=DRESSING_SEED_WITHOUT_START_POSE)
        assert info['reset_retries'] >= 1 and env.failures == info['reset_retries']
        for _ in range(3):
            obs2, reward, terminated, truncated, _ = env.step(np.zeros(env.action_space.shape, dtype=np.float32))
        assert np.isfinite(obs2).all()
        seen.append((info['reset_retries'], obs.tobytes(), obs2.tobytes()))
        env.close()
    assert seen[0] == seen[1]


def _part(folder, returns, resumed_from=None, resume_step=None):
    """A run folder as the trainer leaves it, with one 200-step training episode per given return (4 per update)."""
    import json
    import yaml
    os.makedirs(os.path.join(folder, 'monitor'))
    os.makedirs(os.path.join(folder, 'checkpoints'))
    cfg = {'algo': 'ppo', 'n_envs': 1, 'algo_kwargs': {'n_steps': 800}}
    if resumed_from:
        cfg['resumed_from_checkpoint'] = os.path.join(resumed_from, 'checkpoints', 'ppo_%d_steps.zip' % resume_step)
        with open(os.path.join(folder, 'resume.json'), 'w') as f:
            json.dump({'steps': resume_step}, f)
    with open(os.path.join(folder, 'config.yaml'), 'w') as f:
        yaml.safe_dump(cfg, f)
    with open(os.path.join(folder, 'monitor', '0.monitor.csv'), 'w') as f:
        f.write('#{}\nr,l,t,task_success\n' + ''.join('%s,200,0.0,0\n' % r for r in returns))


def test_training_curve_follows_a_continued_run(tmp_path):
    """A run cut off after its second update's checkpoint and continued: the curve has the first part up to the step
    the second resumed at, then the second part; what the first part collected beyond that step is dropped."""
    first, second = str(tmp_path / 'cut-off'), str(tmp_path / 'run')
    _part(first, [1.0] * 4 + [2.0] * 4 + [99.0] * 4)             # three updates; the third was never continued from
    _part(second, [3.0] * 4 + [4.0] * 4, resumed_from=first, resume_step=1600)
    assert task_pilot.run_parts(second) == [first, second]
    assert task_pilot.run_parts(first) == [first]
    steps, returns, success = task_pilot.training_curve(second)
    assert steps.tolist() == [800, 1600, 2400, 3200]
    assert returns.tolist() == [1.0, 2.0, 3.0, 4.0]
    assert success.tolist() == [0.0] * 4
    steps, returns, _ = task_pilot.training_curve(first)          # a run in one part is read as before
    assert steps.tolist() == [800, 1600, 2400] and returns.tolist() == [1.0, 2.0, 99.0]
