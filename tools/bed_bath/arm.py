"""The KUKA LBR iiwa 14 R820: its model, and how to find joint angles for a place of its tool (card #362)."""
import math
import os

import mujoco
import numpy as np

XML = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'kuka_iiwa_14', 'iiwa14.xml')
FLANGE = 0.045                                                         # m, from the last joint's frame to the flange
TORQUE = np.array([320, 320, 176, 176, 110, 40, 40.0])                 # Nm, the limits in KUKA's data sheet
FASTEST = np.radians([85, 85, 100, 75, 130, 135, 135.0])               # rad/s, the same
CONE = (0.5, 0.8)                                                      # rad: a round cuff may be tilted this far
THICK = 0.028                                                          # m, the handle's radius
LIMIT = np.radians([170, 120, 170, 120, 170, 120, 175.0])


def load():
    s = mujoco.MjSpec.from_file(XML)
    for k in list(s.keys):
        s.delete(k)
    for a in list(s.actuators):
        s.delete(a)
    return s


class Kinematics:
    """The arm alone, its base at the origin, with a tool ``length`` metres in front of the flange, turned by ``turn`` (a rotation matrix from tool to flange).
    ``handle``: places along the tool's handle, m from the flange, that must not touch anything either."""
    def __init__(self, length, turn=np.eye(3), handle=(), thick=THICK):
        s = load()
        for g in list(s.geoms):
            if g.type == mujoco.mjtGeom.mjGEOM_MESH:
                s.delete(g)
        for x in list(s.meshes):
            s.delete(x)
        for z in handle:
            s.body('link7').add_geom(type=mujoco.mjtGeom.mjGEOM_SPHERE, pos=[0, 0, FLANGE + z], size=[thick, 0, 0])
        q = np.zeros(4)
        mujoco.mju_mat2Quat(q, np.asarray(turn, float).ravel())
        s.body('link7').add_body(name='tool', pos=[0, 0, FLANGE + length], quat=q)
        self.m = s.compile()
        self.d = mujoco.MjData(self.m)
        self.tool, self.last, self.turn = self.m.body('tool').id, self.m.body('link7').id, np.asarray(turn, float)
        self.jp, self.jr = np.zeros((3, 7)), np.zeros((3, 7))

    def fk(self, q):
        self.d.qpos[:] = q
        mujoco.mj_kinematics(self.m, self.d)
        mujoco.mj_comPos(self.m, self.d)
        return self.d.xpos[self.tool].copy(), self.d.xmat[self.tool].reshape(3, 3).copy()

    def spare(self, q):
        """The motion of the joints that swings the elbow and leaves the tool where it is."""
        self.fk(q)
        mujoco.mj_jacBody(self.m, self.d, self.jp, self.jr, self.tool)
        return np.linalg.svd(np.vstack([self.jp, self.jr]))[2][-1]

    def move(self, q, x, R, rest, spin=False, most=None, damp=0.02, share=1.0, limit=LIMIT, pull=0.03):
        """One step from ``q`` towards the place ``x``, ``R``. ``spin``: the tool is a round cuff: its turn about its own direction (the flange's z) is free, and that direction may be off by ``CONE``. ``most``: largest change of a joint; ``share``: how much of the slow drift to a good posture."""
        x0, R0 = self.fk(q)
        mujoco.mj_jacBody(self.m, self.d, self.jp, self.jr, self.tool)
        M = R @ R0.T
        w = 0.5 * np.array([M[2, 1] - M[1, 2], M[0, 2] - M[2, 0], M[1, 0] - M[0, 1]])
        n, c = np.linalg.norm(w), (np.trace(M) - 1) / 2
        if n > 1e-9:
            w = w / n * math.atan2(n, c)
        J, e = np.vstack([self.jp, 0.3 * self.jr]), np.concatenate([x - x0, 0.3 * w])
        if spin:                                                       # leave out the part about the tool's axis
            z = self.d.xmat[self.last].reshape(3, 3)[:, 2]
            n = math.acos(np.clip(z @ (R @ self.turn.T)[:, 2], -1, 1))
            g = np.clip((n - CONE[0]) / (CONE[1] - CONE[0]), 0, 1)       # and the direction itself only matters when it is far off
            P = g * (np.eye(3) - np.outer(z, z))
            J[3:], e[3:], n = P @ J[3:], P @ e[3:], max(0.0, n - CONE[1])
        lo, hi, free, stop = -limit + 0.02 - q, limit - 0.02 - q, np.ones(7, bool), np.zeros(7)
        for _ in range(3):                                             # a joint that is at its end stays there, and the others do its part
            F = J * free
            A = F.T @ np.linalg.inv(F @ F.T + damp ** 2 * np.eye(6))
            dq = A @ (e - J @ stop) + stop
            spare = share * ((np.eye(7) - A @ F) @ (free * (pull * (rest - q) - 0.3 * q / limit * (np.abs(q) / limit) ** 6)))                       # its spare freedom: near a posture, away from the joints' ends
            if most is not None:                                       # the tool comes first: the spare motion only gets the speed that is left
                dq = dq / max(1.0, float(np.max(np.abs(dq) / most)))
                spare = spare * min(1.0, float(np.min((most - np.abs(dq) + 1e-9) / np.maximum(np.abs(spare), 1e-9))))
            dq = dq + spare
            out = free & ((dq < lo) | (dq > hi))
            if not out.any() or free.sum() - out.sum() < 5:
                break
            free, stop = free & ~out, np.where(out, np.clip(dq, lo, hi), stop)
        return np.clip(q + dq, -limit + 0.02, limit - 0.02), float(np.linalg.norm(x - x0)), n
