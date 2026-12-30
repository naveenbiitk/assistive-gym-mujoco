"""A UR30 arm for MuJoCo, from the maker's public numbers: lengths, masses, joint torques and speeds as in ``config/ur30`` of
https://github.com/UniversalRobots/Universal_Robots_ROS2_Description (commit d2d53bb). Its shape here is one of simple rods as thick as the arm, not the maker's drawings.
Written for card #376 (``tools/belt_to_standing``, branch ``card-376-belt-to-standing``), here without that card's hook. Rated for 30 kg at the flange; it has a force sensor there and takes torques from outside (direct torque control). The motors' own inertia is not published: a guess."""
import mujoco
import numpy as np

TOP = np.array([738, 738, 433, 107, 107, 107.])                        # N m
FAST = np.deg2rad([120, 120, 150, 210, 210, 210])                      # rad/s
ROTOR, DRAG = (2.0, 2.0, 1.0, 0.2, 0.2, 0.2), (4, 4, 3, 1, 1, 1)
RATED = 30.0                                                           # kg
JOINTS = ('shoulder_pan', 'shoulder_lift', 'elbow', 'wrist_1', 'wrist_2', 'wrist_3')
SHAPE = {                                                              # rods in each part's own frame: from, to, radius
    'base': [((0, 0, 0.0), (0, 0, 0.09), 0.10)],
    'shoulder': [((0, 0, -0.06), (0, 0, 0.03), 0.10), ((0, 0, 0), (0, -0.12, 0), 0.09)],
    'upper_arm': [((0, 0, 0.19), (0, 0, 0.29), 0.09), ((-0.637, 0, 0.19), (-0.637, 0, 0.29), 0.09), ((0, 0, 0.26), (-0.637, 0, 0.26), 0.07)],
    'forearm': [((0, 0, 0.03), (0, 0, 0.09), 0.078), ((0, 0, 0.043), (-0.5037, 0, 0.043), 0.06), ((-0.5037, 0, 0.02), (-0.5037, 0, 0.09), 0.06)],
    'wrist_1': [((0, 0, -0.03), (0, 0, 0.03), 0.055), ((0, 0, 0), (0, -0.10, 0), 0.05)],
    'wrist_2': [((0, 0, -0.03), (0, 0, 0.03), 0.055), ((0, 0, 0), (0, 0.09, 0), 0.05)],
    'wrist_3': [((0, 0, -0.03), (0, 0, -0.02), 0.045)]}


def rpy(r, p, y):
    out = np.array([1.0, 0, 0, 0])
    for a, axis in ((y, (0, 0, 1)), (p, (0, 1, 0)), (r, (1, 0, 0))):
        q, z = np.zeros(4), np.zeros(4)
        mujoco.mju_axisAngle2Quat(q, np.array(axis, float), a)
        mujoco.mju_mulQuat(z, out, q)
        out = z
    return out


def spec(solid=16):
    s = mujoco.MjSpec()
    h, G = np.pi / 2, mujoco.mjtGeom
    parts = [('base', (0, 0, 0), (0, 0, 0), None, None, None), ('shoulder', (0, 0, 0.2363), (0, 0, 0), 16.343, (-0.0001, -0.0069, -0.06), (0.03351, 0.03374, 0.02100)),
             ('upper_arm', (0, 0, 0), (h, 0, 0), 28.542, (-0.2476, 0, 0.2103), (0.02796, 0.47558, 0.47635)), ('forearm', (-0.637, 0, 0), (0, 0, 0), 7.156, (-0.278, 0, 0.0629), (0.01091, 0.12060, 0.11714)),
             ('wrist_1', (-0.5037, 0, 0.201), (0, 0, 0), 3.054, (0, -0.0353, -0.0048), (0.00609, 0.00245, 0.00579)), ('wrist_2', (0, -0.1593, 0), (h, 0, 0), 3.126, (0, 0.0341, -0.0046), (0.00389, 0.00219, 0.00363)),
             ('wrist_3', (0, 0.1543, 0), (h, np.pi, np.pi), 0.926, (0, 0, -0.0293), (0.00117, 0.00118, 0.00084))]
    b, light, blue = s.worldbody, [0.82, 0.84, 0.86, 1], [0.45, 0.62, 0.75, 1]
    for k, (name, pos, turn, mass, com, inertia) in enumerate(parts):
        b = b.add_body(name=name, pos=pos, quat=rpy(*turn))
        if mass:
            b.explicitinertial, b.mass, b.ipos, b.inertia, b.iquat = True, mass, com, inertia, rpy(h if name in ('shoulder', 'wrist_1') else -h if name == 'wrist_2' else 0, 0, 0)
            r = np.pi if name == 'forearm' else 2 * np.pi
            b.add_joint(name=JOINTS[k - 1], axis=[0, 0, 1], range=np.rad2deg([-r, r]), armature=ROTOR[k - 1], damping=[DRAG[k - 1], 0, 0])
        for n, (a, c, r) in enumerate(SHAPE[name]):
            b.add_geom(name='%s_%d' % (name, n), type=G.mjGEOM_CAPSULE, size=[r, 0, 0], fromto=[*a, *c], mass=0, contype=solid, conaffinity=1, rgba=blue if n != 0 and r < 0.075 and 'arm' not in name else light)
    b.add_site(name='flange', pos=[0, 0, 0], size=[0.004, 0, 0])
    return s


