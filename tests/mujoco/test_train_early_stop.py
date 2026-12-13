"""Card #189: the trainer's EarlyStop callback stops a run that misses a gate and records the verdict."""
import json

import pytest

pytest.importorskip('stable_baselines3')


def test_early_stop_stops_a_run_below_its_gate(tmp_path):
    from stable_baselines3 import PPO
    from assistive_mujoco.train_sb3 import _callbacks
    _, _, EarlyStop = _callbacks()
    model = PPO('MlpPolicy', 'Pendulum-v1', n_steps=256, batch_size=64, n_epochs=1, seed=0, device='cpu')
    stop = EarlyStop([{'steps': 256, 'min_return': 1e9}], str(tmp_path))
    model.learn(total_timesteps=2048, callback=stop)
    assert model.num_timesteps <= 512
    log = json.loads((tmp_path / 'early_stop.json').read_text())
    assert len(log) == 1 and log[0]['passed'] is False and log[0]['at_steps'] == 256


def test_early_stop_lets_a_run_through_a_gate_it_meets(tmp_path):
    from stable_baselines3 import PPO
    from assistive_mujoco.train_sb3 import _callbacks
    _, _, EarlyStop = _callbacks()
    model = PPO('MlpPolicy', 'Pendulum-v1', n_steps=256, batch_size=64, n_epochs=1, seed=0, device='cpu')
    stop = EarlyStop([{'steps': 256, 'min_return': -1e9}], str(tmp_path))
    model.learn(total_timesteps=768, callback=stop)
    assert model.num_timesteps == 768
    assert json.loads((tmp_path / 'early_stop.json').read_text())[0]['passed'] is True
