"""Two KUKA LBR iiwa 14 arms take the place of the ideal hands (card #369).

The first arm carries the slim hand straight on its flange, the second one the sleeve's clamp on a stem. Same script as in hands.py. What is real now: the arms' reach, joint
ranges, weight of the tools and motor torques; the push at the person's hand comes from the seven joints' torques, not out of the air; and no link may touch the person,
the chair or the other arm.

Why this arm: holding a limp arm takes 25 to 60 N half a metre in front of the flange, which is more than the wrist of a Franka Panda or a Sawyer can turn against
(12 and 9 Nm); this one's wrist has 40 Nm. And it feels the torque in every joint, so it can hold like a spring and give way.
"""
import os

import mujoco
import numpy as np

from tools.limp_arm import slim
from tools.limp_arm.hands import Hands, capped, turn_between
from tools.limp_arm.scene import STEP, TOOL_BIT, quat

XML = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'iiwa14', 'iiwa14.xml')
FLANGE, ROTOR = 0.045, 0.05                                            # m, from the last joint's frame to the flange; kg m2, each joint's motor
TORQUE = np.array([320, 320, 176, 176, 110, 40, 40.0])                 # Nm, KUKA's data sheet
FASTEST = np.radians([85, 85, 100, 75, 130, 135, 135.0])               # rad/s, the same
LIMIT = np.radians([170, 120, 170, 120, 170, 120, 175.0])
ARMS = dict(base_a=(0.60, -0.93, 0.28), rest_a=(-0.79, 0.0, -1.05, -2.81, -1.42, -0.35, 0.0), track_a=(0.48, 0.09, 1.30),    # m, rad: where they stand (at first), the posture they like, and
            base_b=(0.85, -0.08, 0.79), rest_b=(0.29, 0.60, -0.15, -1.52, -0.07, 0.76, 0.42), track_b=(0.53, -0.45, 0.50),     # their tracks: this far beside the wrist, from, to (place.py)
            long=0.38,                                                 # m: the slim hand's tube; shorter than the ideal hands', for the wrist's sake
            stem=0.33, lean=(0.79, -0.30),                             # m; the stem's way from the clamp: this much out and forward for one up
            damp_a=130.0, turn_a=6.0, spring_b=2000.0, damp_b=160.0, most_b=40.0, twist_b=60.0, turn_b=6.0, wrist_b=8.0,         # N s/m, Nm s/rad, N/m, N, Nm/rad, Nm
            near=0.06, off=400.0, spare=20.0, slow=1.5,                # m, N/m: links are pushed away from what is nearer than this; Nm/rad, Nm s/rad: the spare joint
            last=0.015, stiff=5000.0)                                     # m, N/m: nearer than this the whole arm gives way, not only its spare joint
MARGIN = 0.07


def load():
    s = mujoco.MjSpec.from_file(XML)
    for k in list(s.keys):
        s.delete(k)
    for a in list(s.actuators):
        s.delete(a)
    return s


def stem_way(lean):
    """The stem's direction from the clamp, in the clamp's frame (x across the limb, y along it, z up)."""
    v = np.array([lean[0], lean[1], 1.0])
    return v / np.linalg.norm(v)


