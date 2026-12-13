import numpy as np

from tools.card189_ppo_pilot import ControllerConfig, evaluate, make


def test_assisted_pilot_keeps_original_reward_and_space_contract():
    env = make("assist", ControllerConfig())
    try:
        obs, _ = env.reset(seed=100180)
        assert env.observation_space.contains(obs)
        obs, raw, terminated, truncated, info = env.step(np.zeros(3, dtype=np.float32))
        assert env.observation_space.contains(obs)
        assert raw == sum(info["reward_terms"].values())
        assert not terminated and not truncated
    finally:
        env.close()


def test_zero_residual_matches_teacher_under_matched_seed():
    cfg = ControllerConfig(period=24, adaptive=False)
    a, b = make("teacher", cfg), make("assist", cfg)
    try:
        assert list(evaluate(a, None, [100180])) == list(evaluate(b, None, [100180]))
    finally:
        a.close()
        b.close()


def test_reporting_rejects_different_heldout_seed_sets(tmp_path):
    import pytest
    from tools.card189_pilot_report import summarize

    teacher = tmp_path / "teacher.csv"
    learner = tmp_path / "learner.csv"
    header = "seed,success,scratches,raw_return,peak_human_force_N,target_steps,steps\n"
    teacher.write_text(header + "100300,0,2,1.5,4.0,15,200\n")
    learner.write_text(header + "100301,1,25,17,5.0,90,200\n")
    with pytest.raises(ValueError, match="evaluation seeds differ"):
        summarize([teacher, learner])
    learner.write_text(header + "100300,1,25,17,5.0,90,200\n")
    assert summarize([teacher, learner])["learner"]["gained_successes_vs_teacher"] == 1


def test_unstable_rollouts_stay_in_success_denominator(tmp_path):
    from assistive_mujoco.core.sim import SimulationUnstable
    from tools.card189_pilot_report import summarize

    class Broken:
        def reset(self, **kwargs):
            raise SimulationUnstable("test")

    rows = list(evaluate(Broken(), None, [100400, 100401]))
    assert rows == [[100400, 0, 0, "", "", 0, 0, "unstable"],
                    [100401, 0, 0, "", "", 0, 0, "unstable"]]
    csv = tmp_path / "teacher.csv"
    csv.write_text("seed,success,scratches,raw_return,peak_human_force_N,target_steps,steps,status\n"
                   "100400,1,25,10,8,40,200,complete\n"
                   "100401,0,0,,,4,30,unstable\n")
    row = summarize([csv])["teacher"]
    assert (row["episodes"], row["successes"], row["unstable"]) == (2, 1, 1)
    assert row["peak_force_mean_N"] == 8
