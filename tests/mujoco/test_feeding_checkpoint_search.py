"""Offline checks for the tuning controller; no trained weights required."""
import gymnasium as gym
import numpy as np
import pytest

from tools.feeding_checkpoint_search import ContactReward, action_with_gains


def test_default_controller_is_identity():
    a = np.linspace(-1, 1, 7, dtype=np.float32)
    for distance, food in [(0.02, 0), (0.1, 6), (0.5, 8)]:
        np.testing.assert_array_equal(action_with_gains(a, distance, food, (1, 1), False), a)


def test_two_phase_gains_clip_and_hold_only_after_success():
    a = np.array([.9, -.9, .4])
    np.testing.assert_allclose(action_with_gains(a, .2, 5, (1.4, .5), True), [1, -1, .56])
    np.testing.assert_allclose(action_with_gains(a, .1, 5, (1.4, .5), True), [.45, -.45, .2])
    np.testing.assert_array_equal(action_with_gains(a, .1, 6, (1.4, .5), True), 0 * a)


@pytest.mark.parametrize('force,expected', [(0., 7.), (2., 7.), (5., 5.5)])
def test_contact_cost_is_only_training_reward(force, expected):
    class ToyEnv(gym.Env):
        def step(self, action):
            return action, 7., False, True, {'total_force_on_human_newtons': force, 'task_success': 1}

    obs, r, term, trunc, info = ContactReward(ToyEnv(), .5).step(np.zeros(1))
    assert r == expected
    assert not term and trunc
    assert info == {'total_force_on_human_newtons': force, 'task_success': 1, 'unshaped_reward': 7.}


def test_eval_checkpoint_ignores_training_schedule(tmp_path):
    from stable_baselines3 import PPO
    from assistive_mujoco.train_sb3 import load_policy_for_eval

    def unavailable_training_schedule(_):
        raise AssertionError('training-only schedule should never be called for inference')

    with gym.make('CartPole-v1') as env:
        obs, _ = env.reset(seed=41)
        model = PPO('MlpPolicy', env, n_steps=8, batch_size=8, device='cpu', seed=12)
        expected, _ = model.predict(obs, deterministic=True)
        model.learning_rate = unavailable_training_schedule
        model.lr_schedule = unavailable_training_schedule
        path = tmp_path / 'model.zip'
        model.save(path)
        saved = load_policy_for_eval({'algo': 'ppo', 'device': 'cpu'}, path)
        actual, _ = saved.predict(obs, deterministic=True)
        np.testing.assert_array_equal(actual, expected)
