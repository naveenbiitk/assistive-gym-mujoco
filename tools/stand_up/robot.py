"""Two strong arms on a U-shaped wheeled frame that stands round the chair, one arm for each side handle of the belt.

Arms: KUKA LBR iiwa 14 (MuJoCo Menagerie). It has a torque sensor in every joint, so it feels how hard it pulls without a sensor in the hand, and it is the
strongest arm there that was made to work next to people: 14 kg each. Joint limits, speeds and torques are the maker's.
Gripper: a snap hook on a swivel, like a climber's. It closes when it touches the handle, cannot slip off or squeeze, and only ever pulls: the handle can turn in it.
Frame: like that of a patient lift, open towards the chair and low in front, brakes on.

For each person the robot works out beforehand how to hold its arms along the way up (``plan``): least load on the joints, away from the body. The pull itself is
``help.py``'s, put on the joints as torques.
"""
import os

import mujoco
import numpy as np
from scipy.optimize import least_squares

from assistive_mujoco.envs.human_creation import PREFIX

from scene import EVERY, POINT

ARM = os.environ.get('STAND_UP_ARM', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'mujoco_menagerie', 'kuka_iiwa_14'))
TOP = np.array([320, 320, 176, 176, 110, 40, 40.])                     # N m, maker's data
FAST = np.deg2rad([85, 85, 100, 75, 130, 135, 135])                    # rad/s
BASE = np.array([0.66, -0.22, 0.42])                                   # the left arm's foot; the right one's is its mirror image
HOOK = 0.10                                                            # from the flange to the middle of the hook, m
MIRROR = np.array([-1, 1, -1, 1, -1, 1, -1.])
SIDE = ('right', 'left')


def arm_spec():
    s = mujoco.MjSpec.from_file(os.path.join(ARM, 'iiwa14.xml'))
    s.meshdir = os.path.join(ARM, 'assets')
    for m in s.meshes:
        m.file = os.path.join(ARM, 'assets', os.path.basename(m.file))
    s.meshdir = ''
    for a in list(s.actuators):
        s.delete(a)
    for k in list(s.keys):
        s.delete(k)
    for j, (rotor, drag) in enumerate(zip((0.2, 0.2, 0.15, 0.15, 0.1, 0.05, 0.05), (2, 2, 1.5, 1.5, 1, 0.5, 0.5))):      # the motors' own inertia and drag, seen through the gears: guesses, the model has none
        s.joint('joint%d' % (j + 1)).armature = rotor
        s.joint('joint%d' % (j + 1)).damping = [drag, 0, 0]
    G, b = mujoco.mjtGeom, s.body('link7')
    kw = dict(contype=16, conaffinity=1, rgba=[0.25, 0.27, 0.30, 1])
    b.add_geom(name='swivel', type=G.mjGEOM_CAPSULE, size=[0.018, 0, 0], fromto=[0, 0, 0.045, 0, 0, 0.045 + HOOK - 0.045], mass=0.35, **kw)
    for n, (a, c) in enumerate((((-0.022, -0.04), (0.022, -0.04)), ((0.022, -0.04), (0.022, 0.018)), ((0.022, 0.018), (-0.022, 0.018)), ((-0.022, 0.018), (-0.022, -0.04)))):
        b.add_geom(name='hook%d' % n, type=G.mjGEOM_CAPSULE, size=[0.005, 0, 0], fromto=[a[0], 0, 0.045 + HOOK + a[1], c[0], 0, 0.045 + HOOK + c[1]], mass=0.03, contype=0, conaffinity=0, rgba=[0.85, 0.65, 0.15, 1])
    b.add_site(name='grip', pos=[0, 0, 0.045 + HOOK], size=[0.004, 0, 0])
    for g in s.geoms:
        if g.contype and not g.name.startswith('swivel'):              # solid for the person, the chair and the belt, not for its own arm
            g.contype, g.conaffinity = 16, 1
    return s


