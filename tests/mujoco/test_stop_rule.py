"""The trainer's stop rule (config key stop_if_not_learning): the decision function on made-up histories, the settings
check, one real short training run that the rule ends, and the replay tool reading that run back."""
import json
import os
import sys

import numpy as np
import pytest
import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, 'tools'))

from assistive_mujoco import train_sb3  # noqa: E402
from assistive_mujoco.train_sb3 import not_learning, stop_settings  # noqa: E402


def history(means, successes=None, episodes=36, spread=5.0, seed=0):
    """One update per entry: `episodes` returns around the mean, and that many successes at the given rate."""
    rng = np.random.default_rng(seed)
    successes = successes or [0.0] * len(means)
    out = []
    for m, s in zip(means, successes):
        k = np.zeros(episodes)
        k[:int(round(s * episodes))] = 1.0
        out.append((m + spread * rng.standard_normal(episodes), k))
    return out


def test_flat_run_without_success_stops_after_patience_windows():
    d = not_learning(history([-100.0] * 60), window_updates=10, patience=3, min_updates=20)
    assert d['stop'] and d['updates'] == 40 and d['reason'] == 'no task success and no further gain'
    assert [c['windows_without_gain'] for c in d['checks']] == [0, 1, 2, 3]
    assert d['checks'][0]['improved'] is None and all(c['failing'] for c in d['checks'])


def test_nothing_is_decided_before_the_windows_are_full():
    assert not not_learning(history([-100.0] * 39), window_updates=10, patience=3)['stop']
    assert not_learning(history([-100.0] * 9), window_updates=10)['checks'] == []


def test_min_updates_holds_the_stop_back():
    d = not_learning(history([-100.0] * 80), window_updates=10, patience=1, min_updates=50)
    assert d['stop'] and d['updates'] == 50


def test_climbing_return_keeps_the_run_alive_and_a_slow_climb_adds_up():
    assert not not_learning(history(list(np.linspace(-100, -20, 100))), window_updates=10, patience=3)['stop']
    # 0.3 return per window is far inside the noise of one window; against the best window it adds up
    slow = not_learning(history(list(np.linspace(-100, -97, 100)), spread=2.0), window_updates=10, patience=6)
    assert not slow['stop']


def test_run_below_the_untrained_baseline_is_named_so():
    d = not_learning(history([-200.0] * 60, successes=[0.2] * 60), window_updates=10, patience=3, reference_return=-150.0)
    assert d['stop'] and d['reason'] == 'no better than the untrained baseline'
    # the same history above its reference succeeds at 20 %: it is never ended unless a plateau patience is given
    assert not not_learning(history([-200.0] * 60, successes=[0.2] * 60), window_updates=10, patience=3,
                            reference_return=-250.0)['stop']


def test_succeeding_run_stops_only_with_its_own_patience():
    flat = history([50.0] * 100, successes=[0.5] * 100)
    assert not not_learning(flat, window_updates=10, patience=3)['stop']
    d = not_learning(flat, window_updates=10, patience=3, patience_when_succeeding=5)
    assert d['stop'] and d['reason'] == 'plateau' and d['updates'] == 60


def test_rising_success_counts_as_learning_even_with_flat_return():
    succ = list(np.repeat([0.0, 0.0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6], 10))
    d = not_learning(history([-50.0] * 80, successes=succ), window_updates=10, patience=2, min_success=0.7)
    assert not d['stop'] and d['checks'][-1]['best_success'] == pytest.approx(22 / 36)


def test_windows_without_episodes_are_skipped():
    empty = [([], [])] * 10
    d = not_learning(empty + history([-100.0] * 40), window_updates=10, patience=3)
    assert d['stop'] and d['updates'] == 50 and len(d['checks']) == 4


def test_settings():
    assert stop_settings(None) is None and stop_settings(False) is None
    assert stop_settings(True) == train_sb3.STOP_DEFAULTS
    s = stop_settings({'window_updates': '5', 'reference_return': '-12.5'})
    assert s['window_updates'] == 5 and s['reference_return'] == -12.5 and s['patience'] == 3
    with pytest.raises(ValueError, match='unknown keys'):
        stop_settings({'window': 5})
    with pytest.raises(ValueError, match='at least 1'):
        stop_settings({'patience': 0})


