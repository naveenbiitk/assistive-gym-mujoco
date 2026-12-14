"""Evaluate a fixed geometric FeedingJaco/Sawyer policy in the original simulator."""
import argparse
import csv
from dataclasses import dataclass
import hashlib
from pathlib import Path

import gymnasium as gym
import mujoco
import numpy as np
from scipy.spatial.transform import Rotation

from assistive_mujoco.train_sb3 import RetryFailedReset, register_envs

ROBOTS = ('Jaco', 'Sawyer')
SUCCESS_PIECES = 6
COLUMNS = ('seed', 'success', 'food', 'return', 'peak_newtons', 'mean_newtons',
           'min_distance_m', 'reset_retries', 'start_sha256')


@dataclass(frozen=True)
class Geometry:
    x: float = .001
    y: float = .006
    z: float = .017
    gain: float = 1.
    rot: float = 1.
    speed: float = 1.
    lift: float = 0.


def limit_norm(vector, max_norm):
    return vector * min(1., max_norm / max(np.linalg.norm(vector), 1e-8))


def damped_action(jac_pos, jac_rot, position_error, orientation_error, command_scale):
    rotation_weight = .24
    jac = np.vstack([jac_pos, rotation_weight * jac_rot])
    err = np.r_[limit_norm(2.5 * position_error, .09),
                rotation_weight * limit_norm(orientation_error, .4)]
    dq = jac.T @ np.linalg.solve(jac @ jac.T + .004 * np.eye(6), err)
    return limit_norm(dq / command_scale, .82)


class Controller:
    """Uses the site Jacobian and exact simulator mouth target, but no particle position."""
    def __init__(self, env, options=Geometry()):
        self.env, self.options = env, options
        self.site = env.tool_tip_site
        self.initial_rotation = self.rotation()
        self.initial_position = env.sim.data.site_xpos[self.site].copy()
        self.food_offset = np.array([options.x, options.y, options.z])
        self.lift_complete = False
        self.jac_pos = np.zeros((3, env.sim.model.nv))
        self.jac_rot = np.zeros_like(self.jac_pos)

    def rotation(self):
        return Rotation.from_matrix(self.env.sim.data.site_xmat[self.site].reshape(3, 3))

    def action(self):
        b, a = self.env, self.options
        if b.task_success >= SUCCESS_PIECES:
            return np.zeros(b.action_robot_len)
        m, d = b.sim.model, b.sim.data
        p = d.site_xpos[self.site]
        goal = b.target_pos - self.food_offset
        if a.lift and not self.lift_complete:
            bypass = self.initial_position + np.array([0., 0., a.lift])
            if np.linalg.norm(p - bypass) < .025 or b.iteration >= 45:
                self.lift_complete = True
            else:
                goal = bypass
        rot = (self.initial_rotation * self.rotation().inv()).as_rotvec()
        mujoco.mj_jacSite(m, d, self.jac_pos, self.jac_rot, self.site)
        dofs = b.robot_dofadr
        scale = b.ACTION_SCALE * b.ACTION_REPEAT * b.action_scale()
        return a.speed * damped_action(self.jac_pos[:, dofs], self.jac_rot[:, dofs],
                                       a.gain * (goal - p), a.rot * rot, scale)


def evaluate(robot, first, count, options=Geometry()):
    register_envs('assistive_mujoco')
    env = RetryFailedReset(gym.make(f'assistive_mujoco/Feeding{robot}-v0'), 10)
    b = env.unwrapped
    try:
        for seed in range(first, first + count):
            obs, info = env.reset(seed=seed)
            retries = info['reset_retries']
            h = hashlib.sha256(np.asarray(obs, dtype=np.float64).tobytes()).hexdigest()
            policy = Controller(b, options)
            ret, forces, min_dist = 0., [], 1.
            while True:
                obs, reward, term, trunc, info = env.step(policy.action())
                f = info['total_force_on_human_newtons']
                if not (np.isfinite(obs).all() and np.isfinite([reward, f]).all()):
                    raise FloatingPointError(f'nonfinite transition for seed {seed}')
                forces.append(f)
                ret += reward
                min_dist = min(min_dist, float(np.linalg.norm(obs[7:10])))
                if term or trunc:
                    break
            yield (seed, info['task_success'], b.task_success, ret, max(forces),
                   np.mean(forces), min_dist, retries, h)
    finally:
        env.close()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--robot', choices=ROBOTS, required=True)
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--first', type=int, default=152000)
    p.add_argument('--count', type=int, default=100)
    a = p.parse_args()
    if a.count < 1 or a.out.exists():
        p.error('choose a new output path and positive evaluation count')
    rows = list(evaluate(a.robot, a.first, a.count))
    with a.out.open('x', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(COLUMNS)
        writer.writerows(rows)
    print(f'{a.robot}: {sum(r[1] for r in rows)}/{len(rows)} success; '
          f'{np.mean([r[4] for r in rows]):.2f} N mean peak force')


if __name__ == '__main__':
    main()
