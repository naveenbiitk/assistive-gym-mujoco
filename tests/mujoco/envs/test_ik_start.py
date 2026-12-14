"""The Jaco's reset IK start option ``ik_start`` (card #207).

``ik_start='random'`` is the default and must leave the reset exactly as it was; ``'chain'`` starts the IK restarts the
way the original code's reset does (from the arm's reset pose, each restart from the previous solution). The check that
the option reaches the original code's joint-space range is a run on seeds, in the hub's card #207 record, not a test.
"""
import gymnasium as gym
import mujoco
import numpy as np
import pytest

from assistive_mujoco.core.ik import SiteIK, CHAIN_NULL_GAIN
from assistive_mujoco.core.transforms import quat_error
from assistive_mujoco.envs.scratch_itch_envs import ScratchItchJacoEnv

from conftest import ENV_ID, rollout


# ---------------------------------------------------------------- the solver as it was on main (7696848), copied
def _main_solve(ik, target_pos, target_quat, q0, max_iters=100, tol=1e-4):
    """``SiteIK.solve`` and ``SiteIK.solutions`` exactly as on main before card #207 (the test's frozen reference)."""
    q = np.clip(np.array(q0, dtype=np.float64), ik.lower, ik.upper)
    lam2 = ik.damping ** 2
    rows = 3 if target_quat is None else 6
    from assistive_mujoco.core.ik import ROT_WEIGHT, quat_distance
    for _ in range(max_iters):
        ik.data.qpos[ik.qadr] = q
        ik._update()
        pos, quat = ik.site_pose()
        e = target_pos - pos
        if target_quat is not None:
            e = np.concatenate([e, ROT_WEIGHT * quat_error(target_quat, quat)])
        if np.linalg.norm(e[:3]) < tol and np.linalg.norm(e[3:]) < tol:
            break
        mujoco.mj_jacSite(ik.model, ik.data, ik._jacp, ik._jacr, ik.site_id)
        J = np.vstack([ik._jacp[:, ik.dadr], ROT_WEIGHT * ik._jacr[:, ik.dadr]])[:rows]
        free = np.ones(len(q), dtype=bool)
        for _ in range(len(q)):
            Jf = J * free
            dq = Jf.T @ np.linalg.solve(Jf @ Jf.T + lam2 * np.eye(rows), e)
            blocked = free & (((q <= ik.lower) & (dq < 0)) | ((q >= ik.upper) & (dq > 0)))
            if not blocked.any():
                break
            free &= ~blocked
        n = np.abs(dq).max()
        if n > ik.max_step:
            dq *= ik.max_step / n
        q = np.clip(q + dq, ik.lower, ik.upper)
    ik.data.qpos[ik.qadr] = q
    ik._update()
    pos, quat = ik.site_pose()
    rot = 0.0 if target_quat is None else quat_distance(target_quat, quat)
    return q, float(np.linalg.norm(target_pos - pos)), rot


def _main_solutions(ik, rng, target_pos, target_quat, max_restarts=100, success_threshold=0.01, max_iters=100):
    for r in range(max_restarts):
        q0 = ik.sample_lower + (ik.sample_upper - ik.sample_lower) * rng.random(len(ik.qadr))
        q, pos_err, rot_err = _main_solve(ik, target_pos, target_quat, q0, max_iters=max_iters)
        yield r + 1, q, bool(pos_err < success_threshold and rot_err < success_threshold), pos_err + rot_err


@pytest.fixture(scope='module')
def jaco():
    """A reset Jaco env, its IK solver and the reset's target (position, quaternion)."""
    e = ScratchItchJacoEnv()
    e.reset(seed=100001)
    quat = np.zeros(4)
    mujoco.mju_mat2Quat(quat, e.sim.data.site_xmat[e.ee_site])
    yield e, e.ik, e.sim.data.site_xpos[e.ee_site].copy(), quat
    e.close()


