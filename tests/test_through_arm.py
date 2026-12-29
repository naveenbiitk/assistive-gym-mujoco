"""The count of card 512 and the score of card 531 go by one and the same sum (tools/dressing_path/ring.py; its tests: tests/mujoco/test_judging.py)."""


def test_the_count_and_the_score_use_the_same_sum():
    from tools.dressing_path.ring import through
    from tools.fair import through_arm
    assert through_arm.count.through is through