class Alone:
    """One arm by itself: the robot's picture of it. Planning is done with the left one; the right one's plan is the mirror image."""

    def __init__(self, side=1, base=BASE):
        s = arm_spec()
        s.body('base').pos = np.asarray(base) * [side, 1, 1]
        s.body('base').quat = [0, 0, 0, 1] if side == 1 else [1, 0, 0, 0]      # both look to the person's middle
        self.m = m = s.compile()
        self.d = mujoco.MjData(m)
        self.site = m.site('grip').id
        self.lo, self.hi = m.jnt_range.T
        self.balls = np.array([g for g in range(m.ngeom) if m.geom_contype[g] and m.geom_type[g] == 2 and m.geom_bodyid[g] > m.body('link1').id])
        self.r = m.geom_size[self.balls, 0]

    def at(self, q):
        self.d.qpos[:] = q
        mujoco.mj_kinematics(self.m, self.d)
        mujoco.mj_comPos(self.m, self.d)
        return self.d.site_xpos[self.site].copy()

    def load(self, q, f):
        """Share of each joint's torque it takes to hold itself and pull with ``f``."""
        self.at(q)
        self.d.qvel[:] = 0
        mujoco.mj_forward(self.m, self.d)
        J = np.zeros((3, 7))
        mujoco.mj_jacSite(self.m, self.d, J, None, self.site)
        return (self.d.qfrc_bias + J.T @ f) / TOP

    def room(self, body):
        """Least distance of the arm to the body's capsules (points a, b, radius)."""
        a, b, r = body
        p = self.d.geom_xpos[self.balls][:, None]
        ab = b - a
        t = np.clip(((p - a) * ab).sum(-1) / np.maximum((ab * ab).sum(-1), 1e-9), 0, 1)
        return np.linalg.norm(p - a - t[..., None] * ab, axis=-1) - r - self.r[:, None]


def plan(way, bodies, pull, tries=24, seed=0, base=BASE):
    """Joint angles of the left arm for every point of ``way``; ``bodies``: the person's capsules there; ``pull``: N upward on one hook. Also the largest load and the least room."""
    arm, rng, best = Alone(1, base), np.random.default_rng(seed), None
    mid = (arm.lo + arm.hi) / 2
    half = (arm.hi - arm.lo) / 2

    def cost(q, k, before):
        miss = arm.at(q) - way[k]
        load = arm.load(q, np.array([0, 0, pull[k]]))
        near = np.minimum(arm.room(bodies[k]).min(axis=1) - 0.05, 0)
        r = [miss * 60, load * 1.2, np.maximum(np.abs(load) - 0.7, 0) * 6, near * 25, np.maximum(np.abs(q - mid) / half - 0.9, 0) * 20]
        if before is not None:
            r.append((q - before) * 0.25)
        return np.concatenate(r)

    def follow(q, first, order, keep):
        for k in order:
            s = least_squares(cost, q, args=(k, q if first else None), bounds=(arm.lo + 0.02, arm.hi - 0.02), max_nfev=25)
            q, first = s.x, True
            keep[k] = (q, 2 * s.cost)
    start = []
    k0 = len(way) // 2
    for _ in range(tries):
        q = rng.uniform(arm.lo * 0.7, arm.hi * 0.7)
        s = least_squares(cost, q, args=(k0, None), bounds=(arm.lo + 0.02, arm.hi - 0.02), max_nfev=40)
        start.append((s.cost, s.x))
    start.sort(key=lambda x: x[0])
    for c, q in start[:4]:
        keep = {}
        follow(q, True, range(k0, len(way)), keep)
        follow(keep[k0][0], True, range(k0 - 1, -1, -1), keep)
        Q = np.array([keep[k][0] for k in range(len(way))])
        total = sum(keep[k][1] for k in keep) + 4 * (np.diff(Q, axis=0) ** 2).sum()
        if best is None or total < best[0]:
            best = (total, Q)
    Q = best[1]
    load = max(np.abs(arm.load(q, np.array([0, 0, pull[k]]))).max() for k, q in enumerate(Q))
    miss = max(np.linalg.norm(arm.at(q) - way[k]) for k, q in enumerate(Q))
    room = min((arm.at(q), arm.room(bodies[k]).min())[1] for k, q in enumerate(Q))
    return Q, float(load), float(room), float(miss)