def test_default_solver_is_the_one_on_main(jaco):
    """With no ``rest`` the damped step, and the restarts without ``chain``, are bit-identical to main's."""
    _, ik, _, _ = jaco
    target_pos, target_quat = np.array([-0.58, 0.02, 0.81]), np.array([0.5, 0.5, 0.5, 0.5])
    for seed in range(3):
        old = list(_main_solutions(ik, np.random.default_rng(seed), target_pos, target_quat, max_restarts=4))
        new = list(ik.solutions(np.random.default_rng(seed), target_pos, target_quat, max_restarts=4))
        assert len(old) == len(new) == 4
        for (n0, q0, r0, e0), (n1, q1, r1, e1) in zip(old, new):
            assert n0 == n1 and r0 == r1 and e0 == e1
            np.testing.assert_array_equal(q0, q1)


def test_chain_restart_starts_from_the_previous_solution(jaco):
    """Without the null-space term a chained restart that begins on a solution stays on it; a random restart does not."""
    _, ik, _, _ = jaco
    target_pos, target_quat = np.array([-0.58, 0.02, 0.81]), np.array([0.5, 0.5, 0.5, 0.5])
    chain = list(ik.solutions(np.random.default_rng(0), target_pos, target_quat, max_restarts=3, chain=True, null_gain=0.0))
    assert chain[0][2], 'the first restart should reach this target from the reset pose'
    np.testing.assert_array_equal(chain[0][1], chain[1][1])
    np.testing.assert_array_equal(chain[0][1], chain[2][1])
    rand = list(ik.solutions(np.random.default_rng(0), target_pos, target_quat, max_restarts=3))
    assert not np.array_equal(rand[0][1], rand[1][1])


def test_chain_restarts_continue_from_the_previous_solution(jaco):
    """With too few steps to converge, a chained restart goes on from where the last one stopped, so the error keeps falling;
    restarts that each began at the zero pose would repeat the first restart's result (null-space term off)."""
    _, ik, _, _ = jaco
    target_pos, target_quat = np.array([-0.58, 0.02, 0.81]), np.array([0.5, 0.5, 0.5, 0.5])
    chain = list(ik.solutions(np.random.default_rng(0), target_pos, target_quat, max_restarts=4, max_iters=2, chain=True,
                              null_gain=0.0))
    errors = [c[3] for c in chain]
    assert not chain[0][2], 'two steps should not reach this target'
    assert all(b < a for a, b in zip(errors, errors[1:])), errors
    # the same four restarts started from the zero pose each time (what a missing chain update would do) give one error
    from_zero = []
    for _ in range(2):
        q, pos_err, rot_err = ik.solve(target_pos, target_quat, np.clip(np.zeros(len(ik.qadr)), ik.lower, ik.upper), max_iters=2)
        from_zero.append(pos_err + rot_err)
    assert from_zero[0] == from_zero[1] == errors[0]


def test_chain_first_restart_starts_from_the_zero_pose_inside_the_limits(jaco):
    """The first chained restart is a function of the zero pose clipped to the joint limits (the reference's reset
    pose), not of the pose the model happens to hold."""
    _, ik, _, _ = jaco
    target_pos, target_quat = np.array([-0.58, 0.02, 0.81]), np.array([0.5, 0.5, 0.5, 0.5])
    rest = np.random.default_rng(5).uniform(ik.lower, ik.upper)
    first = next(ik.solutions(np.random.default_rng(5), target_pos, target_quat, max_restarts=1, chain=True))
    ik.data.qpos[ik.qadr] = 1.0   # whatever the model held on entry
    again = next(ik.solutions(np.random.default_rng(5), target_pos, target_quat, max_restarts=1, chain=True))
    np.testing.assert_array_equal(first[1], again[1])
    start = np.clip(np.zeros(len(ik.qadr)), ik.lower, ik.upper)
    q, _, _ = ik.solve(target_pos, target_quat, start, rest=rest, null_gain=CHAIN_NULL_GAIN)
    np.testing.assert_array_equal(first[1], q)