# Settings no run can pass, whatever its two episodes per 400-step window return on this machine: the reference return
# is out of reach (always failing) and so is the gain that would count as an improvement. The stop is at update 3.
CANNOT_PASS = {'window_updates': 1, 'patience': 2, 'min_updates': 3, 'reference_return': 1e9, 'min_gain': 1e9}


@pytest.fixture(scope='module')
def stopped_run(tmp_path_factory):
    """A real, very short PPO run on the port that the rule must end (CANNOT_PASS)."""
    pytest.importorskip('stable_baselines3')
    with open(os.path.join(ROOT, 'configs', 'pilot_ppo_other_tasks.yaml')) as f:
        cfg = yaml.safe_load(f)
    cfg.update(env_id='assistive_mujoco/ScratchItchPanda-v0', total_timesteps=8000, checkpoint_every_steps=0,
               stop_if_not_learning=dict(CANNOT_PASS))
    cfg['algo_kwargs'] = dict(cfg['algo_kwargs'], n_steps=400, batch_size=100, n_epochs=2)
    out = str(tmp_path_factory.mktemp('stop') / 'run')
    train_sb3.train(cfg, 0, out)
    return out


def test_trainer_ends_a_failing_run_and_still_saves_the_model(stopped_run):
    with open(os.path.join(stopped_run, 'stopped_early.json')) as f:
        info = json.load(f)
    assert info['reason'] == 'no better than the untrained baseline'
    assert info['planned_steps'] == 8000 and info['updates'] == 3
    assert info['steps'] == info['updates'] * 400   # decided right after that update; no further update is made
    for name in ('model.zip', 'vecnormalize.pkl', 'learning_checks.csv'):
        assert os.path.isfile(os.path.join(stopped_run, name))
    with open(os.path.join(stopped_run, 'learning_checks.csv')) as f:
        rows = f.read().splitlines()
    assert rows[0].split(',') == train_sb3.CHECK_COLUMNS and len(rows) == 1 + info['updates']
    assert rows[-1].endswith('True') and all(r.endswith('False') for r in rows[1:-1])


def test_replay_of_the_saved_run_agrees_with_the_trainer(stopped_run):
    import stop_rule_replay
    with open(os.path.join(stopped_run, 'stopped_early.json')) as f:
        info = json.load(f)
    updates, per_update = stop_rule_replay.run_updates([stopped_run])
    assert per_update == 400
    r = stop_rule_replay.replay(updates, per_update, info['settings'])
    assert r['would_stop'] and r['stop_update'] == info['updates'] and r['reason'] == info['reason']
    assert r['checks'][-1]['return_mean'] == pytest.approx(info['last_check']['return_mean'], abs=1e-4)


def test_sac_needs_and_uses_steps_per_update(tmp_path):
    """SAC collects one step at a time: the rule counts updates in steps there, and says so when it was not told."""
    pytest.importorskip('stable_baselines3')
    with open(os.path.join(ROOT, 'configs', 'efficiency_sac_feeding.yaml')) as f:
        cfg = yaml.safe_load(f)
    cfg.update(env_id='assistive_mujoco/ScratchItchPanda-v0', total_timesteps=3000)
    cfg['algo_kwargs'] = dict(cfg['algo_kwargs'], learning_starts=100, buffer_size=3000, batch_size=32)
    cfg['policy_kwargs'] = {'net_arch': [32, 32]}
    cfg['stop_if_not_learning'] = dict(CANNOT_PASS)
    with pytest.raises(SystemExit, match='steps_per_update'):
        train_sb3.train(dict(cfg), 0, str(tmp_path / 'untold'))
    cfg['stop_if_not_learning']['steps_per_update'] = 400
    out = str(tmp_path / 'run')
    train_sb3.train(cfg, 0, out)
    with open(os.path.join(out, 'stopped_early.json')) as f:
        info = json.load(f)
    assert info['updates'] == 3 and info['steps'] == 1200 and os.path.isfile(os.path.join(out, 'model.zip'))
