"""A person's own arm and chest (hub card #453): BodySize(chest='measured')."""
import mujoco
import numpy as np
import pytest

from assistive_mujoco.envs import human_shape
from assistive_mujoco.envs.human_creation import BodySize, add_human, human_spec

THICK = dict(shape='real', arms=1.75, trunk=1.70, legs=1.2, neck=1.1, shoulders=1.13)


def test_nothing_changes_without_asking():
    a, b = (human_spec('female', BodySize(**THICK, **more)).compile() for more in ({}, dict(chest='trunk')))
    assert a.ngeom == b.ngeom and np.array_equal(a.geom_size, b.geom_size)
    assert BodySize(**THICK).key('female') == BodySize(**THICK, chest='trunk').key('female') != BodySize(**THICK, chest='measured').key('female')
    usual = human_spec('female', BodySize(shape='real', chest='measured')).compile()                     # the usual body keeps its chest
    assert np.array_equal(usual.geom_size, human_spec('female', BodySize(shape='real', chest='trunk')).compile().geom_size)


@pytest.mark.parametrize('gender,waist,depth,breadth', [('male', 101.1, 27.9, 36.8), ('female', 112.2, 33.4, 36.7)])
def test_the_chest_is_as_measured(gender, waist, depth, breadth):
    r, straight = human_shape.chest(gender, waist)
    assert 200 * r == pytest.approx(depth) and 100 * (2 * r + straight) == pytest.approx(breadth)


def test_the_arm_meets_the_chest_only_from_the_armpit_on():
    spec = mujoco.MjSpec()
    add_human(spec, 'female', ('j_left_shoulder_x', 'j_left_shoulder_y'), size=BodySize(**THICK, chest='measured'))
    m = spec.compile()
    pairs = {tuple(sorted((m.geom(int(a)).name, m.geom(int(b)).name))) for a, b in zip(m.pair_geom1, m.pair_geom2)}
    assert pairs >= {('human/chest', 'human/left_upperarm_free'), ('human/left_upperarm_free', 'human/neck')}
    free, arm = m.geom('human/left_upperarm_free'), m.geom('human/left_upperarm')
    assert free.contype[0] == free.conaffinity[0] == 0                                                    # nothing else feels it
    assert free.pos[2] + free.size[1] + free.size[0] == pytest.approx(-human_shape.ARMPIT['female'], abs=1e-6)
    assert free.pos[2] - free.size[1] == pytest.approx(arm.pos[2] - arm.size[1], abs=1e-6) and free.size[0] == arm.size[0]


def test_the_arm_is_not_thrown_off_in_bed():
    from assistive_mujoco.envs.human_setups import SETTLE_SELF_SOLREF, BedSettler
    m = BedSettler('female', BodySize(**THICK, chest='measured')).model
    assert m.npair == 4 and np.allclose(m.pair_solref, SETTLE_SELF_SOLREF)


def test_nobody_starts_with_the_arm_in_the_chest(monkeypatch):
    pytest.importorskip('gymnasium')
    for name, value in (('ASSISTIVE_CHEST', 'measured'), ('ASSISTIVE_BODY', 'real'), ('ASSISTIVE_FRICTION', 'true')):
        monkeypatch.setenv(name, value)                                # before the import, which sets the last two itself: every later test ran on the real body
    from tools.own_arm.seated import one
    for person in (557025, 557016):                                    # a woman with 39 cm of arm; a man with a tremor
        row = one(person, 'real')
        assert float(row[7]) < 10 and max(row[-2:]) > 3
