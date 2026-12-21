"""Scripted feeding: move the spoon to a point just outside the mouth and hold it there. No learning.

Reads simulator state (joints, spoon pose, mouth and head pose), never food positions. ``standoff`` comes from
the robot-free test (``spoon_only.py``).
"""
from dataclasses import dataclass

import numpy as np
import mujoco
from scipy.spatial.transform import Rotation

FOOD_OFFSET = np.array([.001, .006, .017])     # the food's centre above the spoon's frame, as the older scripts


@dataclass(frozen=True)
class Options:
    standoff: float = 0.0          # m outside the mouth along the face's normal
    free_yaw: bool = False         # keep the spoon level only; let it turn about the vertical
    limits: bool = False           # leave a joint out of the solve when it would pass its limit
    speed: float = .82             # norm bound of the action


BASELINE = Options()
LADDER = Options(standoff=.025, free_yaw=True, limits=True)


def limit_norm(v, bound):
    return v * min(1., bound / max(np.linalg.norm(v), 1e-9))


def outward(sim, head_id):
    """The face's normal, out of the mouth (the head frame's -y; the mouth is at (0, -0.11, 0.03))."""
    return -sim.data.xmat[head_id].reshape(3, 3)[:, 1]


class Controller:
    ROT_WEIGHT, DAMPING = .24, .004

    def __init__(self, env, options=BASELINE):
        self.env, self.o = env, options
        self.site = env.tool_tip_site
        self.start_rotation = self.rotation()
        self.jp = np.zeros((3, env.sim.model.nv))
        self.jr = np.zeros_like(self.jp)

    def rotation(self):
        return Rotation.from_matrix(self.env.sim.data.site_xmat[self.site].reshape(3, 3).copy())

    def goal(self):
        e = self.env
        return e.target_pos - FOOD_OFFSET + self.o.standoff * outward(e.sim, e.head_id)

    def action(self):
        e, d, o = self.env, self.env.sim.data, self.o
        perr = limit_norm(2.5 * (self.goal() - d.site_xpos[self.site]), .09)
        rerr = limit_norm((self.start_rotation * self.rotation().inv()).as_rotvec(), .4)
        mujoco.mj_jacSite(e.sim.model, d, self.jp, self.jr, self.site)
        dofs = e.robot_dofadr
        jp, jr = self.jp[:, dofs], self.jr[:, dofs]
        if o.free_yaw:
            jr, rerr = jr[:2], rerr[:2]
        jac, err = np.vstack([jp, self.ROT_WEIGHT * jr]), np.r_[perr, self.ROT_WEIGHT * rerr]
        scale = e.ACTION_REPEAT * e.ACTION_SCALE * e.action_scale()
        q, lo, hi = e.robot_joint_angles(), e.robot_lower, e.robot_upper
        use = np.ones(len(q), dtype=bool)
        dq = np.zeros(len(q))
        for _ in range(len(q)):
            j = jac * use
            inv = j.T @ np.linalg.inv(j @ j.T + self.DAMPING * np.eye(len(err)))
            dq = inv @ err
            cmd = limit_norm(dq / scale, o.speed) * scale
            out = use & ((q + cmd < lo) | (q + cmd > hi))
            if not o.limits or not out.any():
                break
            use &= ~out
            dq = dq * use
        return limit_norm(dq / scale, o.speed)
