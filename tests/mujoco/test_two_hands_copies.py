"""Copies of the bib, blanket and towel scripts for the paper (hub card #401, E9)."""
import importlib
import json

import numpy as np
import pytest

from tools.compare import others, sizes, two_hands


@pytest.mark.parametrize('size', ['usual', 'real'])
def test_teacher_and_network_get_the_scene_of_the_script_they_stand_beside(monkeypatch, tmp_path, size):
    for k in ('ASSISTIVE_BODY', 'ASSISTIVE_CHEST', 'ASSISTIVE_SIZES'):
        monkeypatch.setenv(k, '')
        monkeypatch.delenv(k)                                           # so that what choose() sets is taken back after the test
    monkeypatch.setenv('ASSISTIVE_SCENE', 'final')
    monkeypatch.setenv('ASSISTIVE_MORE', '')
    sizes.choose('bib', size)
    np.savez(tmp_path / 'net.npz', about=json.dumps(dict(pairs=[], n_obs=1, memory=True, script='script, repaired')))
    for pair in two_hands.PAIRS:
        task, cond, t, run = two_hands.parts(pair)
        got = []
        monkeypatch.setattr(run, 'episode', lambda job, **kw: got.append((job, sorted(kw))) or dict(error='not run'))
        for name in ('script, repaired', 'net=%s' % (tmp_path / 'net.npz')):
            others.episode((task, '', cond, name, 446007))
        two_hands.rollout(dict(pair=pair, person=446007, script='script, repaired'))
        assert [k for _, k in got] == [[], ['pilot'], ['pilot']]
        assert got[0][0] == got[1][0] == got[2][0]
        assert others.PATHS[task] in got[0][0][-1] or cond == 'chest'
        assert (size == 'real') == ('|body=' in got[0][0][-1])
        importlib.reload(run)


def test_a_network_sees_its_last_order_as_it_was_carried_out():
    """In what it learned from, letting go is -1 or 1. A network says -0.97; fed back like that it stood 30 spreads away from everything it knew."""
    said = np.array([0.3, -0.2, 0.0, 0.1, 0.5, -1.0, -0.97])
    assert (two_hands.as_done(said) == np.array([0.3, -0.2, 0.0, 0.1, 0.5, -1.0, -1.0])).all() and two_hands.as_done(np.r_[said[:6], 0.4])[6] == 1.0
