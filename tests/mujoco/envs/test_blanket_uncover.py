"""BlanketUncover: spaces, seeding, the grip action and the reward's parts."""
import gymnasium as gym
import numpy as np
import pytest

import assistive_mujoco  # noqa: F401


@pytest.fixture(scope='module')
def env():
    e = gym.make('assistive_mujoco/BlanketUncoverJaco-v0')
    yield e
    e.close()


def test_spaces_and_seeding(env):
    a, info = env.reset(seed=4000)
    b, _ = env.reset(seed=4000)
    assert env.observation_space.contains(a) and np.array_equal(a, b)
    assert env.action_space.shape == (env.unwrapped.action_robot_len + 1,)
    assert info['initially_covered_target'] == 6 and info['initially_covered_other'] > 20


def test_last_action_grips_and_lets_go(env):
    env.reset(seed=4000)
    act = np.zeros(env.action_space.shape, np.float32)
    act[-1] = 1
    env.step(act)
    assert env.unwrapped.grasped is not None
    act[-1] = -1
    _, reward, terminated, _, info = env.step(act)
    assert env.unwrapped.grasped is None and not terminated
    assert reward == pytest.approx(sum(info['reward_terms'].values())) and info['task_success'] == 0
