"""A real arm's kinematics and the gym's weak motors in place of the ideal hand (card 360).

The arm follows the same way of the cup (:class:`way.Sips`) with the gym's own actions: joint steps from damped
least squares on the pose of the cup. All of it could run on a real arm: it uses the arm's joints, how the cup sits
in the hand, the place of the mouth and the direction of the face, and the weight of the cup.
"""
import importlib

import mujoco
import numpy as np
from scipy.spatial.transform import Rotation

from tools.drinking.cups import RIM_HEIGHT, RIM_RADIUS, SlantedCup
from tools.drinking.way import Sips, cup_pose

HALF_TURN = Rotation.from_rotvec([0, np.pi, 0])
ARMS = ('Jaco', 'Sawyer', 'Panda', 'PR2', 'Baxter')


def env_class(robot, cup='slanted'):
    base = getattr(importlib.import_module('assistive_mujoco.envs.drinking_envs'), 'Drinking%sEnv' % robot)
    return base if cup == 'round' else type('Drinking%sSlantedCupEnv' % robot, (base,), {'tool_class': SlantedCup})


class Arm:
    """Actions that make the robot's cup follow the way. The lip is on the cup's -z side, away from where the
    hand would have to pass the face: the hand stays at the person's right and the cup turns about the hand's own
    axis."""
    LAG_PLACE, LAG_TILT = 0.02, 5.0       # the way waits for an arm that is further behind than this (m, degrees)

    def __init__(self, env, ways=Sips, **kw):
        self.env = env
        n = env.sim.model.nv
        self.jp, self.jr = np.zeros((3, n)), np.zeros((3, n))
        pos, R = self.cup()
        self.way = ways(env, pos + RIM_HEIGHT * R[:, 1] - RIM_RADIUS * R[:, 2], -R[:, 2], **kw)
        self.goal = (self.way.lip.copy(), self.way.heading.copy(), 0.0)
        rate, _ = env.robot_servo_settings()
        # what one unit of action moves a joint in one control step
        self.per_action = (1 - np.exp(-rate * env.control_dt)) * env.ACTION_REPEAT * env.ACTION_SCALE * env.action_scale()
        lower, upper = env.robot_lower, env.robot_upper
        self.free = ~(np.isfinite(lower) & np.isfinite(upper)) | (upper - lower > 7)      # turns without end
        self.rest = np.where(self.free, 0.0, 0.5 * (np.nan_to_num(lower) + np.nan_to_num(upper)))
        self.half = np.where(self.free, 1.0, 0.5 * (np.nan_to_num(upper) - np.nan_to_num(lower)))

    def cup(self):
        d, site = self.env.sim.data, self.env.tool_tip_site
        return d.site_xpos[site].copy(), d.site_xmat[site].reshape(3, 3).copy()

    def __call__(self):
        env, d = self.env, self.env.sim.data
        pos, R = self.cup()
        lip = pos + RIM_HEIGHT * R[:, 1] - RIM_RADIUS * R[:, 2]
        tilt = np.degrees(np.arccos(np.clip(R[2, 1], -1, 1)))
        self.way.real_tilt = tilt
        behind = np.linalg.norm(self.goal[0] - lip) > self.LAG_PLACE or abs(np.degrees(self.goal[2]) - tilt) > self.LAG_TILT
        if not behind:
            self.goal = tuple(np.copy(x) for x in self.way.next())
        _, quat = cup_pose(*self.goal)
        want = Rotation.from_quat(quat, scalar_first=True) * HALF_TURN     # the robots' cup has its lip at -z
        turn = (want * Rotation.from_matrix(R).inv()).as_rotvec()
        mujoco.mj_jacSite(env.sim.model, d, self.jp, self.jr, env.tool_tip_site)
        # position is held at the lip, the point that must not move while the cup turns
        dofs = env.robot_dofadr
        arm = lip - pos
        jr = self.jr[:, dofs]
        jlip = self.jp[:, dofs] + np.cross(jr.T, arm).T
        move = self.goal[0] - lip
        W = 0.12                                            # m per rad: a turn against a shift
        J = np.vstack([jlip, W * jr])
        e = np.r_[_limit(move, 0.03), W * _limit(turn, 0.25)]
        A = J @ J.T + 1e-4 * np.eye(6)
        dq = J.T @ np.linalg.solve(A, e)
        q = env.robot_joint_angles()
        pull = np.where(self.free, 0.0, (self.rest - q) / self.half)
        near = np.clip((np.abs(pull) - 0.7) / 0.3, 0, 1) * np.sign(pull)
        dq += (np.eye(len(dofs)) - J.T @ np.linalg.solve(A, J)) @ (0.05 * near)
        a = dq / self.per_action
        return (a / max(1.0, np.abs(a).max())).astype(np.float32)


def _limit(v, most):
    return v * min(1.0, most / max(np.linalg.norm(v), 1e-9))