class Robot:
    """One arm on a pedestal, driven by its joints' torques."""

    def __init__(self, name, base, rest, bit, others, track, along):
        self.name, self.base, self.rest, self.bit, self.others, self.track = name, np.array(base, float), np.array(rest, float), bit, others, track
        self.along = along                                             # 0: its track runs from side to side, 1: from front to back
        yaw = np.arctan2(-0.35 - base[1], 0.2 - base[0])
        self.B = np.array([[np.cos(yaw), -np.sin(yaw), 0], [np.sin(yaw), np.cos(yaw), 0], [0, 0, 1]])

    def build(self, s, pos, turn):
        """Adds the arm; returns the body of its tool, whose origin is ``pos`` in the flange's frame and which is turned by ``turn``."""
        x, y, z = self.base
        cart = s.worldbody.add_body(name=self.name + '_cart', pos=[x, y, 0], gravcomp=1.0)
        cart.add_geom(name=self.name + '_stand', type=mujoco.mjtGeom.mjGEOM_CYLINDER, pos=[0, 0, z / 2], size=[0.10, z / 2, 0], mass=40, rgba=[0.75, 0.77, 0.80, 1], contype=0, conaffinity=0)
        (off, lo, hi), k, way = self.track, self.along, np.eye(3)[self.along]                        # it stands on a track and can roll along it
        middle, half = np.array([x, y, 0.02]), np.array([0.08, 0.08, 0.02])
        middle[k], half[k] = 0.5 * (lo + hi), 0.5 * (hi - lo) + 0.15
        s.worldbody.add_geom(name=self.name + '_track', type=mujoco.mjtGeom.mjGEOM_BOX, pos=middle, size=half, rgba=[0.45, 0.47, 0.50, 1], contype=0, conaffinity=0)
        q = cart.add_joint(name=self.name + '_track', type=mujoco.mjtJoint.mjJNT_SLIDE, axis=way, range=[lo - self.base[k], hi - self.base[k]])
        q.damping = [50, 0, 0]
        a = s.add_actuator(name=self.name + '_track', trntype=mujoco.mjtTrn.mjTRN_JOINT, target=q.name)
        a.set_to_position(kp=4e4, kv=4e3)
        child = load()
        for b in child.bodies:
            b.gravcomp = 1.0                                           # its own controller carries its own weight
        for g in child.geoms:
            if g.type != mujoco.mjtGeom.mjGEOM_MESH:
                g.contype, g.conaffinity, g.rgba = self.bit | TOOL_BIT, self.others, [0, 0, 0, 0]
                g.gap = MARGIN                                         # seen from this near on, but no force before they touch
        for i in range(7):
            j = child.joint('joint%d' % (i + 1))
            j.armature = ROTOR
            a = child.add_actuator(name='joint%d' % (i + 1), trntype=mujoco.mjtTrn.mjTRN_JOINT, target=j.name)
            a.forcelimited, a.forcerange = True, [-TORQUE[i], TORQUE[i]]
        s.attach(child, prefix=self.name + '/', frame=cart.add_frame(pos=[0, 0, z], quat=quat(self.B)))
        return s.body(self.name + '/link7').add_body(name=self.name + '_tool', pos=[*np.array(pos) + [0, 0, FLANGE]], quat=quat(turn), gravcomp=1.0)

    def bind(self, m):
        j = [m.joint('%s/joint%d' % (self.name, i + 1)) for i in range(7)]
        self.adr, self.dof = np.array([x.qposadr[0] for x in j]), np.array([x.dofadr[0] for x in j])
        self.act = np.array([m.actuator('%s/joint%d' % (self.name, i + 1)).id for i in range(7)])
        self.tool = m.body(self.name + '_tool').id
        self.links = np.array([m.body(m.geom_bodyid[g]).name.startswith(self.name + '/') and bool(m.geom_contype[g]) for g in range(m.ngeom)] + [False])
        self.jp, self.jr, self.jk = np.zeros((3, m.nv)), np.zeros((3, m.nv)), np.zeros((3, m.nv))
        self.tried, self.fast, self.room = np.zeros(7), np.zeros(7), 9.0
        self.cadr, self.cact = int(m.joint(self.name + '_track').qposadr[0]), m.actuator(self.name + '_track').id

    def stand(self, x):
        """Where on its track it should stand (from ``base``) when its wrist is to be at ``x``."""
        off, lo, hi = self.track
        return float(np.clip(x[self.along] + off, lo, hi) - self.base[self.along])

    def roll(self, d, x, most):
        """It rolls there, slowly."""
        d.ctrl[self.cact] += float(np.clip(self.stand(x) - d.ctrl[self.cact], -most, most))

    def jacobian(self, m, d, at=None):
        mujoco.mj_jac(m, d, self.jp, self.jr, d.xpos[self.tool] if at is None else at, self.tool)
        return np.vstack([self.jp[:, self.dof], self.jr[:, self.dof]])

    def clear(self, m, d, near, wrong=np.zeros(3), last=0.0):
        """The joint-space direction (1/m as a spring's stretch, summed) that takes the links away from whatever is nearer than ``near``; keeps the least room.
        ``wrong``: the person is taken to be this far from where they are. ``self.flee``: the same for what is nearer than ``last``."""
        g, out, least, self.flee = d.contact.geom[:d.ncon], np.zeros(7), 9.0, np.zeros(7)
        mine = self.links[g]
        for i in np.flatnonzero(mine[:, 0] ^ mine[:, 1]):
            c = d.contact[i]
            k = 0 if mine[i, 0] else 1
            away = -c.frame[:3] if k == 0 else np.array(c.frame[:3])   # the normal points from the first geom to the second
            least = min(least, float(c.dist))
            gap = float(c.dist) - float(away @ wrong)
            if gap < near:
                mujoco.mj_jac(m, d, self.jk, None, c.pos, int(m.geom_bodyid[g[i, k]]))
                out += (near - gap) * (away @ self.jk[:, self.dof])
                self.flee += max(0.0, last - gap) * (away @ self.jk[:, self.dof])
        self.room = least
        return out

    def spare(self, J, dq):
        """The part of ``dq`` that leaves the tool where it is."""
        A = J @ J.T + 1e-4 * np.eye(6)
        return dq - J.T @ np.linalg.solve(A, J @ dq)

    def wishes(self, q, away):
        """What the spare joint would like: a posture, distance from the joints' ends, and room."""
        return 0.25 * (self.rest - q) - 2.0 * q / LIMIT * (np.abs(q) / LIMIT) ** 8 + away

    def follow(self, m, d, x, R, away, share=0.5, most=0.12):
        """Only for thinking: one step of the joints, without forces, towards the tool's place ``x``, ``R``. Returns what is missing (m, rad)."""
        J = self.jacobian(m, d)
        e = np.concatenate([x - d.xpos[self.tool], turn_between(d.xmat[self.tool].reshape(3, 3), R)])
        W = np.array([1, 1, 1, 0.3, 0.3, 0.3])
        Jw = J * W[:, None]
        dq = Jw.T @ np.linalg.solve(Jw @ Jw.T + 2e-4 * np.eye(6), W * e)
        dq = dq + self.spare(J, share * self.wishes(d.qpos[self.adr], away))
        dq = dq * min(1.0, most / max(float(np.abs(dq).max()), 1e-9))
        d.qpos[self.adr] = np.clip(d.qpos[self.adr] + dq, -LIMIT + 0.03, LIMIT - 0.03)
        return float(np.linalg.norm(e[:3])), float(np.linalg.norm(e[3:]))

    def settle(self, m, d, x, R, tries=60):
        """The posture to start in: of several, one that reaches the tool's place, far from the joints' ends and from everything else, and near the usual posture."""
        rng, best = np.random.default_rng(369), None
        for k in range(tries):
            d.qpos[self.adr] = np.clip(self.rest + (rng.normal(0, 0.5, 7) if k else 0), -0.9 * LIMIT, 0.9 * LIMIT)
            for i in range(120):
                mujoco.mj_kinematics(m, d)
                mujoco.mj_comPos(m, d)
                e = self.follow(m, d, x, R, np.zeros(7), 0.2, 0.3)
                if i > 40 and e[0] < 1e-4 and e[1] < 1e-3:
                    break
            q = d.qpos[self.adr].copy()
            mujoco.mj_kinematics(m, d)
            mujoco.mj_collision(m, d)
            mujoco.mj_comPos(m, d)
            self.clear(m, d, 0.0)
            bad = 20 * e[0] + 4 * e[1] + 10 * max(0.0, 0.03 - self.room) + 2 * max(0.0, 0.15 - float(np.min(1 - np.abs(q) / LIMIT))) + 0.1 * float(np.linalg.norm(q - self.rest))
            if best is None or bad < best[0]:
                best = bad, q
            if k >= 13 and best[0] < 0.25:
                break
        return best[1]

    def push(self, m, d, wrench, at, away, w):
        """The joints' torques that push with ``wrench`` (N and Nm) at the tool's point ``at``, keep the links clear and the spare joint calm."""
        J, q, v = self.jacobian(m, d, at), d.qpos[self.adr], d.qvel[self.dof]
        t = J.T @ wrench + self.spare(J, w['spare'] * self.wishes(q, 0 * away) + w['off'] * away - 8.0 * w['slow'] * v) - w['slow'] * v + w['stiff'] * self.flee
        d.ctrl[self.act] = np.clip(t, -TORQUE, TORQUE)
        self.tried, self.fast = np.maximum(self.tried, np.abs(t) / TORQUE), np.maximum(self.fast, np.abs(v) / FASTEST)


