"""Card 399: people who bite on the spoon or close the mouth early (tools/hard_bite)."""
import os

import numpy as np
import pytest

pytest.importorskip('mujoco')

os.environ.setdefault('MUJOCO_GL', 'egl')


@pytest.fixture(autouse=True)
def only_here(monkeypatch):
    """tools/hard_bite chooses body and friction by environment variables; other tests must not get them."""
    monkeypatch.setenv('MOUTH_FRICTION', 'true')
    monkeypatch.setenv('ASSISTIVE_BODY', 'real')
    monkeypatch.setenv('OMP_NUM_THREADS', '1')


def test_groups_are_as_said():
    from tools.hard_bite.people import biter
    ways = {g: [biter(s, g) for s in range(300)] for g in ('usual', 'firm', 'clamp', 'early')}
    usual = np.array([w['bite'] for w in ways['usual']])
    assert 0.65 < np.median(usual) < 0.95 and np.mean(usual > 2.1) < 0.06
    assert all(2 <= w['bite'] <= 4 for w in ways['firm'])
    assert all(8 <= w['clamp'] <= 30 and 2 <= w['lasts'] <= 8 for w in ways['clamp'])
    assert all(w['kind'] == 'closes early' and w['reacts'] <= 0.2 for w in ways['early'])
    assert all(w['kind'] != 'closes early' for g in ('usual', 'firm', 'clamp') for w in ways[g])


def test_a_clamped_spoon_is_the_persons_own_force_and_comes_out():
    """An ideal hand and a person who clamps: the teeth press hard, little of it is added by the hand, the hand waits, the spoon comes out."""
    from tools.hard_bite.episode import with_hand
    from tools.hard_bite.run import NEW
    row = with_hand(1220001, NEW, 'clamp', spoon='shortdrop')
    assert 'clamps' in row['log'] and 'lets go' in row['log']
    assert row['own'] > 8 and row['force'] > 2 * 8                  # both rows of teeth
    assert row['added'] < 10 and row['net'] < 10
    assert row['out_mm'] > 10


def test_nothing_changes_for_card_374(monkeypatch):
    """Without the switch the mouth has the friction of card 374."""
    import mujoco
    from tools.feed_faces import mouth
    m = mujoco.MjModel.from_xml_string('<mujoco><worldbody><geom name="a" size="1"/></worldbody></mujoco>')
    monkeypatch.delenv('MOUTH_FRICTION')
    mouth.finalize(m)
    assert m.opt.cone == mujoco.mjtCone.mjCONE_PYRAMIDAL and m.opt.impratio == 1
    monkeypatch.setenv('MOUTH_FRICTION', 'true')
    mouth.finalize(m)
    assert m.opt.cone == mujoco.mjtCone.mjCONE_ELLIPTIC and m.opt.impratio == 100
