"""A person with a wrist (hub card #517): BodySize(wrist='measured')."""
import numpy as np
import pytest

from assistive_mujoco.envs import human_shape
from assistive_mujoco.envs.human_creation import BodySize, human_spec

THICK = dict(shape='real', arms=1.75, trunk=1.70, legs=1.2, neck=1.1, shoulders=1.13)


def thinnest(m, side='left'):
    """Girth (m) of the thinnest place between forearm and hand with a straight wrist, and where it is (m past the wrist joint)."""
    fore, hand = m.geom(side + '_forearm'), m.geom(side + '_hand')
    x = np.linspace(-0.02, hand.size[0], 20001)                                              # along the arm, past the wrist joint
    end = -(m.body(side + '_hand').pos[2] - (fore.pos[2] - fore.size[1]))                   # middle of the forearm's round end, past the wrist joint
    ball = lambda r, at: np.sqrt(np.clip(r ** 2 - (x - at) ** 2, 0, None))
    thick = np.maximum(np.where(x < -end, fore.size[0], ball(fore.size[0], -end)), ball(hand.size[0], -hand.pos[2]))
    k = thick.argmin()
    return 2 * np.pi * thick[k], x[k]


@pytest.mark.parametrize('gender', ['male', 'female'])
@pytest.mark.parametrize('size', [{}, dict(shape='real'), THICK])
def test_the_thinnest_place_is_a_measured_wrist(gender, size):
    without, with_one = (human_spec(gender, BodySize(**size, wrist=w)).compile() for w in ('none', 'measured'))
    assert thinnest(without)[0] < 0.003                                                    # forearm and hand touch in one point
    grown = human_shape.less(size.get('arms', 1.0), 0.25)                                  # as the hand
    for side in ('left', 'right'):
        girth, at = thinnest(with_one, side)
        assert girth == pytest.approx(human_shape.WRIST[gender] * grown, abs=5e-4) and 0 < at < 0.02
    changed = {without.geom(g).name for g in range(without.ngeom) if not (np.array_equal(without.geom_size[g], with_one.geom_size[g]) and np.array_equal(without.geom_pos[g], with_one.geom_pos[g]))}
    assert changed == {'left_forearm', 'right_forearm'}
    for name in ('body_mass', 'body_inertia', 'body_ipos', 'body_iquat'):                  # nothing weighs more, or elsewhere
        assert np.allclose(getattr(without, name), getattr(with_one, name), rtol=0, atol=1e-12), name
    assert np.array_equal(without.body_pos, with_one.body_pos) and np.array_equal(without.jnt_range, with_one.jnt_range)


def test_nothing_changes_without_asking(monkeypatch):
    monkeypatch.delenv('ASSISTIVE_WRIST', raising=False)
    assert BodySize().is_default('male') and BodySize().key('male') == BodySize(wrist='none').key('male') != BodySize(wrist='measured').key('male')
    monkeypatch.setenv('ASSISTIVE_WRIST', 'measured')
    assert BodySize().wrist == 'measured' and not BodySize().is_default('male')
    monkeypatch.setenv('ASSISTIVE_WRIST', '')
    assert BodySize().is_default('male')
