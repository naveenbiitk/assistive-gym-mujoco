"""The KUKA LBR iiwa 14 R820: its model, and how to find joint angles for a place of its tool (card #362)."""
import math
import os

import mujoco
import numpy as np

XML = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'kuka_iiwa_14', 'iiwa14.xml')
FLANGE = 0.045                                                         # m, from the last joint's frame to the flange
TORQUE = np.array([320, 320, 176, 176, 110, 40, 40.0])                 # Nm, the limits in KUKA's data sheet
FASTEST = np.radians([85, 85, 100, 75, 130, 135, 135.0])               # rad/s, the same
LIMIT = np.radians([170, 120, 170, 120, 170, 120, 175.0])


def load():
    s = mujoco.MjSpec.from_file(XML)
    for k in list(s.keys):
        s.delete(k)
    for a in list(s.actuators):
        s.delete(a)
    return s


class Kinematics:
    """The arm alone, its base at the origin, with a tool ``length`` metres in front of the flange, turned by ``turn`` (a rotation matrix from tool to flange)."""
    def __init__(self, length, turn=np.eye(3)):
        s = load()
        for g in list(s.geoms):
            if g.type == mujoco.mjtGeom.mjGEOM_MESH:
                s.delete(g)
        for x in list(s.meshes):
            s.delete(x)
        q = np.zeros(4)
        mujoco.mju_mat2Quat(q, np.asarray(turn, float).ravel())
        s.body('link7').add_body(name='tool', pos=[0, 0, FLANGE + length], quat=q)
        self.m = s.compile()
        self.d = mujoco.MjData(self.m)
        self.tool = self.m.body('tool').id
        self.jp, self.jr = np.zeros((3, 7)), np.zeros((3, 7))

    def fk(self, q):
        self.d.qpos[:] = q
        mujoco.mj_kinematics(self.m, self.d)
        mujoco.mj_comPos(self.m, self.d)
        return self.d.xpos[self.tool].copy(), self.d.xmat[self.tool].reshape(3, 3).copy()

    def move(self, q, x, R, rest, spin=False, most=None, damp=0.02, pull=0.03, limit=LIMIT):
        """One step from ``q`` towards the place ``x``, ``R``. ``spin``: the turn about the tool's own direction (the flange's z) is free. ``most``: largest change of a joint."""
        x0, R0 = self.fk(q)
        mujoco.mj_jacBody(self.m, self.d, self.jp, self.jr, self.tool)
        M = R @ R0.T
        w = 0.5 * np.array([M[2, 1] - M[1, 2], M[0, 2] - M[2, 0], M[1, 0] - M[0, 1]])
        n, c = np.linalg.norm(w), (np.trace(M) - 1) / 2
        if n > 1e-9:
            w = w / n * math.atan2(n, c)
        J, e = np.vstack([self.jp, 0.3 * self.jr]), np.concatenate([x - x0, 0.3 * w])
        if spin:                                                       # leave out the part about the tool's axis
            z = self.d.xmat[self.m.body('link7').id].reshape(3, 3)[:, 2]
            P = np.eye(3) - np.outer(z, z)
            J[3:], e[3:] = P @ J[3:], P @ e[3:]
        A = J.T @ np.linalg.inv(J @ J.T + damp ** 2 * np.eye(6))
        dq = A @ e
        dq += (np.eye(7) - A @ J) @ (pull * (rest - q) - 0.3 * q / limit * (np.abs(q) / limit) ** 6)                # its spare freedom: near a posture, away from the joints' ends
        if most is not None:
            dq = dq / max(1.0, float(np.max(np.abs(dq) / most)))
        return np.clip(q + dq, -limit + 0.02, limit - 0.02), float(np.linalg.norm(x - x0)), n
