"""Trial and error on the tasks of two robots (tools/compare/rl_two.py, card 416): a training run is the same run as in the common command, and its reward asks for the right thing."""
import os
import subprocess
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
CHECK = '''
import numpy as np
from tools.compare.others import episode
from tools.compare.rl_two import Policy, TwoHands, sense_count
from tools.compare.rl import layers


def main():
    env = TwoHands('towel', 0, 4)

    def run(person, orders):
        seen, total, over = env.reset(pair='towel lower legs', person=person)[0], 0.0, False
        while not over:
            seen, r, over, _, info = env.step(orders(env))
            total += r
        return total, info['done'], dict(env.row), seen
    total, done, _, seen = run(441000, lambda env: np.r_[np.zeros(6), 1.0])
    assert seen.shape == (sense_count('towel'),)
    assert not done['good'] and total < 1, (total, done)                 # lets go at once: the hands hardly moved, so it is worth nearly nothing
    # the script's orders sent as seven numbers give nearly its own run, and that is worth a lot. Three people, two have to agree: the last digits differ from processor to processor, and in one run on
    # GitHub they turned 4 N on person 441000 into 11 N
    got = [(run(p, lambda env: env.script)[:3], episode(('towel', '', 'lower legs', 'script', p))) for p in (441000, 441001, 441002)]
    alike = [done['good'] == 1 and total > 10 and row['good'] == 1 and abs(mine['cloth_n'] - row['peak_n']) < 1.5 for (total, done, mine), row in got]
    assert sum(alike) >= 2, (alike, got)
    print(alike)
    n, rng = sense_count('towel'), np.random.default_rng(0)
    # a policy drives the same run in the training and in the common command
    w = dict(mean=np.zeros(n), std=np.ones(n), w0=rng.normal(size=(8, n)) * 0.1, b0=np.zeros(8), w1=rng.normal(size=(8, 8)), b1=np.zeros(8), w2=rng.normal(size=(7, 8)) * 0.1, b2=np.r_[1.0, 0, 0, 1.0, 0, 0, -0.3])
    np.savez(PATH, **w)
    seen, over = env.reset(pair='towel lower legs', person=441001)[0], False
    while not over:
        seen, _, over, _, info = env.step(np.clip(layers(w, seen), -1, 1))
    row = episode(('towel', '', 'lower legs', 'rl=' + PATH, 441001))
    if not info['done']['hard']:
        assert row['peak_n'] == env.row['cloth_n'] and row['up'] == env.row['target_min']
    else:
        assert row['good'] == 0
    print('same run', info['done'], row)
'''


@pytest.mark.parametrize('body', ['real'])
def test_training_run_is_the_commands_run(tmp_path, body):
    (tmp_path / 'check_rl_two.py').write_text('PATH = %r\n' % str(tmp_path / 'policy.npz') + CHECK)
    env = dict(os.environ, ASSISTIVE_FRICTION='true', ASSISTIVE_BODY=body, PYTHONPATH=str(tmp_path) + os.pathsep + ROOT)
    r = subprocess.run([sys.executable, 'tools/friction/friction.py', 'cone=1,impratio=100', 'check_rl_two'], cwd=ROOT, env=env, capture_output=True, text=True, timeout=600)
    assert r.returncode == 0 and 'same run' in r.stdout, r.stdout + r.stderr


def test_tested_policies_are_the_same_on_both_sides():
    """The networks of card 448 order the mirror image of what they order in the scene itself; needs only the saved files."""
    import glob
    import numpy as np
    from tools.compare.rl import layers
    from tools.compare.rl_two import mirrored
    files = sorted(glob.glob(os.path.join(ROOT, 'tools', 'ppo_three', 'policies', '*.npz')))
    assert files
    rng = np.random.default_rng(0)
    for path in files:
        w = np.load(path)
        (i, s), (j, t) = mirrored(os.path.basename(path).split('_')[0], len(w['mean']))
        for x in w['mean'] + w['std'] * rng.normal(size=(20, len(w['mean']))):
            assert np.allclose(layers(w, x[i] * s), layers(w, x)[j] * t, atol=1e-4), path


def test_twin_is_saved_as_it_was_trained():
    """tools/ppo_two/twin.py: the same on both sides by its build, and the three plain layers it is saved as give the same orders."""
    torch = pytest.importorskip('torch')
    pytest.importorskip('stable_baselines3')
    import numpy as np
    from gymnasium import spaces
    from tools.compare.rl_two import mirrored, sense_count
    from tools.ppo_two.twin import Twin, plain
    n = sense_count('towel')
    (i, s), (j, t) = mirrored('towel', n)
    box = lambda k: spaces.Box(-np.inf, np.inf, (k,), np.float32)
    policy = Twin(box(n), spaces.Box(-1, 1, (len(j),), np.float32), lambda _: 1e-3, net_arch=dict(pi=[16, 16], vf=[16, 16]), mirror=mirrored('towel', n))
    x = np.random.default_rng(0).normal(size=(10, n)).astype(np.float32)
    act = lambda q: policy.get_distribution(torch.as_tensor(q.astype(np.float32))).distribution.mean.detach().numpy()
    assert np.allclose(act(x[:, i] * s), act(x)[:, j] * t, atol=1e-5)
    w = plain(policy)
    y = np.tanh(np.tanh(x @ w['w0'].T + w['b0']) @ w['w1'].T + w['b1']) @ w['w2'].T + w['b2']
    assert np.allclose(y, act(x), atol=1e-5)
