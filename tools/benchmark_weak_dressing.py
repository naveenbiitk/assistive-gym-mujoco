"""Simulator-state DressingJaco controller and stock-task benchmark."""
import argparse
import csv

import gymnasium as gym
import mujoco
import numpy as np

from assistive_mujoco.envs.human_params import human_params
from assistive_mujoco.train_sb3 import RetryFailedReset, register_envs

FIELDS = ('seed', 'success', 'progress_m', 'return', 'peak_n', 'fore_steps', 'upper_steps')
ENV_ID = 'assistive_mujoco/DressingJaco-v0'


def unit(vector):
    return vector / max(np.linalg.norm(vector), 1e-9)


def clip(vector, radius):
    return vector * min(1, radius / max(np.linalg.norm(vector), 1e-9))


def damped_action(jacobian, error, command_scale):
    """Solve the position-only damped least-squares update and bound the command."""
    dq = jacobian.T @ np.linalg.solve(
        jacobian @ jacobian.T + .004 * np.eye(3), clip(2.5 * error, .12)
    )
    return clip(dq / command_scale, .95)


def run(seed, env, args, frame_callback=None):
    """Roll out all 200 steps; use the environment's own success and force outputs."""
    _, _ = env.reset(seed=seed)
    base = env.unwrapped
    model, data = base.sim.model, base.sim.data
    if frame_callback is not None:
        frame_callback(base, 0, 0., False)
    jac_pos, jac_rot = np.zeros((3, model.nv)), np.zeros((3, model.nv))
    offset = None
    peak = total_return = 0.
    fore_steps = upper_steps = 0
    for i in range(200):
        shoulder, elbow, wrist = (
            data.xpos[key].copy() for key in (base.shoulder_id, base.elbow_id, base.wrist_id)
        )
        center = np.concatenate(base.sleeve.triangle_points()).mean(axis=0)
        ee = data.site_xpos[base.ee_site].copy()
        if offset is None:
            offset = ee - center
        hand_end = wrist + 2 * human_params(base.gender).hand_radius * unit(wrist - elbow)
        phase = np.interp(i, [0, 60, 110, 167, 200], [0, 0, 1, 2, 2])
        hand = hand_end + args.lead * unit(wrist - elbow)
        if phase <= 1:
            target = hand + (elbow - hand) * phase
        else:
            target = elbow + (shoulder - elbow) * (phase - 1) * .9
        goal = target + offset + np.array([0, args.y, args.z])
        error = goal - ee + args.feedback * clip((ee - center) - offset, .05)
        mujoco.mj_jacSite(model, data, jac_pos, jac_rot, base.ee_site)
        jacobian = jac_pos[:, base.robot_dofadr]
        command_scale = base.ACTION_SCALE * base.ACTION_REPEAT * base.action_scale()
        action = damped_action(jacobian, error, command_scale)
        if args.hold and base.task_success >= base.config('task_success_threshold'):
            action.fill(0)
        obs, reward, _, _, info = env.step(action)
        force = info['total_force_on_human_newtons']
        if not (np.isfinite(obs).all() and np.isfinite([force, reward]).all()):
            raise FloatingPointError(f'Nonfinite transition: seed {seed}, step {i+1}')
        total_return += reward
        peak = max(peak, force)
        fore_steps += info['forearm_in_sleeve']
        upper_steps += info['upperarm_in_sleeve']
        if frame_callback is not None:
            frame_callback(base, i + 1, base.task_success, bool(info['task_success']))
        if args.trace and i % 10 == 0:
            print(i, np.round(np.r_[target, center, ee, target - center], 3),
                  round(base.task_success, 3), info['forearm_in_sleeve'],
                  info['upperarm_in_sleeve'], round(peak, 1))
    return seed, info['task_success'], base.task_success, total_return, peak, fore_steps, upper_steps


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name, value in dict(lead=.015, y=0., z=0., feedback=.35).items():
        parser.add_argument('--' + name, type=float, default=value)
    parser.add_argument('--first', type=int, default=154000)
    parser.add_argument('--n', type=int, default=100)
    parser.add_argument('--hold', action='store_true')
    parser.add_argument('--out', required=True)
    parser.add_argument('--trace', action='store_true')
    args = parser.parse_args()
    if args.n < 1:
        parser.error('--n must be positive')
    register_envs('assistive_mujoco')
    with RetryFailedReset(gym.make(ENV_ID), 10) as env, open(args.out, 'x', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(FIELDS)
        for seed in range(args.first, args.first + args.n):
            row = run(seed, env, args)
            print(row, flush=True)
            writer.writerow(row)
            f.flush()


if __name__ == '__main__':
    main()