class Arm:
    """One arm by itself: the robot's own picture of it, to choose its place and its posture. ``tool``: the tool's place seen from the flange, ``turn``: its turn (matrix, tool to flange)."""

    def __init__(self, pos, tool, turn):
        s = spec()
        s.body('base').pos = pos
        q = np.zeros(4)
        mujoco.mju_mat2Quat(q, np.asarray(turn, float).ravel())
        s.body('wrist_3').add_body(name='tool', pos=tool, quat=q)
        self.m = m = s.compile()
        self.d = mujoco.MjData(m)
        self.tool = m.body('tool').id
        self.lo, self.hi = m.jnt_range.T
        self.rods = np.array([g for g in range(m.ngeom) if m.geom_bodyid[g] >= m.body('shoulder').id])
        self.Jp, self.Jr = np.zeros((3, 6)), np.zeros((3, 6))

    def set(self, q):
        self.d.qpos[:] = q
        mujoco.mj_kinematics(self.m, self.d)
        mujoco.mj_comPos(self.m, self.d)

    def jac(self):
        mujoco.mj_jacBody(self.m, self.d, self.Jp, self.Jr, self.tool)
        return np.vstack([self.Jp, self.Jr])

    def solve(self, q, pos, R, tries=60, tol=1e-4, damp=1e-4):
        """Joint angles that bring the tool to a place and turn, the nearest to ``q``; and what is missing."""
        d, q, e = self.d, np.array(q, float), np.zeros(6)
        for _ in range(tries):
            self.set(q)
            e[:3] = pos - d.xpos[self.tool]
            M, a = R @ d.xmat[self.tool].reshape(3, 3).T, np.zeros(4)
            mujoco.mju_mat2Quat(a, M.ravel())
            mujoco.mju_quat2Vel(e[3:], a, 1.0)
            if np.abs(e).max() < tol:
                break
            J = self.jac()
            q = np.clip(q + np.clip(J.T @ np.linalg.solve(J @ J.T + damp * np.eye(6), e), -0.3, 0.3), self.lo + 0.02, self.hi - 0.02)
        return q, float(np.abs(e).max())

    def spread(self):
        """How well it can move in every direction where it is now (0: stuck in one direction)."""
        J = self.jac()
        return float(np.linalg.svd(np.vstack([J[:3], 0.3 * J[3:]]), compute_uv=False)[-1])

    def capsules(self):
        """Its rods now: (points a, points b, radii)."""
        m, d, g = self.m, self.d, self.rods
        c, z, h = d.geom_xpos[g], d.geom_xmat[g].reshape(-1, 3, 3)[:, :, 2], m.geom_size[g, 1:2]
        return c - h * z, c + h * z, m.geom_size[g, 0]

    def load(self, q, f):
        """Share of each joint's torque it takes to hold itself while the tool is pulled with ``f`` (N)."""
        self.set(q)
        self.d.qvel[:] = 0
        mujoco.mj_forward(self.m, self.d)
        return (self.d.qfrc_bias - self.jac()[:3].T @ f) / TOP


def between(P, Q):
    """Least distance between two sets of capsules (a, b, r)."""
    a, b, r = P
    c, e, s = Q
    u, v = (b - a)[:, None], (e - c)[None]
    w = a[:, None] - c[None]
    A, B, C, D, E = (u * u).sum(-1) + 1e-12, (u * v).sum(-1), (v * v).sum(-1) + 1e-12, (u * w).sum(-1), (v * w).sum(-1)
    best = np.inf
    t0 = np.clip(np.where(A * C - B * B > 1e-9, (B * E - C * D) / np.maximum(A * C - B * B, 1e-9), 0), 0, 1)
    for x in (t0, np.zeros_like(t0), np.ones_like(t0)):
        y = np.clip((B * x + E) / C, 0, 1)
        x = np.clip((B * y - D) / A, 0, 1)
        gap = np.linalg.norm(w + x[..., None] * u - y[..., None] * v, axis=-1) - r[:, None] - s[None]
        best = np.minimum(best, gap)
    return best
