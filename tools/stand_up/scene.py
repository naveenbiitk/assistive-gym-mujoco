"""A person on a chair with the gait belt with four handles (dot-tasks PR 94) round the waist, and hands that pull on it.

The belt is PR 94's: 10 cm wide cloth, a 5 cm strap in front, four sewn-on handles, closed and pulled snug. Here the body in it is free and moves.
"""
import math
import os

import mujoco
import numpy as np
from scipy.spatial import ConvexHull

from assistive_mujoco.envs.human_creation import PREFIX

from body import Will, Wish, add_chair, add_person, sit, soft_seat
from people import fit_strength
from shape import narrowest, slices

assert mujoco.__version__ == '4.2.0', 'this experiment is for MuJoCo 4.2.0 only, not %s' % mujoco.__version__

NX, NY = 25, 3                                                         # points of the belt along and across
HANDLES = (6, 9, 14, 17)                                               # right side, right back, left back, left side
SKIN = 0.003                                                           # half the belt's thickness
WIDTH, STRAP, MASS = 0.10, 0.05, 0.40
DT = 0.002 / int(os.environ.get('STAND_UP_FINER', 1))                 # s; 2: half steps, to check that the result does not hang on them
IMPRATIO = float(os.environ.get('STAND_UP_IMPRATIO', 10))               # how hard friction is held against pressing. 10: card 367; 100: heavily pressed, slow contacts do not creep (card 381)
EVERY = int(round(0.01 / DT))                                           # the person thinks every 10 ms
POINT = np.array([0, -0.36 * WIDTH, 0.045])                            # where a handle is held, in its own frame: the top of its bar


def unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)


