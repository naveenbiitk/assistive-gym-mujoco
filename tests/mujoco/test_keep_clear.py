"""Card 410: the feeding arm keeps clear of the person, and the spoon's holder lets go by itself (tools/keep_clear)."""
import os

import numpy as np
import pytest

pytest.importorskip('mujoco')
os.environ.setdefault('MUJOCO_GL', 'egl')


@pytest.fixture(autouse=True)
def only_here(monkeypatch):
    for k, v in (('MOUTH_FRICTION', 'true'), ('ASSISTIVE_BODY', 'real'), ('OMP_NUM_THREADS', '1')):
        monkeypatch.setenv(k, v)


def run(name, seed, group):
    from tools.keep_clear.episode import one
    row = one((name, seed, group, 'told', {}))
    assert 'error' not in row, row.get('trace')
    return row


def test_longest_run_above_a_limit():
    from tools.keep_clear.measure import longest
    assert longest([0, 11, 12, 0, 11, 11, 11, 0], 10) == 3
    assert longest([], 10) == 0 and longest([9, 9], 10) == 0


def test_the_smallest_change_keeps_the_limits():
    from tools.keep_clear.arm import smallest
    x = smallest(np.array([1.0, 0.0]), np.eye(2), np.array([[-1.0, 0.0]]), np.array([-0.2]))
    assert np.allclose(x, [0.2, 0.0], atol=1e-4)                    # x[0] may be 0.2 at most
    assert np.allclose(smallest(np.array([0.1, 0.0]), np.eye(2), np.array([[-1.0, 0.0]]), np.array([-0.2])), [0.1, 0.0])


def test_other_arms_are_the_persons_own():
    from tools.keep_clear.episode import other_arms
    assert other_arms(5) == other_arms(5) != other_arms(6)


def test_the_arm_that_pressed_a_hand_keeps_clear():
    """Card 399's robot came down on this person's hand by sight with 87 N; told, it came within 2 cm."""
    row = run('clear|ring=1', 1220406, 'clamp')
    assert row['arm'] == 0 and row['near_body_mm'] > 25 and row['eaten'] >= 6


def test_the_holder_lets_go_whatever_the_program_does():
    """The program breaks with the spoon in the mouth and drives the hand sideways."""
    bad = run('clear|ring=1|fault=2', 1220201, 'usual')
    good = run('clear|ring=1|fault=2|push=6|pull=10|across=4', 1220201, 'usual')
    assert bad['net_s_10'] > 1.0 and bad['opened'] == ''
    assert good['net_s_10'] < 0.1 and good['opened_by'] == 'sideways'
