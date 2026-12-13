"""Card #189: tools/card189_diagnosis.py (per-step reward split, paired starts, first difference, cross-evaluation)."""
import csv
import json
import os
import sys

import numpy as np
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import card189_diagnosis as cd  # noqa: E402

REFERENCE = os.path.join(ROOT, 'tests', 'mujoco', 'reference', 'upstream_fb799c3')
MUJOCO_CONFIG = os.path.join(ROOT, 'configs', 'card73_ppo_scratchitch_jaco_mujoco.yaml')


def _row(step, **kw):
    r = {'stream': 's', 'seed': '0', 'step': str(step), 'scratch_event': '0', 'force_on_human': '0', 'scratches': '0',
         'reward': '-1', 'distance': '-0.3', 'preferences': '0'}
    for i in range(7):
        r['a%d' % i] = '0.1'
        r['q%d' % i] = '0'
    for c in ('tool_x', 'tool_y', 'tool_z', 'target_x', 'target_y', 'target_z'):
        r[c] = '0'
    r.update({k: str(v) for k, v in kw.items()})
    return r


def test_parse_seeds():
    assert cd.parse_seeds('0-3,7,10-11') == [0, 1, 2, 3, 7, 10, 11]


def test_first_difference_none_when_equal():
    rows = [_row(k) for k in range(4)]
    assert cd.first_difference(rows, [dict(r) for r in rows]) is None


@pytest.mark.parametrize('change, what', [
    ({'tool_x': 0.006}, 'tool tip'),
    ({'target_z': -0.006}, 'target'),
    ({'q3': 0.011}, 'joint 3'),
    ({'distance': -0.31}, 'distance'),
    ({'preferences': -0.06}, 'preferences'),
    ({'scratch_event': 1}, 'scratch event'),
])
def test_first_difference_thresholds(change, what):
    a = [_row(k) for k in range(5)]
    b = [_row(k) for k in range(3)] + [_row(3, **change), _row(4, **change)]
    step, got, _, _ = cd.first_difference(a, b)
    assert (step, got) == (3, what)


@pytest.mark.parametrize('change', [{'tool_x': 0.004}, {'q0': 0.009}, {'distance': -0.304}, {'preferences': 0.04}])
def test_first_difference_below_thresholds(change):
    a = [_row(k) for k in range(3)]
    b = [_row(0), _row(1, **change), _row(2, **change)]
    assert cd.first_difference(a, b) is None


def test_joint_difference_is_read_on_the_circle():
    a = [_row(0, q2=np.pi - 0.001)]
    b = [_row(0, q2=-np.pi + 0.001)]
    assert cd.first_difference(a, b) is None


def test_first_difference_refuses_different_actions():
    a = [_row(0), _row(1)]
    b = [_row(0), _row(1, a2=0.5)]
    with pytest.raises(ValueError, match='different actions'):
        cd.first_difference(a, b)


class _FakeU:
    """Enough of an env for StepReader: weights from a config, a scratch counter, a state."""
    def __init__(self):
        self.task_success = 0
        self.target_pos = np.array([0.0, 0.0, 1.0])
        self.total_force_on_human, self.tool_force, self.tool_force_at_target = 2.0, 1.0, 0.5

    def config(self, k):
        return {'distance_weight': 1.0, 'action_weight': 0.01, 'scratch_reward_weight': 1.0}[k]


def test_step_reader_splits_the_reward(monkeypatch):
    u = _FakeU()

    class Env:
        unwrapped = u
    reader = cd.StepReader(Env(), 'mujoco')
    monkeypatch.setattr(reader, 'tool_tip', lambda: np.array([0.0, 0.3, 1.0]))
    monkeypatch.setattr(reader, 'joints', lambda: np.zeros(7))
    reader.after_reset()
    u.task_success = 1
    action = np.array([0.3, 0.4, 0, 0, 0, 0, 0])
    terms = {'distance': -0.3, 'action': -0.005, 'scratch': 5.0, 'preferences': -0.2}
    s = reader.after_step(action, sum(terms.values()), {'reward_terms': terms})
    for k, v in terms.items():
        assert s[k] == pytest.approx(v)
        assert s['port_' + k] == pytest.approx(v)
    assert s['scratch_event'] == 1 and s['scratches'] == 1


def test_port_paired_starts_match_card84(tmp_path):
    """M0 on the bundled reference: every paired start's observation equals card #84's (resets_obs.csv is not
    bundled in the fork, so this checks the recorded joint angles and target instead)."""
    import gymnasium as gym
    import assistive_mujoco  # noqa: F401
    refs = cd.reference_resets(REFERENCE)
    env = gym.make('assistive_mujoco/ScratchItchJaco-v0')
    try:
        for seed in (0, 1, 7):
            obs, rec = cd.paired_reset(env, 'mujoco', seed, refs)
            u = env.unwrapped
            np.testing.assert_allclose(u.sim.data.qpos[u.robot_qadr], refs[seed]['robot_joint_angles_raw'], atol=1e-9)
            np.testing.assert_allclose(u.target_pos, refs[seed]['target_pos'], atol=1e-6)
            assert obs.shape == (30,)
    finally:
        env.close()


def test_rollout_and_replay_on_the_port(tmp_path):
    """A port rollout of card #84's arm-response sequences, replayed open loop in the port from the same starts, has no
    first difference, and the env's own reward_terms equal the split from the state."""
    out = str(tmp_path / 'a.csv')
    cd.main(['rollout', '--config', MUJOCO_CONFIG, '--reference', REFERENCE, '--source', 'arm-response', '--out', out])
    out_b = str(tmp_path / 'b.csv')
    cd.main(['rollout', '--config', MUJOCO_CONFIG, '--reference', REFERENCE, '--source', 'replay', '--actions', out,
             '--out', out_b])
    fd = str(tmp_path / 'fd.csv')
    cd.main(['first-diff', out, out_b, '--out', fd])
    with open(fd, newline='') as f:
        rows = list(csv.DictReader(f))
    assert {r['stream'] for r in rows} == {'zero', 'joint_steps', 'sine'}
    assert all(r['what'] == 'none' for r in rows)
    with open(out, newline='') as f:
        steps = [r for r in csv.DictReader(f) if int(r['step']) > 0]
    for r in steps:
        for c in cd.COMPONENTS:
            assert float(r[c]) == pytest.approx(float(r['port_' + c]), abs=1e-6)


def test_cross_eval_checks_hashes(tmp_path):
    run = tmp_path / 'mujoco-s0'
    run.mkdir()
    (run / 'model.zip').write_bytes(b'm')
    (run / 'vecnormalize.pkl').write_bytes(b'v')
    listing = tmp_path / 'sha.txt'
    listing.write_text('%s  mujoco-s0/model.zip\n%s  mujoco-s0/vecnormalize.pkl\n'
                       % (cd.sha256(str(run / 'model.zip')), cd.sha256(str(run / 'vecnormalize.pkl'))))
    assert cd.check_hashes(str(run / 'model.zip'), str(listing)) == 'mujoco-s0'
    (run / 'model.zip').write_bytes(b'changed')
    with pytest.raises(SystemExit, match='SHA-256'):
        cd.check_hashes(str(run / 'model.zip'), str(listing))
