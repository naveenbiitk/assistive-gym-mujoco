"""Shared observation-history and training-only reward-shaping wrappers."""
import gymnasium as gym
from gymnasium import spaces
import numpy as np


class HistoryObsWrapper(gym.Wrapper):
    """Augment standard observations with `[obs_t, obs_t - obs_{t-1}, prev_action, step / 200.0]`.

    Uses only the agent's own standard observation stream, previous action, and episode step
    counter (no privileged simulator state), resolving velocity/phase partial observability
    across tasks such as ScratchItch, Dressing, Feeding, and ArmManipulation.
    """

    def __init__(self, env, horizon=200.0):
        super().__init__(env)
        self.horizon = float(horizon)
        obs_dim = int(np.prod(env.observation_space.shape))
        act_dim = int(np.prod(env.action_space.shape))
        self.observation_space = spaces.Box(
            low=-1e9, high=1e9, shape=(2 * obs_dim + act_dim + 1,), dtype=np.float32,
        )
        self._prev_obs = np.zeros(obs_dim, dtype=np.float32)
        self._prev_act = np.zeros(act_dim, dtype=np.float32)
        self._step = 0

    def _augment(self, obs):
        obs = np.asarray(obs, dtype=np.float32).ravel()
        delta = obs - self._prev_obs
        t_frac = np.array([min(1.0, self._step / self.horizon)], dtype=np.float32)
        return np.concatenate([obs, delta, self._prev_act, t_frac]).astype(np.float32)

    def reset(self, *, seed=None, options=None):
        obs, info = self.env.reset(seed=seed, options=options)
        obs_f = np.asarray(obs, dtype=np.float32).ravel()
        self._prev_obs = obs_f.copy()
        self._prev_act = np.zeros(int(np.prod(self.action_space.shape)), dtype=np.float32)
        self._step = 0
        return self._augment(obs_f), info

    def step(self, action):
        obs, reward, term, trunc, info = self.env.step(action)
        obs_f = np.asarray(obs, dtype=np.float32).ravel()
        self._step += 1
        self._prev_act = np.clip(np.asarray(action, dtype=np.float32).ravel(), -1.0, 1.0)
        aug = self._augment(obs_f)
        self._prev_obs = obs_f.copy()
        return aug, reward, term, trunc, info


class TrainingProgressWrapper(gym.Wrapper):
    """Optional training-only dense progress/contact shaping + optional soft contact penalty.

    Never applied during evaluation or GIF rendering.
    """

    def __init__(self, env, penalty=0.0, threshold_n=2.0, dense_shaping=True):
        super().__init__(env)
        self.penalty = float(penalty)
        self.threshold_n = float(threshold_n)
        self.dense_shaping = bool(dense_shaping)
        self._prev_prog = None

    def reset(self, *, seed=None, options=None):
        obs, info = self.env.reset(seed=seed, options=options)
        b = self.env.unwrapped
        self._prev_prog = float(b.task_success)
        return obs, info

    def step(self, action):
        obs, reward, term, trunc, info = self.env.step(action)
        r = float(reward)
        b = self.env.unwrapped
        force_n = float(info.get('total_force_on_human_newtons', info.get('total_force_on_human', 0.0)))
        if self.penalty > 0.0:
            r -= self.penalty * max(0.0, force_n - self.threshold_n)
        if self.dense_shaping:
            t = b.task_name
            cur_prog = float(b.task_success)
            if t == 'dressing' and self._prev_prog is not None:
                r += 3.0 * max(0.0, cur_prog - self._prev_prog)
            elif t == 'arm_manipulation' and self._prev_prog is not None and self._prev_prog != 0.0:
                r += 4.0 * max(0.0, cur_prog - self._prev_prog)
            elif t == 'scratch_itch':
                dist = float(np.linalg.norm(obs[7:10]))
                if force_n < 12.0:
                    r += 0.15 * float(np.exp(-dist / 0.04))
            self._prev_prog = cur_prog
        return obs, r, term, trunc, info
