"""Simulator-only geometric FeedingPR2 benchmark (no checkpoint or particle positions)."""
import argparse
import csv
import hashlib
from pathlib import Path

import gymnasium as gym
import mujoco
import numpy as np
from scipy.spatial.transform import Rotation

from assistive_mujoco.train_sb3 import RetryFailedReset, register_envs

FIELDS = ('seed', 'success', 'food', 'return', 'peak_newtons', 'peak_legacy',
          'mean_newtons', 'over_5n_steps', 'min_distance_m', 'reset_retries', 'start_sha256')
FOOD_OFFSET = np.array([.001, .006, .017])
ROT_WEIGHT = .24
JOINT_DAMPING_SQ = .004
SUCCESS_PIECES = 6


def limit_norm(vector, max_norm):
    """Preserve direction and reduce magnitude to the requested bound."""
    return vector * min(1., max_norm / max(np.linalg.norm(vector), 1e-8))


def damped_action(jac_pos, jac_rot, position_error, orientation_error, command_scale):
    """Regularized task-space solve in world coordinates; actions are norm-bounded."""
    jac = np.vstack([jac_pos, ROT_WEIGHT * jac_rot])
    err = np.r_[limit_norm(2.5 * position_error, .09),
                ROT_WEIGHT * limit_norm(orientation_error, .4)]
    dq = jac.T @ np.linalg.solve(jac @ jac.T + JOINT_DAMPING_SQ * np.eye(6), err)
    return limit_norm(dq / command_scale, .82)


class FeedingPR2Controller:
    """Feedback from simulated joints/spoon pose and the env's mouth target.

    Maintain the initial spoon orientation and move the spoon toward a fixed
    offset below the mouth. No particle positions, gender labels, reset IDs,
    lookahead, dynamics modification, or future rollout results are used.
    This also uses the simulator's completion counter to hold once done.
    """
    def __init__(self, env):
        self.env = env
        self.sim = env.sim
        self.site = env.tool_tip_site
        self.initial_rotation = self.rotation()
        self.jpos = np.zeros((3, self.sim.model.nv))
        self.jrot = np.zeros_like(self.jpos)

    def rotation(self):
        return Rotation.from_matrix(self.sim.data.site_xmat[self.site].reshape(3, 3).copy())

    def action(self):
        env, data = self.env, self.sim.data
        if env.task_success >= SUCCESS_PIECES:
            return np.zeros(env.action_robot_len)
        tip = data.site_xpos[self.site]
        position_error = env.target_pos - FOOD_OFFSET - tip
        orientation_error = (self.initial_rotation * self.rotation().inv()).as_rotvec()
        mujoco.mj_jacSite(self.sim.model, data, self.jpos, self.jrot, self.site)
        dofs = env.robot_dofadr
        scale = env.ACTION_REPEAT * env.ACTION_SCALE * env.action_scale()
        return damped_action(self.jpos[:, dofs], self.jrot[:, dofs], position_error,
                             orientation_error, scale)


def evaluate(first, count):
    register_envs('assistive_mujoco')
    env = RetryFailedReset(gym.make('assistive_mujoco/FeedingPR2-v0'), 10)
    base = env.unwrapped
    try:
        for seed in range(first, first + count):
            obs, info = env.reset(seed=seed)
            retries = info['reset_retries']
            start = hashlib.sha256(np.asarray(obs, dtype=np.float64).tobytes()).hexdigest()
            policy = FeedingPR2Controller(base)
            ret = 0.
            dist, forces, legacy = [], [], []
            while True:
                obs, reward, term, trunc, info = env.step(policy.action())
                force = info['total_force_on_human_newtons']
                if not (np.isfinite(obs).all() and np.isfinite([force, reward]).all()):
                    raise FloatingPointError(f'nonfinite transition for seed {seed}')
                dist.append(float(np.linalg.norm(obs[7:10])))
                forces.append(force)
                legacy.append(info['total_force_on_human'])
                ret += reward
                if term or trunc:
                    break
            yield (seed, info['task_success'], base.task_success, ret, max(forces),
                   max(legacy), np.mean(forces), np.count_nonzero(np.asarray(forces) > 5),
                   min(dist), retries, start)
    finally:
        env.close()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--first', type=int, default=130000)
    p.add_argument('--count', type=int, default=100)
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args()
    if a.count < 1:
        p.error('--count must be positive')
    rows = list(evaluate(a.first, a.count))
    with a.out.open('x', newline='') as f:
        w = csv.writer(f)
        w.writerow(FIELDS)
        w.writerows(rows)


if __name__ == '__main__':
    main()
