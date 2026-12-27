"""Card 499: the slow-down rule and the wheelchair, a link that no joint can take away, and a method that is done. Where none of the three matters, nothing changes."""
import numpy as np

from tools.dressing_path import damper


def run_of(monkeypatch, limits, robot, cond, method, person):
    from assistive_mujoco.envs.dressing import DressingEnv
    from tools.compare.run import one
    from tools.tuned_script import run as script
    for k, v in dict(ASSISTIVE_FRICTION='true', ASSISTIVE_STEP='', ASSISTIVE_MORE='', ASSISTIVE_LIMITS=limits, ASSISTIVE_CHAIR='', ASSISTIVE_FREE='', ASSISTIVE_DONE='').items():
        monkeypatch.setenv(k, v)
    monkeypatch.setattr(DressingEnv, 'EVERY_PHYSICS_STEP', True)
    monkeypatch.setattr(DressingEnv, 'TIME_STEP', 0.005)
    monkeypatch.setattr(DressingEnv, 'N_SUBSTEPS', 20)
    monkeypatch.setattr(script, '_ENVS', {})
    rule, out = damper.damped, []

    def damped(*a, **k):
        out.append(np.array(rule(*a, **k)))
        return out[-1]
    monkeypatch.setattr(damper, 'damped', damped)
    r = one((robot, cond, method, person))
    monkeypatch.setattr(damper, 'damped', rule)
    return r, out


def test_a_link_is_not_sent_through_the_wheelchair(monkeypatch):
    who = ('Panda', 'posture+', 'way, by the elbow', 604068)            # link 4 stood against the chair, link 5 lay on the upper arm with 28 N
    old, a = run_of(monkeypatch, 'needed', *who)
    new, b = run_of(monkeypatch, 'all', *who)
    assert old['robot_n'] > 10 and new['robot_n'] == 0 and new['good']
    k = next(i for i, (x, y) in enumerate(zip(a, b)) if not np.array_equal(x, y))
    assert k > 10                                                       # bit by bit the same until a link comes to the chair


def test_a_method_that_is_done_still_gives_way(monkeypatch):
    who = ('Jaco', 'elbow bends mid-pull', 'way', 599096)               # the sleeve was up, the robot stood still and the person's hand came down on its second link
    old, _ = run_of(monkeypatch, 'needed', *who)
    new, _ = run_of(monkeypatch, 'all', *who)
    assert old['robot_n'] > 10 and new['robot_n'] < 5 and new['good']


def test_without_the_rule_nothing_is_kept(monkeypatch):
    from types import SimpleNamespace
    monkeypatch.setenv('ASSISTIVE_LIMITS', 'all')
    u, act = SimpleNamespace(asked_the_rule=None, iteration=5), np.zeros(7)
    assert damper.kept() and damper.when_done(u, act) is act
    u.asked_the_rule = (5, 0.03)                                        # asked in this very step: the method still does it itself
    assert damper.when_done(u, act) is act
