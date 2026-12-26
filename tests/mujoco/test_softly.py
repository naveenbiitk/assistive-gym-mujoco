"""Card 472: sleeve off without single hard presses."""
from types import SimpleNamespace as N

import numpy as np

from tools.dressing_path.damper import SHARE, _within_limits


def robot(q, lo=-1.0, hi=1.0):
    n = len(q)
    m = N(dof_jntid=np.arange(n), jnt_qposadr=np.arange(n), jnt_range=np.tile([lo, hi], (n, 1)), jnt_limited=np.ones(n))
    return N(sim=N(model=m, data=N(qpos=np.array(q, float))), robot_dofadr=np.arange(n))


def test_the_rule_does_not_count_on_a_joint_at_its_limit():
    """Two joints can take a link away from the person, the first stands at its limit: the second one does it, or nothing comes closer."""
    J, step = np.array([[0.5, 0.4], [0.0, 0.1], [0.0, 0.0]]), np.full(2, 0.08)
    away = np.array([1.0, 0.8]) * step                                  # what each joint does for the distance in a step
    x = _within_limits(robot([1.0, 0.0]), np.zeros(2), J, [away], [0.02], step)
    assert x[0] <= 1e-6 and away @ x > 0.0195
    x = _within_limits(robot([1.0, 0.0]), np.array([-1.0, -1.0]), J, [away], [0.2], step)      # more than the second can do: it stands still at worst
    assert x[0] <= 1e-6 and away @ x > -3e-4
    x = _within_limits(robot([0.97, 0.0]), np.array([1.0, 0.0]), J, [away], [-1.0], step)
    assert np.isclose(x[0], 0.03 * SHARE / 0.08)                        # a servo is told no place past its limit


def test_a_small_tremor_across_the_axes_is_seen():
    from tools.sleeve_off.run import shakes_by
    seen = [np.array([0, 0, 0, *(k % 2 * np.array([0.008, 0.008, 0.009]))]) for k in range(15)]
    assert shakes_by(seen, N()) == (False, False) and shakes_by(seen, N(sees=0.005)) == (True, True)
    assert shakes_by([np.zeros(6)] * 15, N(sees=0.005)) == (False, False)


def test_the_new_way_adds_to_the_old_one_only():
    from tools.compare.others import SOFT, split
    old, new = split('sleeve off', 'script, lifts')[2], split('sleeve off', 'script, softly')[2]
    assert new == old + '|' + SOFT and 'friction' not in new


def test_two_used_people_are_not_pressed_hard_any_more(monkeypatch):
    """690078: the first move pressed 21 N, now 6. 660045: the hand closed on a trembling arm, 17 N, now 2. The bound lies between, because a run differs a little from machine to machine."""
    from assistive_mujoco.envs.dressing import DressingEnv
    from tools.compare.run import one
    from tools.sleeve_off import run
    from tools.sleeve_off.grip import TwoGripSleeve
    for k, v in dict(ASSISTIVE_FRICTION='true', ASSISTIVE_MORE='|friction=0.65', ASSISTIVE_START='', ASSISTIVE_STEP='').items():
        monkeypatch.setenv(k, v)
    monkeypatch.setattr(TwoGripSleeve, 'SKIN', None)
    monkeypatch.setattr(DressingEnv, 'EVERY_PHYSICS_STEP', True)
    monkeypatch.setattr(DressingEnv, 'TIME_STEP', 0.005)
    monkeypatch.setattr(DressingEnv, 'N_SUBSTEPS', 20)
    monkeypatch.setattr(run, '_SCENES', {})                              # scenes of this physics step, not kept for the next test
    for robot_, arm, person in (('Panda', 'bent and low', 690078), ('Baxter', 'low', 660045)):
        r = one(('sleeve off', robot_, arm, 'script, softly|slow=0.03', person))
        assert not r['error'] and float(r['peak_n']) < 12