SLIM_ON_FLANGE = np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0.0]]).T      # the slim hand's y (towards the person) is the flange's z


def clamp_on_flange(lean):
    """The clamp's turn in the flange's frame: the flange looks back along the stem."""
    z = -stem_way(lean)                                                # the flange's z in the clamp's frame
    x = np.cross([0, 1.0, 0], z)
    x = x / np.linalg.norm(x)
    return np.column_stack([x, np.cross(z, x), z]).T


class Arms(Hands):
    TITLE = 'two KUKA iiwa 14'
    BIT_A, BIT_B, SLIM = 16, 32, 'a_tool'

    def __init__(self, who=None, watch=None, **way):
        self.arms = {**ARMS, **{k: way.pop(k) for k in list(way) if k in ARMS}}
        super().__init__(who, watch, **{'long': self.arms['long'], 'damp': self.arms['damp_a'], **way})

    # ------------------------------------------------------------- what they are
    def tools(self, spec):
        w = self.arms
        self.cup = slim.cup(float(spec.geom('human/left_hand').size[0]))
        for g in spec.geoms:
            if g.type == mujoco.mjtGeom.mjGEOM_PLANE:
                g.conaffinity |= TOOL_BIT                              # the floor
        self.a, self.b = Robot('a', w['base_a'], w['rest_a'], self.BIT_A, self.BIT_B, w['track_a'], 0), Robot('b', w['base_b'], w['rest_b'], self.BIT_B, self.BIT_A, w['track_b'], 1)
        t = self.a.build(spec, [0, 0, w['long']], SLIM_ON_FLANGE)
        slim.add(spec, t, self.cup, self.way['tube'], w['long'], bits=self.BIT_A)
        c = self.b.build(spec, [0, 0, w['stem']], clamp_on_flange(w['lean']))
        up = stem_way(w['lean'])
        look = dict(contype=TOOL_BIT | self.BIT_B, conaffinity=self.BIT_A, gap=MARGIN)
        c.add_geom(name='clamp', type=mujoco.mjtGeom.mjGEOM_BOX, size=[0.05, 0.012, 0.010], mass=0.15, rgba=[0.95, 0.55, 0.15, 1], **look)
        c.add_geom(name='clamp_stem', type=mujoco.mjtGeom.mjGEOM_CAPSULE, fromto=[*(0.02 * up), *(w['stem'] * up)], size=[0.014, 0, 0], mass=0.35, rgba=[0.25, 0.27, 0.30, 1], **look)

    def bind_tools(self):
        m = self.m
        self.a.bind(m), self.b.bind(m)
        self.b.links |= np.array([m.geom(g).name.startswith('clamp') for g in range(m.ngeom)] + [False])
        c = self.sleeve
        for k in c.held:                                               # the second arm holds the sleeve, not the empty hand
            q = m.equality(c.n('hold%d' % k)).id
            one = 1 if m.eq_obj2id[q] == m.body(c.n('anchor')).id else 0
            (m.eq_obj2id if one else m.eq_obj1id)[q] = self.b.tool
        super().bind_tools()
        self.is_tool |= self.a.links | self.b.links

    def park(self):
        for r in (self.a, self.b):                                     # upright, beside the chair
            self.d.qpos[r.adr], self.d.qvel[r.dof] = 0, 0

    def start(self):
        """The arms jump to where the script starts."""
        self.jaws.put(self.d)
        at = self.root(self.at, self.R, self.jaws.want)
        for r, x in zip((self.a, self.b), self.wrists(at, self.R)):
            self.d.qpos[r.cadr] = self.d.ctrl[r.cact] = r.stand(x)
        for r, x, R in ((self.a, at, self.R), (self.b, self.cx, self.cR)):
            self.d.qpos[r.adr] = r.settle(self.m, self.d, x, R)
        self.away, self.ticks, self.off_a, self.off_b, self.cv, self.last_c = [np.zeros(7), np.zeros(7)], 0, 0.0, 0.0, np.zeros(3), self.cx.copy()

    def wrists(self, at, R):
        """Where the two arms' wrists have to be: for the slim hand's wrist joint at ``at`` with its tube turned by ``R``, and for the clamp where it is wanted."""
        return at - (self.arms['long'] + 0.126) * R[:, 1], self.cx + self.cR @ stem_way(self.arms['lean']) * (self.arms['stem'] + 0.126)

    # ------------------------------------------------------------- moving them
    def lead(self, goal, R):
        w = self.arms
        if self.ticks % 5 == 0:                                        # 100 times a second they look round
            self.away = [r.clear(self.m, self.d, w['near'], self.wrong, w['last']) for r in (self.a, self.b)]
            self.least = [min(x, r.room) for x, r in zip(getattr(self, 'least', (9.0, 9.0)), (self.a, self.b))]
        self.ticks += 1
        for r, x in zip((self.a, self.b), self.wrists(self.root(goal, R, self.jaws.bent), R)):
            r.roll(self.d, x, 0.15 * STEP)
        f, t = self.wrench(goal, R)
        self.a.push(self.m, self.d, np.concatenate([f, t]), self.slim_at()[0], self.away[0], w)
        x, X, v = self.d.xpos[self.b.tool], self.d.xmat[self.b.tool].reshape(3, 3), np.zeros(6)
        mujoco.mj_objectVelocity(self.m, self.d, mujoco.mjtObj.mjOBJ_XBODY, self.b.tool, v, 0)
        self.cv += 0.1 * (capped(self.cx - self.last_c, 0.5 * STEP) / STEP - self.cv)
        self.last_c = self.cx.copy()
        f = capped(w['spring_b'] * (self.cx - x) + w['damp_b'] * (self.cv - v[3:]), w['most_b'])
        t = capped(w['twist_b'] * turn_between(X, self.cR), w['wrist_b']) - w['turn_b'] * v[:3]
        self.b.push(self.m, self.d, np.concatenate([f, t]), x, self.away[1], w)
        self.off_b = max(self.off_b, float(np.linalg.norm(self.cx - x)))

    def put(self):
        pass

    def row(self):
        r = super().row()
        r['more'] += ' | room %.3f %.3f torque %.2f %.2f speed %.2f %.2f clamp off %.3f' % (*self.least, self.a.tried.max(), self.b.tried.max(), self.a.fast.max(), self.b.fast.max(), self.off_b)
        return r
