"""Focused tests for the cross-task RL teachers, evaluator, GIF recorder, and planner."""
import json
from pathlib import Path

import gymnasium as gym
import numpy as np
from PIL import Image

import assistive_mujoco  # noqa: F401
from assistive_mujoco.train_sb3 import RetryFailedReset
from tools.record_rl_gif import record_gif
from tools.rl_improve import evaluate_model
from tools.rl_planner import build_initial_queue
from tools.rl_teachers import make_teacher
from tools.rl_wrappers import HistoryObsWrapper, TrainingProgressWrapper


def test_history_and_shaping_wrappers():
    env = TrainingProgressWrapper(gym.make('assistive_mujoco/ScratchItchJaco-v0'), penalty=0.2, dense_shaping=True)
    env = HistoryObsWrapper(env)
    try:
        obs, _ = env.reset(seed=150000)
        # 2 * 30 + 7 + 1 = 68
        assert obs.shape == (68,)
        act = np.zeros(7, dtype=np.float32)
        obs2, rew, _, _, _ = env.step(act)
        assert obs2.shape == (68,)
        assert np.all(np.isfinite(obs2))
        assert np.isfinite(rew)
    finally:
        env.close()


def test_teachers_all_six_families():
    pairs = [
        'FeedingPR2', 'DrinkingJaco', 'BedBathingJaco',
        'DressingJaco', 'ScratchItchPanda', 'ArmManipulationJaco',
    ]
    for pair in pairs:
        env = RetryFailedReset(gym.make(f'assistive_mujoco/{pair}-v0'), 10)
        try:
            obs, _ = env.reset(seed=150000)
            teacher = make_teacher(env.unwrapped)
            for _ in range(5):
                act = teacher.action()
                assert act.shape == env.action_space.shape
                assert np.all(np.isfinite(act))
                assert np.all(np.abs(act) <= 1.0 + 1e-6)
                obs, reward, _, _, _ = env.step(act)
                assert np.all(np.isfinite(obs))
                assert np.isfinite(reward)
        finally:
            env.close()


def test_evaluate_zero_baseline(tmp_path):
    csv_path = tmp_path / 'zero.csv'
    res = evaluate_model('FeedingPR2', 'zero', first_seed=130000, count=2, out_csv=csv_path)
    assert res['count'] == 2
    assert csv_path.exists()
    assert np.isfinite(res['mean_return'])


def test_record_gif_creates_valid_annotated_gif(tmp_path):
    gif_path = tmp_path / 'test_feeding.gif'
    meta = record_gif(
        'FeedingPR2', gif_path, model_dir=None, method_label='Teacher Test',
        success_rate_text='4/4 (100%)', seed=130002, stride=20, max_steps=40,
    )
    assert gif_path.exists()
    assert gif_path.with_suffix('.csv').exists()
    assert gif_path.with_suffix('.json').exists()
    assert meta['frames'] >= 2
    with Image.open(gif_path) as im:
        assert im.format == 'GIF'
        assert im.size[0] > 0 and im.size[1] > 0


def test_planner_covers_all_six_task_families():
    jobs = build_initial_queue()
    pairs = {j['pair'] for j in jobs}
    for prefix in ('Feeding', 'Drinking', 'BedBathing', 'Dressing', 'ScratchItch', 'ArmManipulation'):
        assert any(p.startswith(prefix) for p in pairs), f'Missing family {prefix}'
    # 35 single-agent pairs total
    assert len(pairs) == 35
    assert json.dumps(jobs)
