"""Where the Stretch has to stand, and how far its lift and arm go, to put its gripper at a point.

The fork samples base poses and runs an iterative IK for each candidate. The Stretch's lift and arm are
slides and its wheels roll along the bed when the arm points at it, so with the heading fixed the gripper
moves along three perpendicular lines and the answer is exact. The path of the base is not checked.
"""
from dataclasses import dataclass
from typing import Dict, Optional

import mujoco
import numpy as np

from ..core.sim import geoms_of_bodies, subtree_body_ids
from ..core.transforms import quat_from_euler
from ..envs.agents.stretch import ARM_SEGMENTS
from .scene import SIDE_SIGN, HandoverScene

GAPS = (0.05, 0.15, 0.25, 0.35, 0.45)        # m between the bed's edge and the robot's base
WRIST_YAWS = (0.0, -0.6, 0.6, 1.2)          # rad; 0 points along the arm
REACHED = 0.02                               # m
OVERLAP_TOLERANCE = 0.002                    # m


@dataclass
class RobotPose:
    base_pos: np.ndarray          # of PyBullet's base frame, as everywhere in the port
    base_quat: np.ndarray         # w, x, y, z
    joints: Dict[str, float]
    distance: float               # m, gripper to target
    penetration: float            # m, summed over overlapping pairs beyond the tolerance

    @property
    def valid(self) -> bool:
        return self.distance <= REACHED and self.penetration == 0.0


class StretchPlacer:
    def __init__(self, scene: HandoverScene, side: str):
        self.scene, self.side = scene, side
        m, r = scene.model, scene.robot
        J = mujoco.mjtObj.mjOBJ_JOINT

        def joint(name):
            return mujoco.mj_name2id(m, J, r.n(name))
        self.lift, self.yaw = joint('joint_lift'), joint('joint_wrist_yaw')
        self.arm = [joint(j) for j in ARM_SEGMENTS]
        self.free = m.jnt_qposadr[joint('base_free')]
        self.ee = m.site(r.n(r.end_effector_site)).id
        base = m.body(r.n(r.base_body)).id
        self.geoms = geoms_of_bodies(m, subtree_body_ids(m, base))
        base_site = m.site(r.n(r.base_frame_site)).id
        self.offset = (m.site_pos[base_site].copy(), m.site_quat[base_site].copy())
        # the arm points at the bed: to the person's left (+x) from their right side, and back
        self.inward = -SIDE_SIGN[side]
        self.base_quat = quat_from_euler([0.0, 0.0, self.inward * np.pi / 2.0])
        base_geoms = geoms_of_bodies(m, [base])
        self._write(np.array([0.0, 0.0, 0.09]), 0.0, 0.0, 0.0)
        boxes = np.array([scene._extent(g) for g in base_geoms])
        self.half_width = float(max(abs(boxes[:, 0, 0].min()), abs(boxes[:, 1, 0].max())))
        # where the gripper is with lift and arm at 0 and the base at (0, 0): one value per wrist yaw
        self.home = {}
        for yaw in WRIST_YAWS:
            self._write(np.array([0.0, 0.0, 0.09]), 0.0, 0.0, yaw)
            self.home[yaw] = scene.data.site_xpos[self.ee].copy()

    def _write(self, base_pos, lift, extension, yaw):
        m, d = self.scene.model, self.scene.data
        pos, quat = self.scene.robot.root_pose(base_pos, self.base_quat, offset=self.offset)
        d.qpos[self.free:self.free + 3], d.qpos[self.free + 3:self.free + 7] = pos, quat
        d.qpos[m.jnt_qposadr[self.lift]] = lift
        d.qpos[m.jnt_qposadr[self.yaw]] = yaw
        for j in self.arm:
            d.qpos[m.jnt_qposadr[j]] = extension / len(self.arm)
        mujoco.mj_kinematics(m, d)

    def place(self, target: np.ndarray) -> RobotPose:
        """The best placement for the gripper at ``target``: the first one that reaches and is clear of the
        person, the receiving hand included, and of the bed; else the one with the smallest distance +
        overlap. Leaves the scene in that placement."""
        m = self.scene.model
        others = self.scene.human_geoms + self.scene.bed_geoms
        max_lift = m.jnt_range[self.lift, 1]
        max_ext = sum(m.jnt_range[j, 1] for j in self.arm)
        best: Optional[tuple] = None
        for yaw in WRIST_YAWS:
            home = self.home[yaw]
            lift = float(np.clip(target[2] - home[2], m.jnt_range[self.lift, 0], max_lift))
            for gap in GAPS:
                x = self.scene.bed_edge(self.side) - self.inward * (gap + self.half_width)
                ext = float(np.clip(self.inward * (target[0] - home[0] - x), 0.0, max_ext))
                base = np.array([x, target[1] - home[1], 0.09])
                self._write(base, lift, ext, yaw)
                distance = float(np.linalg.norm(self.scene.data.site_xpos[self.ee] - target))
                if best is not None and distance > REACHED and distance >= best[0]:
                    continue                      # neither valid nor better than the best, whatever it overlaps
                overlap = sum(max(0.0, p - OVERLAP_TOLERANCE)
                              for _, _, p in self.scene.penetrations(self.geoms, others))
                this = (distance + overlap, base, lift, ext, yaw, distance, overlap)
                if distance <= REACHED and overlap == 0.0:
                    return self._result(this)
                if best is None or this[0] < best[0]:
                    best = this
        return self._result(best)

    def _result(self, best) -> RobotPose:
        _, base, lift, ext, yaw, distance, overlap = best
        self._write(base, lift, ext, yaw)
        joints = {'joint_lift': lift, 'joint_wrist_yaw': yaw}
        joints.update({j: ext / len(self.arm) for j in ARM_SEGMENTS})
        return RobotPose(base, self.base_quat.copy(), joints, distance, overlap)

    def apply(self, pose: RobotPose):
        """Puts the robot there and brings everything MuJoCo derives from the pose up to date."""
        self._write(pose.base_pos, pose.joints['joint_lift'], pose.joints[ARM_SEGMENTS[0]] * len(self.arm),
                    pose.joints['joint_wrist_yaw'])
        mujoco.mj_forward(self.scene.model, self.scene.data)
