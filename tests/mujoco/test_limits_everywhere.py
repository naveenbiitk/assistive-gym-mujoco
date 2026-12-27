"""Card 487: one switch gives every method's slow-down rule the joints' limits, and where no limit matters nothing changes."""
import numpy as np

from tools.dressing_path import damper

USED = ('Baxter', 'nominal', 562320)                                    # the robot's wrist pressed this person with 33 N, a joint at its limit in every step of it


def calls_of(monkeypatch, limits):
    """The same run of the simple controller and what the rule answered in it."""
    from assistive_mujoco.envs.dressing import DressingEnv
    from tools.compare.run import one
    from tools.tuned_script import run as script
    for k, v in dict(ASSISTIVE_FRICTION='true', ASSISTIVE_STEP='', ASSISTIVE_MORE='', ASSISTIVE_LIMITS=limits).items():
        monkeypatch.setenv(k, v)
    monkeypatch.setattr(DressingEnv, 'EVERY_PHYSICS_STEP', True)
    monkeypatch.setattr(DressingEnv, 'TIME_STEP', 0.005)
    monkeypatch.setattr(DressingEnv, 'N_SUBSTEPS', 20)
    monkeypatch.setattr(script, '_ENVS', {})                             # scenes of this physics step, not kept for the next test
    rule, out = damper.damped, []

    def damped(u, act, J, *a, **k):
        x = rule(u, act, J, *a, **k)
        low, up = damper.can_go(u, damper.SHARE * u.ACTION_REPEAT * u.ACTION_SCALE * u.action_scale())
        out.append((x is not act, bool((x > up + 1e-5).any() or (x < low - 1e-5).any()), np.array(x)))
        return x
    monkeypatch.setattr(damper, 'damped', damped)
    r = one((*USED[:2], 'way', USED[2]))
    monkeypatch.setattr(damper, 'damped', rule)
    return r, out


def test_the_switch_reaches_the_rule_and_the_press_goes(monkeypatch):
    old, a = calls_of(monkeypatch, '0')
    new, b = calls_of(monkeypatch, 'needed')
    assert old['robot_n'] > 10 and new['robot_n'] == 0 and new['good']
    assert any(past for near, past, _ in a if near) and not any(past for near, past, _ in b if near)
    k = next(i for i, x in enumerate(a) if x[0] and x[1])
    assert all(np.array_equal(x[2], y[2]) for x, y in zip(a[:k], b[:k]))      # bit by bit the same until the old rule counts on a joint that cannot go so far


def test_every_sleeve_method_of_the_final_test_asks_the_same_rule():
    """Nobody has a rule of their own beside damper.py but ``both=`` (tools/compare/both.py), which is not in the final test."""
    import subprocess
    out = subprocess.run(['git', 'grep', '-lE', r'\bdamped\(', '--', 'tools/*.py'], capture_output=True, text=True).stdout.split()
    assert set(out) <= {'tools/classic/hands.py', 'tools/compare/both.py', 'tools/dressing_path/base_run.py', 'tools/dressing_path/damper.py', 'tools/dressing_path/limits_run.py', 'tools/dressing_path/teacher.py', 'tools/dressing_path/trace_presses.py', 'tools/sleeve_off/run.py'}, out


def test_the_switch_says_what_it_does_and_stands_in_the_note(monkeypatch):
    import pytest

    from tools.compare.run import made_by
    monkeypatch.delenv('ASSISTIVE_BODY', raising=False)
    for x, is_ in (('', False), ('0', False), ('1', True), ('needed', 'needed'), ('all', 'all')):
        monkeypatch.setenv('ASSISTIVE_LIMITS', x)
        assert damper.switch() == is_ and made_by('sleeve on', 'usual', False)['limits'] == str(is_)
    monkeypatch.setenv('ASSISTIVE_LIMITS', 'no')
    with pytest.raises(ValueError):
        damper.switch()
