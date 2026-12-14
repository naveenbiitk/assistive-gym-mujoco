"""Card #73: the trainer's optional keys (lr_schedule, normalize, time_limit_is_terminal, log_episode_starts)."""
import glob
import os

import gymnasium as gym
import numpy as np
import pytest

import assistive_mujoco  # noqa: F401
from assistive_mujoco import train_sb3

ENV_ID = 'assistive_mujoco/ScratchItchJaco-v0'


def test_linear_schedule_matches_update_index():
    """Update j of N (0-based) uses lr * (1 - j / N); SB3 asks after rollout j, with 1 - (j + 1) / N left."""
    n, lr = 5, 3e-4
    schedule = train_sb3.linear_schedule(lr, 1.0 / n)
    got = [schedule(1.0 - (j + 1) / n) for j in range(n)]
    np.testing.assert_allclose(got, [lr * (1 - j / n) for j in range(n)])
    assert schedule(1.0) == pytest.approx(lr)  # the optimiser's start value is not above lr


class _TwoSteps(gym.Env):
    observation_space = gym.spaces.Box(-1, 1, (1,))
    action_space = gym.spaces.Box(-1, 1, (1,))

    def reset(self, *, seed=None, options=None):
        super().reset(seed=seed)
        self.t = 0
        return self.np_random.uniform(-1, 1, 1).astype(np.float32), {}

    def step(self, action):
        self.t += 1
        return np.zeros(1, np.float32), 0.0, False, self.t == 2, {}


def test_time_limit_is_terminal():
    env = train_sb3.TimeLimitIsTerminal(_TwoSteps())
    env.reset(seed=0)
    assert env.step([0])[2:4] == (False, False)
    assert env.step([0])[2:4] == (True, False)


def test_start_log_has_stepped_episodes_only(tmp_path):
    path = str(tmp_path / '0.csv')
    env = train_sb3.EpisodeStartLog(_TwoSteps(), path)
    env.reset(seed=5)  # the factory's reset: SB3 repeats it with the same seed, nothing is stepped
    env.reset(seed=5)
    env.step([0])
    env.step([0])
    env.reset()
    env.step([0])
    env.reset()  # the auto-reset after the last rollout: never stepped
    rows = [line.split(',') for line in open(path) if not line.startswith(('#', 'episode,'))]
    assert [(r[0], r[1]) for r in rows] == [('0', '5'), ('1', '')]
    assert rows[0][2] != rows[1][2]


def test_normalized_run_saves_statistics_and_evaluates(tmp_path):
    cfg = {'env_id': ENV_ID, 'env_module': 'assistive_mujoco', 'algo': 'ppo', 'total_timesteps': 64, 'n_envs': 1,
           'device': 'cpu', 'algo_kwargs': {'n_steps': 32, 'batch_size': 16, 'n_epochs': 1}, 'lr_schedule': 'linear',
           'normalize': {'obs': True, 'reward': True}, 'time_limit_is_terminal': True, 'log_episode_starts': True,
           'checkpoint_every_steps': 32}
    out = str(tmp_path / 'run')
    model = train_sb3.train(cfg, 0, out)
    assert os.path.isfile(os.path.join(out, train_sb3.VECNORMALIZE_FILE))
    assert os.path.isfile(os.path.join(out, 'starts', '0.csv'))
    obs = np.full(30, 0.5, np.float32)
    final = train_sb3.obs_normalizer(cfg, model)(obs)
    assert final.shape == (30,) and not np.allclose(final, obs)
    for checkpoint in glob.glob(os.path.join(out, 'checkpoints', 'ppo_*_steps.zip')):
        assert train_sb3.obs_normalizer(cfg, checkpoint)(obs).shape == (30,)
    os.remove(os.path.join(out, train_sb3.VECNORMALIZE_FILE))
    with pytest.raises(SystemExit):
        train_sb3.obs_normalizer(cfg, model)
    assert train_sb3.obs_normalizer({'env_id': ENV_ID}, model)(obs) is obs  # no normalize key: unchanged


class InitialPoseError(RuntimeError):
    """Stands in for the port's error of the same name: the trainer matches it by name."""


class _FailsSometimes(gym.Env):
    """reset() draws a number from the env's stream and raises when it is below `p_fail`; the observation is the draw."""
    observation_space = gym.spaces.Box(0, 1, (1,))
    action_space = gym.spaces.Box(-1, 1, (1,))

    def __init__(self, p_fail, error=InitialPoseError):
        self.p_fail, self.error = p_fail, error

    def reset(self, *, seed=None, options=None):
        super().reset(seed=seed)
        draw = self.np_random.random()
        if draw < self.p_fail:
            raise self.error('no start pose')
        return np.array([draw], dtype=np.float32), {}

    def step(self, action):
        return np.zeros(1, dtype=np.float32), 0.0, False, True, {}


def test_retry_failed_reset_draws_the_next_scene(tmp_path):
    """Card-less pilot of the other tasks: a failed reset is repeated without a seed, so the episode that starts is the
    first scene of the seeded stream that has a start pose, the same every time, and each failure is logged."""
    log = str(tmp_path / '0.csv')
    env = train_sb3.RetryFailedReset(_FailsSometimes(0.5), retries=50, log_path=log)
    seeds = range(40)
    first = [env.reset(seed=s) for s in seeds]
    retries = [info['reset_retries'] for _, info in first]
    assert 0 in retries and max(retries) > 0                      # both cases occur
    for s, (obs, info) in zip(seeds, first):
        rng = np.random.default_rng(s)                             # gymnasium's np_random for reset(seed=s)
        draws = [rng.random() for _ in range(info['reset_retries'] + 1)]
        assert all(d < 0.5 for d in draws[:-1]) and obs[0] == np.float32(draws[-1])
    with open(log) as f:
        assert len(f.readlines()) == 1 + sum(retries) == 1 + env.failures


def test_retry_failed_reset_gives_up_and_passes_other_errors():
    env = train_sb3.RetryFailedReset(_FailsSometimes(1.0), retries=3)
    with pytest.raises(InitialPoseError):
        env.reset(seed=0)
    assert env.failures == 3                                       # three repeats, then the fourth failure is raised
    env = train_sb3.RetryFailedReset(_FailsSometimes(1.0, error=RuntimeError), retries=3)
    with pytest.raises(RuntimeError):
        env.reset(seed=0)
    assert env.failures == 0                                       # another error is not a failed start-pose search
