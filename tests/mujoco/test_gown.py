"""The hospital gown on both arms (card 359): the measure, the closure and the two robot arms' hold on it."""
import numpy as np
import pytest

from tools.gown.hands import Dresser
from tools.gown.run import judge, settings
from tools.gown.scene import SIDES, through

PERSON = 500011                                         # practice


def test_a_line_through_a_ring_counts_and_one_beside_it_does_not():
    a = np.linspace(0, 2 * np.pi, 12, endpoint=False)
    ring = np.stack([np.cos(a), np.sin(a), 0 * a], axis=1)
    line = np.array([[0.1, 0, 1], [0.1, 0, 0.4], [0.1, 0, -1.0]])
    net, at = through(ring, line)
    assert abs(net) == 1 and at[0][0] == 1 and at[0][1] == pytest.approx(0.4 / 1.4)
    assert through(ring, line + [2, 0, 0])[0] == 0


def test_a_run_is_good_only_when_every_mark_holds():
    good = dict(held_l='0.7', held_r='0.61', closed='1', low_l='0.1', low_r='0.4', peak='9.9', error='')
    assert judge(good)['good']
    for k, v in dict(held_l='0.59', closed='0', low_r='0', peak='10.1', error='SimulationUnstable').items():
        assert not judge(dict(good, **{k: v}))['good'], k
    assert settings('neck=0,hold=shoulder') == dict(neck=0.0, hold='shoulder')


def test_the_gown_hangs_from_two_wide_clamps_without_touching_the_person():
    d = Dresser(PERSON)
    assert d.now == 0
    p = d.g.positions()
    for s in SIDES:
        far = np.linalg.norm(p[[int(k) for k in d.g.hold[s][0]]] - d.hand[s], axis=1)
        assert len(far) >= 3 and far.max() < 0.19                               # held along the seam, within the clamp's length


def test_two_arms_start_at_the_gown_and_clear_of_the_person():
    from tools.gown.robots import ArmDresser
    d = ArmDresser(PERSON)
    for s in SIDES:
        r = d.robot[s]
        assert np.linalg.norm(d.d.xpos[r['clamp']] - d.hand[s]) < 0.01
        assert d.start[s][3] > 0.03                                             # the planned path keeps every link 3 cm or more away
    assert d.worst[0] == 0
    pull = sum(f[2] for f in d.pulls().values())
    assert pull == pytest.approx(9.81 * float(d.g.mass.sum()), abs=1.0)         # the wrists carry the gown's weight