class Scene:
    def __init__(self, who, robot=None, snug=40.0, belt=True):
        self.who, self.robot = who, robot
        s = mujoco.MjSpec.from_string('''<mujoco><option timestep="%g" integrator="discrete" solver="Newton" iterations="50" cone="elliptic" impratio="%g"/>
<visual><global offwidth="1280" offheight="960"/><headlight ambient=".45 .45 .45" diffuse=".35 .35 .35" specular=".05 .05 .05"/></visual>
<asset><texture name="sky" type="skybox" builtin="flat" rgb1=".93 .95 .97" rgb2=".93 .95 .97" width="64" height="64"/></asset>
<worldbody><light pos="-1.5 -2 3" dir=".4 .6 -1" diffuse=".55 .55 .55"/>
<geom name="floor" type="plane" size="4 4 .1" rgba=".90 .92 .94 1" contype="3" conaffinity="3"/></worldbody></mujoco>''' % (DT, IMPRATIO))
        add_person(s, who)
        add_chair(s, who)
        soft_seat(s)
        if robot is not None:
            robot.add(s, who)
        plain = s.copy().compile()                                     # once without the belt: where does the waist sit?
        will = Will(plain, who)
        q = sit(will, who)
        d = mujoco.MjData(plain)
        d.qpos[will.bq] = q[will.sq]
        mujoco.mj_forward(plain, d)
        if 'can' in who:                                               # strength follows from what the legs should be able to do
            will.look(d)
            fit_strength(who, Wish(will, who, 9e9).able())
        self.trunk_names = [PREFIX + k for k in ('chest', 'waist', 'hips')]
        self.trunk_names += [n for n in (plain.geom(g).name for g in range(plain.ngeom)) if n.endswith('_buttock')]      # the gym's body with real legs has them
        self.measure(plain, d)
        self.sew(s, plain, d)
        if robot is not None:
            for k, n in (('right', 0), ('left', 3)):
                e = s.add_equality(name='hooked_' + k, type=mujoco.mjtEq.mjEQ_CONNECT, objtype=mujoco.mjtObj.mjOBJ_BODY, name1=k + '_arm/link7', name2='handle%d' % n, active=False)
                e.data[:6] = [0, 0, robot.reach, *POINT]
        m = self.m = s.compile()
        self.will = Will(m, who)
        self.start = sit(self.will, who)
        self.d = d = mujoco.MjData(m)
        self.handle = np.array([m.body('handle%d' % n).id for n in range(4)])
        self.reset()
        if robot is not None:
            robot.bind(self)
        ids = lambda kind, names: np.array([kind(n).id for n in names], int)                             # noqa: E731
        self.trunk = ids(m.geom, self.trunk_names)
        self.bar = ids(m.geom, ['bar%d' % n for n in range(4)])
        self.plate = ids(m.equality, ['buckle', 'buckle_up', 'buckle_low'])
        name = [m.geom(g).name for g in range(m.ngeom)]
        self.human = np.array([n.startswith(PREFIX) for n in name] + [False])
        self.low = np.array([n in ('floor',) for n in name] + [False])
        self.chair = np.array([n in ('seat', 'back', 'post0', 'post1', 'leg0', 'leg1') for n in name] + [False])
        self.is_handle = np.array([m.geom_bodyid[g] in self.handle for g in range(m.ngeom)] + [False])
        self.short, self.tension = 0.0, 0.0
        self.wish = Wish(self.will, who, 9e9)
        self.pull = np.zeros((4, 3))                                   # N on every handle now
        self.k = 0
        self.settle(snug)

    # ------------------------------------------------------------- building
    def section(self, m, d, z):
        return np.vstack([slices(m, g, d.geom_xpos[g], d.geom_xmat[g].reshape(3, 3), z) for g in (m.geom(n).id for n in self.trunk_names)])

    def round_at(self, m, d, z):
        p = np.vstack([self.section(m, d, h) for h in np.linspace(z - WIDTH / 2, z + WIDTH / 2, 7)])
        h = ConvexHull(p)
        return p[h.vertices], h.area

    def measure(self, m, d):
        """The waist: the narrowest place between hips and ribs."""
        g = m.geom(PREFIX + 'waist').id
        z = d.geom_xpos[g][2] + np.linspace(-0.04, 0.03, 29)
        self.waist_z = narrowest(z, [self.round_at(m, d, h)[1] for h in z], len(self.trunk_names) > 3)
        self.outline, self.waist = self.round_at(m, d, self.waist_z)
        root = m.body(PREFIX + 'chest').id                             # both in the chest's own frame, along the spine
        up = d.xmat[root].reshape(3, 3)[:, 2]
        self.waist_at = float((np.array([0, d.xpos[root][1], self.waist_z]) - d.xpos[root]) @ up)
        self.ribs_at = float((d.geom_xpos[m.geom(PREFIX + 'chest').id] - d.xpos[root]) @ up)

    def sew(self, s, m0, d0):
        """The belt, closed round the waist, 2 mm off the body."""
        G, E, B = mujoco.mjtGeom, mujoco.mjtEq.mjEQ_CONNECT, mujoco.mjtObj.mjOBJ_BODY
        p, c = self.outline, np.array([0.0, (self.outline[:, 1].max() + self.outline[:, 1].min()) / 2])
        q = p + (SKIN + 0.002) * unit(p - c)
        q = np.vstack([q, q[:1]])
        ang = np.unwrap(np.arctan2(q[:, 0] - c[0], q[:, 1] - c[1]))
        if ang[-1] < ang[0]:
            q, ang = q[::-1], ang[::-1]
        at = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]
        L = at[-1]
        front = np.interp(ang[0] + (np.pi - ang[0]) % (2 * np.pi), ang, at)
        gap = 0.024
        line_at = (front + gap / 2 + np.linspace(0, L - gap, NX)) % L
        line = np.c_[np.interp(line_at, at, q[:, 0]), np.interp(line_at, at, q[:, 1])]
        look = unit(line - c)
        wide = np.interp(np.abs(np.arange(NX) - NX // 2), [6, 8], [WIDTH, STRAP])
        self.across = wide[:, None] * np.linspace(-0.5, 0.5, NY)
        V = np.array([[*xy, self.waist_z - w] for xy, row in zip(line, self.across) for w in row])
        F = [t for k in range(NX - 1) for j in range(NY - 1) for i in [k * NY + j] for t in ([i, i + NY, i + NY + 1], [i, i + NY + 1, i + 1])]
        mu = self.who.get('grip', 0.45)
        t = mujoco.MjSpec.from_string('''<mujoco><worldbody><flexcomp name="belt" type="direct" dim="2" point="%s" element="%s" radius="%g" mass="%g" rgba=".13 .33 .62 1"><edge equality="true"/>
<elasticity elastic2d="bend" young="1e6" poisson=".3" thickness=".003" damping=".01"/>
<contact condim="3" selfcollide="none" friction="%g" priority="3" contype="4" conaffinity="1" solref=".02 1"/></flexcomp></worldbody></mujoco>'''
                                      % (' '.join('%.6g' % x for x in V.ravel()), ' '.join(map(str, np.ravel(F))), SKIN, MASS, mu))
        s.attach(t, prefix='', frame=s.worldbody.add_frame())
        self.ends = [1, (NX - 1) * NY + 1]
        for j, v in enumerate(self.ends):
            s.body('belt_%d' % v).add_geom(name='buckle%d' % j, type=G.mjGEOM_SPHERE, size=[0.012, 0, 0], mass=0.004, rgba=[0.12, 0.12, 0.13, 1], contype=0, conaffinity=0)
        for j, n in ((0, 'buckle'), (-1, 'buckle_up'), (1, 'buckle_low')):
            a, b = self.ends[0] + j, self.ends[1] + j
            e = s.add_equality(name=n, type=E, objtype=B, name1='belt_%d' % a, name2='belt_%d' % b, active=True)
            mid = (V[a] + V[b]) / 2
            e.data[:6] = [*(mid - V[a]), *(mid - V[b])]
        high, out = WIDTH * 0.36, 0.045
        for n, k in enumerate(HANDLES):
            mid = V[[k * NY + 1, (k + 1) * NY + 1]].mean(axis=0)
            z = unit(np.r_[look[k] + look[k + 1], 0.0])
            y = np.array([0, 0, -1.0])
            R = np.c_[np.cross(y, z), y, z]
            quat = np.zeros(4)
            mujoco.mju_mat2Quat(quat, R.ravel())
            h = s.worldbody.add_body(name='handle%d' % n, pos=mid, quat=quat)
            h.add_freejoint()
            step = np.linalg.norm(line[k + 1] - line[k])
            kw = dict(contype=0, conaffinity=1, rgba=[0.93, 0.42, 0.10, 1], density=300)
            for name, a, c2 in (('low', [0, high, 0.004], [0, high, out]), ('up', [0, -high, 0.004], [0, -high, out]), ('bar', [0, -high, out], [0, high, out])):
                h.add_geom(name='%s%d' % (name, n), type=G.mjGEOM_CAPSULE, size=[0.0065, 0, 0], fromto=[*a, *c2], **kw)
            h.add_geom(name='patch%d' % n, type=G.mjGEOM_BOX, size=[step / 2, WIDTH / 2, 0.0035], pos=[0, 0, 0.001], contype=0, conaffinity=0, rgba=[0.09, 0.22, 0.44, 1], density=300)
            for q4, (dk, j) in enumerate(((0, 0), (0, NY - 1), (1, 0), (1, NY - 1))):
                v = (k + dk) * NY + j
                e = s.add_equality(name='sewn%d_%d' % (n, q4), type=E, objtype=B, name1='handle%d' % n, name2='belt_%d' % v, active=True)
                e.data[:6] = [*(R.T @ (V[v] - mid)), 0, 0, 0]

    def reset(self):
        m, d = self.m, self.d
        d.qpos[self.will.bq] = self.start[self.will.sq]
        m.eq_solref[:], m.eq_solimp[:] = [0.004, 1], [0.95, 0.99, 0.001, 0.5, 2]      # firm: MuJoCo's usual ones let so light a belt stretch by centimetres
        m.flex_solref[0], m.flex_solimp[0] = [0.004, 1], [0.95, 0.99, 0.001, 0.5, 2]
        for g in range(m.ngeom):
            if m.geom(g).name.startswith(PREFIX) and 'sole' not in m.geom(g).name:
                m.geom_friction[g, 0] = 0.3                            # skin on skin, clothes on the seat (the seat's own value counts there)
        mujoco.mj_forward(m, d)

    def settle(self, snug):
        """The person sits; the strap is pulled snug, 3 cm/s, until it is ``snug`` N tight."""
        force = 0.0
        self.step(0.3)
        while force < snug and self.short < 0.12:
            self.short += 0.03 * 0.02
            self.tighten(0.03 * 0.02)
            self.step(0.02)
            force += 0.3 * (self.tension - force)
        self.step(0.2)
        if self.robot is not None:
            self.robot.hook(self)
            self.step(0.3)
        self.t0, self.belt0 = float(self.d.time), self.belt()[0]
        self.wish = Wish(self.will, self.who, self.t0 + self.who.get('wait', 0.3))

    def tighten(self, by):
        """The two ends of the strap come ``by`` m nearer to each other."""
        V = self.d.flexvert_xpos
        for e, j in zip(self.plate, (0, -1, 1)):
            a, b = self.ends[0] + j, self.ends[1] + j
            to = unit(V[b] - V[a])
            for k, (v, sign) in enumerate(((a, 1), (b, -1))):
                p = self.m.eq_data[e, 3 * k:3 * k + 3]
                n = np.linalg.norm(p)
                left = n * (1 if p @ (sign * to) > 0 else -1) - by / 2
                self.m.eq_data[e, 3 * k:3 * k + 3] = sign * to * left

    # ------------------------------------------------------------- running
    def step(self, seconds, hands=None, watch=None):
        m, d, w = self.m, self.d, self.will
        for _ in range(int(round(seconds / DT))):
            if self.k % EVERY == 0:
                w.look(d)
                w.think(self.wish.goal(d.time, EVERY * DT))
            if hands is not None:
                hands(self)
            d.qfrc_applied[w.bv[6:]] = w.act(DT)
            self.push()
            if self.robot is not None:
                self.robot.act(self)
            mujoco.mj_step(m, d)
            self.k += 1
            if self.k % EVERY == 0:
                self.tension = float(np.linalg.norm(d.efc_force[(d.efc_type == 0) & np.isin(d.efc_id, self.plate)].reshape(-1, 3).sum(axis=0)))
            if watch is not None:
                watch(self)
            if not np.isfinite(d.qpos).all():
                return False
        return True

    def point(self, n):
        """Where handle ``n`` is held."""
        b = self.handle[n]
        return self.d.xpos[b] + self.d.xmat[b].reshape(3, 3) @ POINT

    def push(self):
        """The ideal hands' pull."""
        d = self.d
        d.xfrc_applied[self.handle] = 0
        if self.robot is not None:
            return
        for n in range(4):
            f = self.pull[n]
            if f.any():
                b = self.handle[n]
                d.xfrc_applied[b, :3] = f
                d.xfrc_applied[b, 3:] = np.cross(self.point(n) - d.xipos[b], f)

    # ------------------------------------------------------------- looking
    def belt(self):
        """How far the belt's middle has moved up the trunk from the waist, m (its middle, and its highest side); how far the ribs' widest place is."""
        d, root = self.d, self.will.big.body(PREFIX + 'chest').id
        V = d.flexvert_xpos.reshape(NX, NY, 3)[:, 1]
        up = (V - d.xpos[root]) @ d.xmat[root].reshape(3, 3)[:, 2]
        return float(up.mean() - self.waist_at), float(up.max() - self.waist_at), self.ribs_at - self.waist_at

    def press(self):
        """N of belt and handles on the body: all together, and on the chest alone."""
        m, d, f, n = self.m, self.d, np.zeros(6), self.d.ncon
        g = d.contact.geom[:n]
        cloth = (d.contact.flex[:n] >= 0).any(axis=1) | self.is_handle[g].any(axis=1)
        every, chest = 0.0, 0.0
        for i in np.flatnonzero(cloth & self.human[g].any(axis=1)):
            mujoco.mj_contactForce(m, d, i, f)
            every += f[0]
            if self.trunk[0] in g[i]:
                chest += f[0]
        return every, chest
