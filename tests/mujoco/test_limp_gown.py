"""The whole gown on a person with one limp arm (hub card #405): the parts whose failure would make its numbers wrong. Whole runs are in tools/limp_gown/RESULTS.md."""
import mujoco
import numpy as np
import pytest

if mujoco.__version__ != '4.2.0':
    pytest.skip('this experiment is for MuJoCo 4.2.0 only', allow_module_level=True)

from tools.limp_arm import scene as limp
from tools.limp_arm.scene import draw
from tools.limp_gown import dress
from tools.limp_gown.dress import ThreeHands
from tools.limp_gown.run import episode, judge
from tools.limp_gown.scene import SIZES, size_for, threaded

GOOD = dict(why='', locked=1, low_l=0.05, low_r=0.1, peak=9.0, traction=0.6, raised=68)


@pytest.fixture(autouse=True)
def usual_step():
    """The slim hand's modules share one physics step."""
    before = limp.STEP
    yield
    dress.physics(before)


@pytest.mark.parametrize('bad', [dict(why='sleeves not up'), dict(locked=0), dict(low_l=-0.01), dict(low_r=9.0), dict(peak=10.1), dict(traction=1.21), dict(raised=91)])
def test_each_mark_counts(bad):
    assert judge(GOOD, 10) == 1
    assert judge({**GOOD, **bad}, 10) == 0


def test_the_shown_second_limit_moves_the_force_only():
    assert judge({**GOOD, 'peak': 12.0}, 15) == 1
    assert judge({**GOOD, 'peak': 12.0, 'raised': 95}, 15) == 0


def test_the_people_of_the_final_test_stay_locked():
    with pytest.raises(AssertionError, match='locked'):
        episode(('', 500000))


def test_thicker_arms_get_a_wider_armhole():
    wide = [size_for(r)[0] for r in (0.035, 0.05, 0.07)]
    assert wide == sorted(wide) and wide[0] < wide[-1]


@pytest.mark.parametrize('size', SIZES)
def test_the_stored_hanging_gown_belongs_to_todays_pattern(size):
    from tools.cotton_gown.scene import CottonGown
    assert threaded(*size).shape == CottonGown('cotton', *size, True).vertices.shape
