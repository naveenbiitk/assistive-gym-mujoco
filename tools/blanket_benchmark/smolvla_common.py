"""Shared pieces of the SmolVLA blanket baseline: camera, observation, action layout, task text, seeds.

The policy sees one 256 x 256 RGB frame from a fixed camera above the bed, the robot state, and a task sentence.
It outputs the same joint action that the scripted controllers send, plus the grasp flag.
"""
from __future__ import annotations

import mujoco
import numpy as np

TASK = "uncover the person's right forearm and hand with the blanket pull, leave the rest covered"
IMAGE_SIZE = 256
CAMERA = dict(lookat=(-0.30, -0.10, 0.85), azimuth=180.0, elevation=-75.0, distance=1.3)
FPS = 10                      # control step 0.1 s
N_STEPS = 250                 # same budget and scoring step as the fixed two-pull run in PR 25
TRAIN_SEEDS = tuple(range(3000, 3040))     # demonstrations
EVAL_SEEDS = tuple(range(4000, 4020))      # held-out scenes, never recorded or trained on
GRASP_THRESHOLD = 0.5


class TopCamera:
    def __init__(self, env):
        m = env.sim.model
        m.vis.global_.offwidth = max(int(m.vis.global_.offwidth), IMAGE_SIZE)
        m.vis.global_.offheight = max(int(m.vis.global_.offheight), IMAGE_SIZE)
        self.model = m
        self.renderer = mujoco.Renderer(m, IMAGE_SIZE, IMAGE_SIZE)
        self.cam = mujoco.MjvCamera()
        self.cam.type = mujoco.mjtCamera.mjCAMERA_FREE
        self.cam.lookat[:] = CAMERA['lookat']
        self.cam.azimuth = CAMERA['azimuth']
        self.cam.elevation = CAMERA['elevation']
        self.cam.distance = CAMERA['distance']

    def frame(self, env):
        if env.sim.model is not self.model:
            raise RuntimeError('env model changed after camera creation')
        self.renderer.update_scene(env.sim.data, self.cam)
        return self.renderer.render().copy()

    def close(self):
        self.renderer.close()


def robot_state(env) -> np.ndarray:
    """Joint positions of the arm, tool-tip position, grasp flag (float32)."""
    m, d = env.sim.model, env.sim.data
    q = d.qpos[m.jnt_qposadr[np.asarray(env.robot.joint_ids)]]
    return np.concatenate([q, env.tool_tip(), [1.0 if env.grasped is not None else 0.0]]).astype(np.float32)


def pack_action(joint_action, grasp) -> np.ndarray:
    return np.concatenate([np.asarray(joint_action, dtype=np.float32), [1.0 if grasp else 0.0]]).astype(np.float32)


def unpack_action(a):
    a = np.asarray(a, dtype=np.float64)
    return np.clip(a[:-1], -1.0, 1.0), bool(a[-1] > GRASP_THRESHOLD)


TRACE_SCHEMA = 'blanket-trace/1'


def trace_sample(i, row):
    """One 10 Hz sample, actual logged values. This task has no stop cue and these controllers have no safety
    override, so both flags are logged as the real value False (not as missing)."""
    return dict(i=i, t_s=round(row['t'], 3), tool_pos=row['tip'], tool_speed=row['tip_speed'],
                robot_person_force=row['robot_person_force'], target_exposure=row['target_exposed'],
                unintended_exposure=row['unintended_exposed'], head_coverage=row.get('head_covered'),
                stop_cue=False, safety_override=False)


def trace_episode(seed, method, rows, reset_sha):
    return dict(schema=TRACE_SCHEMA, seed=seed, method=method, reset_sha=reset_sha, hz=FPS,
                first_stop_cue_sample=None, n_samples=len(rows),
                samples=[trace_sample(i, r) for i, r in enumerate(rows)])