def test_null_space_term_moves_the_joints_not_the_hand(jaco):
    """With a rest pose the solution differs from the plain one but reaches the same target (the 7-DOF arm's redundancy)."""
    _, ik, _, _ = jaco
    target_pos, target_quat = np.array([-0.58, 0.02, 0.81]), np.array([0.5, 0.5, 0.5, 0.5])
    start = np.clip(np.zeros(len(ik.qadr)), ik.lower, ik.upper)
    # a start 5 cm from the target, so that the loop runs several steps, then a large gain so the drift shows
    plain = ik.solve(target_pos + np.array([0.05, 0, 0]), target_quat, start)
    rest = np.full(len(ik.qadr), 1.0)
    drift = ik.solve(target_pos + np.array([0.05, 0, 0]), target_quat, start, rest=rest, null_gain=0.05)
    assert plain[1] < 0.01 and drift[1] < 0.01, (plain[1:], drift[1:])
    assert np.abs(plain[0] - drift[0]).max() > 1e-3


# ---------------------------------------------------------------- the env
def test_default_option_is_random_and_its_spellings_give_the_same_reset():
    """``ik_start`` unset, ``None`` and ``'random'`` are the same reset: seeded rollouts equal byte for byte. (That the default is
    unchanged from main is shown by the frozen-solver test above and by the rollout digests in the hub record.)"""
    acts = np.random.default_rng(3).uniform(-1, 1, size=(12, 7)).astype(np.float32)
    envs = [ScratchItchJacoEnv(), ScratchItchJacoEnv(ik_start=None), ScratchItchJacoEnv(ik_start='random')]
    try:
        assert [e.ik_start for e in envs] == ['random'] * 3
        for seed in (1, 2, 100003):
            ref_obs, ref_rew = rollout(envs[0], seed, acts)
            for e in envs[1:]:
                obs, rew = rollout(e, seed, acts)
                assert obs.tobytes() == ref_obs.tobytes() and rew.tobytes() == ref_rew.tobytes()
    finally:
        for e in envs:
            e.close()


def test_default_env_calls_the_robots_restarts_without_new_arguments(monkeypatch):
    """A default env calls the robot's restarts without the new arguments, as before the card."""
    seen = []
    from assistive_mujoco.envs.agents.robot import Robot
    original = Robot.ik_random_restarts

    def spy(self, *a, **kw):
        seen.append(dict(kw))
        return original(self, *a, **kw)

    monkeypatch.setattr(Robot, 'ik_random_restarts', spy)
    e = ScratchItchJacoEnv()
    e.reset(seed=1)
    e.close()
    assert seen == [{}]


def test_chain_reset_starts_in_the_original_codes_range_on_seeds_that_reach():
    """On three seeds whose first restart reaches the target: q0 and q5 where the original code's resets are
    (q0 1.49-2.13, q5 1.13-1.37 on its seeds 100000-100099; the asserted bounds 1.2-2.4 and 1.13-1.4 are wider), not spread
    over the circle as the default's."""
    e = ScratchItchJacoEnv(ik_start='chain')
    try:
        for seed in (100001, 100002, 100005):
            _, info = e.reset(seed=seed)
            assert info['ik_success'] and info['ik_restarts'] <= 3
            q = e.sim.data.qpos[e.robot_qadr]
            assert 1.2 < q[0] < 2.4 and 1.13 < q[5] < 1.4, q
    finally:
        e.close()


def test_chain_reset_is_seeded():
    e = ScratchItchJacoEnv(ik_start='chain')
    try:
        a = e.reset(seed=100001)[0]
        e.reset(seed=100002)
        b = e.reset(seed=100001)[0]
        assert a.tobytes() == b.tobytes()
    finally:
        e.close()


def test_option_through_gym_make_and_its_limits():
    e = gym.make(ENV_ID, ik_start='chain')
    assert e.unwrapped.ik_start == 'chain'
    e.close()
    with pytest.raises(ValueError, match='ik_start'):
        ScratchItchJacoEnv(ik_start='nearest')
    from assistive_mujoco.envs.scratch_itch_envs import ScratchItchPandaEnv
    with pytest.raises(ValueError, match='ik_start'):
        ScratchItchPandaEnv(ik_start='chain')
