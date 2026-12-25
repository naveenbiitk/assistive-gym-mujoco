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
    got = {}
    for name in ('script', 'lets go at once'):
        env.reset(pair='towel lower legs', person=441000)
        total, over = 0.0, False
        while not over:
            seen, r, over, _, info = env.step(env.script if name == 'script' else np.r_[np.zeros(6), 1.0])
            total += r
        got[name] = total, info['done'], dict(env.row)
    row = episode(('towel', '', 'lower legs', 'script', 441000))
    assert seen.shape == (sense_count('towel'),)
    assert got['script'][1]['good'] == 1 and got['script'][0] > 10 and got['lets go at once'][0] < 0
    print(got['script'], row)
    assert row['good'] == 1 and abs(got['script'][2]['cloth_n'] - row['peak_n']) < 1.5              # the script's orders sent as seven numbers give nearly its own run
    # a policy drives the same run in the training and in the common command
    n, rng = sense_count('towel'), np.random.default_rng(0)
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
