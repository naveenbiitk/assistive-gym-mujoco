"""Copying the sleeve script with PPO's network and senses (card 444)."""
import os

import numpy as np
import pytest

from tools.compare import copying, rl


def test_the_answer_moves_the_robot_as_the_script_does():
    """What the network is taught, sent through PPO's hand, gives the joints the script itself would give."""
    from tools.compare.by_way import ByWay
    from tools.compare.sleeve import start
    env, way, _ = start('Jaco', 'nominal', 446000)
    u = env.unwrapped
    hand = rl.Hand(u, 446000, way)
    hand.t.slow = copying.SLOW
    script, itself = copying.asked(u, 446000), ByWay(u, 446000)
    assert np.allclose(script.wrong, hand.t.wrong) and np.allclose(script.wrong, itself.wrong)
    for _ in range(12):
        script.action()
        assert np.abs(script.err).max() < rl.FAR
        ours, theirs = hand.joints(script.err / rl.FAR), itself.action()
        assert np.allclose(ours, np.clip(theirs, -1, 1), atol=1e-6)
        env.step(ours)


def test_only_good_runs_of_the_script_are_kept(tmp_path):
    np.savez(tmp_path / '1.npz', S=np.arange(10.0).reshape(5, 2), A=np.zeros((5, 3)), n=[2, 3], person=[1, 2], good=[False, True])
    (tmp_path / 'rows.jsonl').write_text('{"file": "1.npz"}\n{"file": ""}\n')
    S, A, P = copying.runs_of(tmp_path, True)
    assert S[:, 0].tolist() == [4, 6, 8] and len(A) == 3 and set(P) == {2}
    assert len(copying.runs_of(tmp_path, False)[0]) == 5


@pytest.mark.skipif('ASSISTIVE_FRICTION' in os.environ and os.environ['ASSISTIVE_FRICTION'] != 'true', reason='other friction asked for')
def test_locked_people_are_refused(tmp_path, monkeypatch):
    import argparse
    monkeypatch.setenv('ASSISTIVE_FRICTION', 'true')
    with pytest.raises(AssertionError, match='locked'):
        copying.drive(argparse.Namespace(people='620010-620020', sizes='usual', out=str(tmp_path / 'x')))