def capsules(m, d, flip):
    """The person's parts as capsules, mirrored when it is for the other side."""
    a, b, r = [], [], []
    for g in range(m.ngeom):
        n = m.geom(g).name
        if not n.startswith(PREFIX) or not m.geom_contype[g] or 'sole' in n:
            continue
        c, z = d.geom_xpos[g], d.geom_xmat[g].reshape(3, 3)[:, 2]
        if m.geom_type[g] == mujoco.mjtGeom.mjGEOM_CAPSULE:
            h, k = m.geom_size[g][1], m.geom_size[g][0]
        elif m.geom_type[g] == mujoco.mjtGeom.mjGEOM_SPHERE:
            h, k = 0.0, m.geom_size[g][0]
        else:
            h, k = 0.0, m.geom_rbound[g] * 0.8
        a.append(c - h * z)
        b.append(c + h * z)
        r.append(k)
    a, b = np.array(a), np.array(b)
    if flip:
        a[:, 0], b[:, 0] = -a[:, 0], -b[:, 0]
    return a, b, np.array(r)


# ----------------------------------------------------------------- in the scene
class Robot:
    reach = 0.045 + HOOK

    def __init__(self, scene_class, who, more=None):
        """``who``: what the robot knows of the person: size, weight, chair, where the feet are. It imagines somebody of that size who gets up alone, and plans its arms along that."""
        more = more or {}
        self.more, keep = more, more.get('keep')                       # ``keep``: a file for the plan, to save time when the same person comes again
        if keep and os.path.exists(keep):
            z = np.load(keep)
            self.way, self.Q, self.up, self.base, (self.load, self.room, self.miss) = z['way'], z['Q'], z['up'], z['base'], z['n']
            return self.ready()
        seen = {k: who[k] for k in ('gender', 'height', 'thickness', 'seat', 'tuck', 'forward')}
        for lean, quick in ((0.65, 1.1), (0.55, 1.3), (0.75, 1.3), (0.65, 1.6)):
            s = scene_class(dict(seen, lean=lean, quick=quick, wait=0.0, strength=(1.5, 1.5), patience=9.0, grip=0.45))
            way, bodies, share = [], [], []

            def watch(s):
                if s.k % (5 * EVERY) == 0:
                    way.append(s.point(3))                             # noqa: B023
                    bodies.append(capsules(s.m, s.d, False))           # noqa: B023
                    share.append(s.wish.share())                       # noqa: B023
            s.step(5.5, None, watch)
            if min(share[-20:]) > 0.9:                                 # the imagined person really stands
                break
        share, end = np.array(share), len(share) - 1
        k = [0] + [int(np.argmax(share >= x)) or end for x in (0.03, 0.15, 0.3, 0.45, 0.6, 0.75, 0.9)] + [end]
        self.way = np.array([way[i] for i in k])
        for seed, dy in enumerate((0, -0.08, 0.08, 0, -0.16)):         # not happy with what it found: the frame rolls a little further and it looks again
            base = BASE + [0, dy, 0]
            Q, load, room, miss = plan(self.way, [bodies[i] for i in k], np.full(len(k), 0.25 * s.will.weight), tries=more.get('tries', 12), seed=seed, base=base)
            bad = max(load - 0.7, 0) + 10 * max(0.03 - room, 0) + 100 * max(miss - 0.003, 0) + 0.3 * max(np.abs(np.diff(Q, axis=0)).max() - 0.8, 0)
            if seed == 0 or bad < best:                                # noqa: F821
                best, self.Q, self.load, self.room, self.miss, self.base = bad, Q, load, room, miss, base
            if best == 0:
                break
        self.up = np.maximum.accumulate(self.way[:, 2] - self.way[0, 2])
        self.up += np.arange(len(k)) * 1e-6
        if keep:
            np.savez(keep, way=self.way, Q=self.Q, up=self.up, base=self.base, n=[self.load, self.room, self.miss])
        self.ready()

    def ready(self):
        self.arm, self.plans = [Alone(-1, self.base), Alone(1, self.base)], [self.Q * MIRROR, self.Q]
        self.hooked, self.most, self.fast, self.goal = False, np.zeros((2, 7)), 0.0, None

    def add(self, s, who):
        """Frame and arms into the scene."""
        G = mujoco.mjtGeom
        steel, kw = [0.86, 0.87, 0.89, 1], dict(contype=16, conaffinity=1)
        f = s.worldbody.add_body(name='frame')
        x, y, z = self.base
        for side in (-1, 1):
            f.add_geom(type=G.mjGEOM_BOX, size=[0.055, 0.50, 0.03], pos=[side * x, y - 0.18, 0.07], rgba=steel, **kw)
            f.add_geom(type=G.mjGEOM_BOX, size=[0.075, 0.09, (z - 0.10) / 2], pos=[side * x, y, 0.10 + (z - 0.10) / 2], rgba=[0.25, 0.42, 0.55, 1], **kw)
            for dy in (0.30, -0.64):
                f.add_geom(type=G.mjGEOM_CYLINDER, size=[0.04, 0.02, 0], pos=[side * x, y + dy, 0.04], quat=[0.7071, 0, 0.7071, 0], rgba=[0.15, 0.15, 0.16, 1], contype=0, conaffinity=0)
        f.add_geom(type=G.mjGEOM_BOX, size=[x, 0.045, 0.03], pos=[0, y - 0.66, 0.07], rgba=steel, **kw)
        for name, side, quat in (('right', -1, [1, 0, 0, 0]), ('left', 1, [0, 0, 0, 1])):
            a = arm_spec()
            fr = s.worldbody.add_frame(pos=[side * x, y, z], quat=quat)
            s.attach(a, prefix=name + '_arm/', frame=fr)

    def bind(self, s):
        """Finds itself in the scene; arms beside the handles, hooks open."""
        m, self.s = s.m, s
        self.q = np.array([[m.jnt_qposadr[m.joint('%s_arm/joint%d' % (k, i)).id] for i in range(1, 8)] for k in SIDE])
        self.v = np.array([[m.jnt_dofadr[m.joint('%s_arm/joint%d' % (k, i)).id] for i in range(1, 8)] for k in SIDE])
        self.eq = np.array([m.equality('hooked_' + k).id for k in SIDE])
        m.eq_data[self.eq, :6] = [0, 0, self.reach, *POINT]             # the compiler had put its own numbers there
        m.eq_solref[self.eq] = [0.01, 1]
        self.mine = np.array([m.geom(g).name.startswith(('right_arm/', 'left_arm/')) or m.body(m.geom_bodyid[g]).name == 'frame' for g in range(m.ngeom)] + [False])
        self.away = np.array([0.14, 0.0, 0.05])
        a, q = self.arm[1], self.Q[0].copy()
        for u in np.linspace(0.2, 1, 5):
            q = least_squares(lambda x: np.r_[(a.at(x) - self.way[0] - u * self.away) * 60, (x - q) * 0.3], q, bounds=(a.lo + 0.02, a.hi - 0.02), max_nfev=30).x      # noqa: B023
        self.q_out = q
        s.d.qpos[self.q[1]], s.d.qpos[self.q[0]] = q, MIRROR * q
        self.goal = self.tips()[0]

    def tips(self):
        """Where the hooks are and how fast they move, from the joints' angles and speeds; right, left."""
        d, p, v = self.s.d, [], []
        for k in range(2):
            a, J = self.arm[k], np.zeros((3, 7))
            p.append(a.at(d.qpos[self.q[k]]))
            mujoco.mj_jacSite(a.m, a.d, J, None, a.site)
            v.append(J @ d.qvel[self.v[k]])
        return np.array(p), np.array(v)

    def hook(self, s):
        """Reaches for the two handles and closes the hooks on them."""
        t, go = 0.0, self.goal.copy()
        while not self.hooked and t < 6.0:
            for k, n in enumerate((0, 3)):
                p = s.point(n)
                step = p - go[k]
                far = np.linalg.norm(step)
                go[k] += step * min(1, (0.10 if far > 0.03 else 0.03) * 0.01 / max(far, 1e-9))
            self.goal = go.copy()
            s.step(0.01)
            t += 0.01
            gap = [np.linalg.norm(s.d.site_xpos[s.m.site(SIDE[k] + '_arm/grip').id] - s.point(n)) for k, n in enumerate((0, 3))]
            if max(gap) < 0.008:
                s.d.eq_active[self.eq] = True
                self.hooked, self.goal = True, None
        return self.hooked

    def act(self, s):
        """Joint torques: hold the arms' own weight, pull at the hooks, and keep to the planned posture with what is left."""
        d = s.d
        for k in range(2):
            a, q, v, Q = self.arm[k], d.qpos[self.q[k]], d.qvel[self.v[k]], self.plans[k]
            a.d.qpos[:], a.d.qvel[:] = q, v
            mujoco.mj_forward(a.m, a.d)
            J, M = np.zeros((3, 7)), np.zeros((7, 7))
            mujoco.mj_jacSite(a.m, a.d, J, None, a.site)
            mujoco.mj_fullM(a.m, a.d, M)
            Mi = np.linalg.inv(M)
            L = np.linalg.inv(J @ Mi @ J.T + 5e-3 * np.eye(3))      # a little soft, so that a stretched arm stays calm
            x = a.d.site_xpos[a.site]
            if self.goal is not None:
                f = L @ (400 * (self.goal[k] - x) - 40 * (J @ v))
            else:
                f = s.pull[(0, 3)[k]]
            up = np.clip(x[2] - self.way[0, 2], 0, self.up[-1])
            want = np.array([np.interp(up, self.up, Q[:, j]) for j in range(7)]) if self.hooked else Q[0]
            N = np.eye(7) - J.T @ (L @ J @ Mi)
            keep = np.clip(N @ (M @ (50 * np.clip(want - q, -0.3, 0.3) - 14 * v)), -0.3 * TOP, 0.3 * TOP)
            tau = a.d.qfrc_bias - a.d.qfrc_passive + J.T @ f + keep
            tau -= 30 * np.sign(v) * np.maximum(np.abs(v) - 0.9 * FAST, 0)
            tau = np.clip(tau, -TOP, TOP)
            self.most[k] = np.maximum(self.most[k], np.abs(tau) / TOP)
            self.fast = max(self.fast, float((np.abs(v) / FAST).max()))
            d.qfrc_applied[self.v[k]] = tau

    def touch(self, s):
        """N between the robot and the person, and between the robot and the chair."""
        d, f, n = s.d, np.zeros(6), s.d.ncon
        g, on, chair = d.contact.geom[:n], 0.0, 0.0
        for i in np.flatnonzero(self.mine[g].any(axis=1)):
            mujoco.mj_contactForce(s.m, d, i, f)
            if s.human[g[i]].any():
                on += f[0]
            elif s.chair[g[i]].any():
                chair += f[0]
        return on, chair

    def pulling(self, s):
        """What the hooks really pull with, N: right and left, x, y, z."""
        d = s.d
        f = np.array([d.efc_force[:d.nefc][(d.efc_type[:d.nefc] == 0) & (d.efc_id[:d.nefc] == e)] for e in self.eq])
        return f if f.shape == (2, 3) else np.zeros((2, 3))

    def steady(self, s):
        """How far inside its wheels the frame's weight stays while it pulls, m (below 0 it would tip). Frame 90 kg, arms 2 x 30 kg."""
        x, y, z = self.base
        F, P = -s.pull[[0, 3]], self.tips()[0]                         # what the person does to the hooks
        W = 9.81 * 150
        down = W - F[:, 2].sum()
        turn_x = (P[:, 0] * -F[:, 2] + F[:, 0] * P[:, 2]).sum()        # about the floor
        turn_y = W * (y - 0.17) + (P[:, 1] * -F[:, 2] + F[:, 1] * P[:, 2]).sum()
        px, py = turn_x / down, turn_y / down
        return float(min(x - abs(px), y + 0.30 - py, py - (y - 0.64)))
