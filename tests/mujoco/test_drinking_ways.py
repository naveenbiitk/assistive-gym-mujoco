"""The scripted drink of card 360 (tools/drinking)."""
import numpy as np

from tools.drinking.cups import RIM_HEIGHT, RIM_RADIUS, SlantedCup, parts, slanted_parts
from tools.drinking.episode import most_within


def test_most_within_counts_the_fullest_window():
    assert most_within([], 20) == 0
    assert most_within([1, 2, 3, 50, 60, 69, 70], 20) == 3   # 50, 60, 69: a window of 20 steps does not hold 70 too
    assert most_within([5] * 30, 20) == 30


def test_slanted_cup_is_low_at_the_nose_and_whole_at_the_lip():
    cup = np.vstack(slanted_parts(SlantedCup.DEPTH, SlantedCup.START, SlantedCup.SIDE))
    whole = np.vstack(parts())
    nose, lip = cup[cup[:, 2] > 0.6 * RIM_RADIUS], cup[cup[:, 2] < -0.9 * RIM_RADIUS]
    assert nose[:, 1].max() < RIM_HEIGHT - 0.7 * SlantedCup.DEPTH
    assert abs(lip[:, 1].max() - RIM_HEIGHT) < 0.002
    assert abs(cup[:, 1].min() - whole[:, 1].min()) < 1e-4   # the bottom is untouched


def test_jaco_gives_a_gentle_drink_with_its_own_fingers():
    from tools.drinking.episode import run
    from tools.drinking.robot import Arm, env_class
    env = env_class('Jaco', 'fingers')()
    row = run(env, 600190, Arm)   # a practice person
    assert row['success'] == 1 and row['drunk'] >= 48
    assert row['force_peak'] <= 10 and row['lost'] <= 6
    assert row['dropped'] == 0 and row['slip_mm'] < 15
