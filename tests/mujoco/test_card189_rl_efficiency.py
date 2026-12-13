import numpy as np

from tools.assistive_env_matrix import inventory
from tools.card189_ppo_pilot import make
from tools.card189_rl_efficiency import CONFIG, PrefixBudget


def test_registered_matrix_is_complete_and_stretch_arm_is_not_claimed():
    rows = list(inventory())
    assert len(rows) == len({r["env_id"] for r in rows}) == 48
    assert all(r["horizon"] == 200 and r["smoke"] == "not run" for r in rows)
    assert not any(r["robot"] == "Stretch" and r["task"] == "ArmManipulation" for r in rows)
    assert len([r for r in rows if r["robot"] == "Human only"]) == 1


def test_curriculum_prefix_is_counted_has_no_reward_credit_and_decays():
    train = PrefixBudget(make("assist", CONFIG), budget=8000, prefix=6)
    try:
        obs, _ = train.reset(seed=100750)
        assert train.learner_steps == 0 and train.total_steps == train.prefix_steps == 6
        assert train.unwrapped.task_success == 0 and obs[34] == 0
        train.step(np.zeros(3, dtype=np.float32))
        assert train.total_steps == 7
        train.learner_steps = 6000
        train.reset(seed=100750)
        assert train.prefix_steps == 6
        assert train.unwrapped.iteration == 0
    finally:
        train.close()
