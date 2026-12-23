"""The scene for the whole routine: a free person on a chair, the belt with handles flat on a stand beside it, the wrap gripper, and whoever carries it: an ideal hand (nothing stops it) or
the two arms of ``robot.py``. The same belt goes from the stand round the person and lifts them; nothing is put in its place in between.

Belt, handles, buckle and gripper are those of dot-tasks PR 94, person and chair those of card 367 (``../stand_up``)."""
import math
import os

import mujoco
import numpy as np

import person as PP
from assistive_mujoco.envs.human_creation import PREFIX
from body import Will, Wish, add_chair, add_person, sit, soft_seat, weight_of  # noqa: F401
from people import fit_strength
from wrap import ABOVE, ACROSS, BAR, BEHIND, BELL, BOOM, BOOM_UP, HANDLES, MASS, NX, NY, PRONG, REACH, SKIN, STATIONS, STRAP, WIDTH, Room, chain, way

assert mujoco.__version__ == '4.2.0', 'this experiment is for MuJoCo 4.2.0 only, not %s' % mujoco.__version__

IMPRATIO = float(os.environ.setdefault('STAND_UP_IMPRATIO', '100'))     # friction is held this much harder than pressing: with 10, heavily pressed and slow contacts creep (card 381, PR 98)
DT = 0.002 / int(os.environ.get('FINER', 1))                           # s; 2: half steps, to check that the result does not hang on them
EVERY = int(round(0.01 / DT))                                           # the person thinks every 10 ms
HELD = [k * NY + j for k in STATIONS for j in (0, NY - 1)]
NEXT = [k * NY + j for k in (1, 4, 6, 9, 15, 18, 20, 23) for j in (0, NY - 1)]      # a magnet's plate is 4 cm wide: it also holds the point beside it
ENDS = (1, (NX - 1) * NY + 1)
POINT = np.array([0, -0.36 * WIDTH, 0.045])                            # where a handle is held, in its own frame: the top of its bar
BALL = 0.012                                                           # radius of a buckle half, m
LINK_KG, PRONG_KG, BOOM_KG, HINGE = 0.085, 0.010, 0.16, 3.0            # kg of a link with its motor, of a sprung prong, of the boom; N m
MAGNET, CATCH, FACE = 4.0, 0.008, 0.009                                # N, what the two magnets of a prong hold together; m, how far beside its plate one still catches; from a magnet's middle to the belt
SHELF = dict(pos=(-0.50, 0.72, 0.70), axes=((1, 0, 0), (0, 0, 1), (0, -1, 0)))      # the belt's middle on the stand; the gripper's x, y, z there: handles up, along the back of the chair
# which touches which: 1 person, chair, stand; 2 soles and floor; 4 cloth; 16 robot arms; 32 prongs; 64 magnets on their plates; 128 the buckle's halves


def unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)


def turn(a, axis=(1, 0, 0)):
    q = np.zeros(4)
    mujoco.mju_axisAngle2Quat(q, np.array(axis, float), a)
    return q


def times(*Q):
    out = np.array([1.0, 0, 0, 0])
    for q in Q:
        r = np.zeros(4)
        mujoco.mju_mulQuat(r, out, np.asarray(q, float))
        out = r
    return out


def mat(q):
    R = np.zeros(9)
    mujoco.mju_quat2Mat(R, np.asarray(q, float))
    return R.reshape(3, 3)


def quat(R):
    q = np.zeros(4)
    mujoco.mju_mat2Quat(q, np.asarray(R, float).ravel())
    return q


class Place:
    def __init__(self, who, L, robot=None, shelf=None):
        self.who, self.L, self.robot = who, L, robot
        self.shelf = {**SHELF, **(shelf or {})}
        self.R0, self.p0 = np.array(self.shelf['axes'], float).T, np.array(self.shelf['pos'], float)
        s = mujoco.MjSpec.from_string('''<mujoco><option timestep="%g" integrator="discrete" solver="Newton" iterations="50" cone="elliptic" impratio="%g"/>
<visual><global offwidth="1280" offheight="960"/><headlight ambient=".45 .45 .45" diffuse=".35 .35 .35" specular=".05 .05 .05"/></visual>
<asset><texture name="sky" type="skybox" builtin="flat" rgb1=".93 .95 .97" rgb2=".93 .95 .97" width="64" height="64"/></asset>
<worldbody><light pos="-1.5 -2 3" dir=".4 .6 -1" diffuse=".55 .55 .55"/>
<geom name="floor" type="plane" size="4 4 .1" rgba=".90 .92 .94 1" contype="3" conaffinity="3"/></worldbody></mujoco>''' % (DT, IMPRATIO))
        who['lean0'] = PP.UPRIGHT
        add_person(s, who)
        add_chair(s, who)
        soft_seat(s)
        if 'can' in who:                                               # strength follows from what the legs should be able to do
            m, d, w = PP.simple(who, PP.UPRIGHT)
            w.look(d)
            fit_strength(who, Wish(w, who, 9e9).able())
        self.sew(s)
        self.grip(s)
        if robot is not None:
            robot.add(self, s)
        else:
            b = s.worldbody.add_body(name='carrier', mocap=True, pos=[0, 0, 3])
            b.add_site(name='carrier', size=[0.001, 0, 0])
        W, B = mujoco.mjtEq.mjEQ_WELD, mujoco.mjtObj.mjOBJ_BODY
        s.add_equality(name='carry', type=W, objtype=B, name1='carrier' if robot is None else robot.flange, name2='grip', active=True)
        s.add_equality(name='dock', type=W, objtype=B, name1='shelf', name2='grip', active=False)
        for g in s.geoms:                                              # the prongs press on the person, the chair and the stand
            if g.name.startswith(PREFIX) and 'sole' not in g.name and g.contype or g.name in ('seat', 'back', 'post0', 'post1', 'leg0', 'leg1', 'shelf'):
                g.conaffinity |= 32
        self.m = m = s.compile()
        self.d = d = mujoco.MjData(m)
        self.will = Will(m, who)
        self.start = sit(self.will, who)
        del self.col
        self.find()
        self.reset()

    # ------------------------------------------------------------- building
    def sew(self, s):
        """The belt with its handles, flat on the stand, inside down."""
        G, E, B = mujoco.mjtGeom, mujoco.mjtEq.mjEQ_CONNECT, mujoco.mjtObj.mjOBJ_BODY
        L, R0, p0 = self.L, self.R0, self.p0
        along = np.linspace(-L / 2, L / 2, NX)
        lay = self.who.get('lies', (0.0, 0.0, 0.0))                    # not quite where it should: m, m, rad
        c, n = np.cos(lay[2]), np.sin(lay[2])
        flat = np.array([[u, 0, -w] for u, q in zip(along, ACROSS) for w in q]) @ np.array([[c, 0, -n], [0, 1, 0], [n, 0, c]]) + [lay[0], 0, lay[1]]
        V = flat @ R0.T + p0
        F = [t for k in range(NX - 1) for j in range(NY - 1) for i in [k * NY + j] for t in ([i, i + NY, i + NY + 1], [i, i + NY + 1, i + 1])]
        half = max(L, 1.0) / 2 + 0.03
        shelf = s.worldbody.add_body(name='shelf', pos=p0 - R0[:, 1] * (SKIN + 0.012), quat=quat(R0))
        shelf.add_geom(name='shelf', type=G.mjGEOM_BOX, size=[half, 0.012, 0.062], rgba=[.72, .52, .34, 1], contype=0, conaffinity=1 | 4 | 16 | 32, friction=[0.4, 0.005, 0.0001])      # with a notch for each half of the buckle
        for x in (-0.8 * half, 0.8 * half):
            foot = p0 + R0 @ [x, 0, 0]
            s.worldbody.add_geom(name='shelf_leg%d' % (x > 0), type=G.mjGEOM_BOX, size=[0.02, 0.02, (p0[2] - 0.027) / 2], pos=[foot[0], foot[1], (p0[2] - 0.027) / 2], rgba=[.6, .42, .28, 1], contype=1, conaffinity=1)
        t = mujoco.MjSpec.from_string('''<mujoco><worldbody><flexcomp name="belt" type="direct" dim="2" point="%s" element="%s" radius="%g" mass="%g" rgba=".13 .33 .62 1"><edge equality="true"/>
<elasticity elastic2d="bend" young="1e6" poisson=".3" thickness=".003" damping=".01"/>
<contact condim="3" selfcollide="none" friction="%g" priority="3" contype="4" conaffinity="1" solref=".02 1"/></flexcomp></worldbody></mujoco>'''
                                      % (' '.join('%.6g' % x for x in V.ravel()), ' '.join(map(str, np.ravel(F))), SKIN, MASS, self.who.get('grip', 0.45)))
        s.attach(t, prefix='', frame=s.worldbody.add_frame())
        for i, v in enumerate(HELD):                                   # the plates the magnets hold on to
            s.body('belt_%d' % v).add_geom(name='pad%d' % i, type=G.mjGEOM_SPHERE, size=[0.004, 0, 0], mass=0.0004, rgba=[0.13, 0.33, 0.62, 1], contype=0, conaffinity=64)
        for j, v in enumerate(ENDS):
            s.body('belt_%d' % v).add_geom(name='buckle%d' % j, type=G.mjGEOM_SPHERE, size=[BALL, 0, 0], mass=0.004, rgba=[0.12, 0.12, 0.13, 1], contype=128, conaffinity=129)
        for j, n in ((0, 'buckle'), (-1, 'buckle_up'), (1, 'buckle_low')):      # as wide as the strap
            s.add_equality(name=n, type=E, objtype=B, name1='belt_%d' % (ENDS[0] + j), name2='belt_%d' % (ENDS[1] + j), active=False)
        step, high, out = L / (NX - 1), WIDTH * 0.36, 0.045
        self.sewn = []
        for n, k in enumerate(HANDLES):                                # a sewn patch with a loop that stands off the belt, room for a hand behind it
            mid = V[[k * NY + 1, (k + 1) * NY + 1]].mean(axis=0)
            h = s.worldbody.add_body(name='handle%d' % n, pos=mid, quat=times(quat(R0), turn(-lay[2], (0, 1, 0)), turn(-np.pi / 2)))
            h.add_freejoint()
            kw = dict(contype=0, conaffinity=1, rgba=[0.93, 0.42, 0.10, 1], density=300)
            for name, a, c in (('low', [0, high, 0.004], [0, high, out]), ('up', [0, -high, 0.004], [0, -high, out]), ('bar', [0, -high, out], [0, high, out])):
                h.add_geom(name='%s%d' % (name, n), type=G.mjGEOM_CAPSULE, size=[0.0065, 0, 0], fromto=[*a, *c], **kw)
            h.add_geom(name='patch%d' % n, type=G.mjGEOM_BOX, size=[step / 2, WIDTH / 2, 0.0035], pos=[0, 0, 0.001], contype=0, conaffinity=0, rgba=[0.09, 0.22, 0.44, 1], density=300)
            for q, (dk, j) in enumerate(((0, 0), (0, NY - 1), (1, 0), (1, NY - 1))):
                s.add_equality(name='sewn%d_%d' % (n, q), type=E, objtype=B, name1='handle%d' % n, name2='belt_%d' % ((k + dk) * NY + j), active=True)
                self.sewn.append('sewn%d_%d' % (n, q))

    def grip(self, s):
        """The wrap gripper, a thing of its own: whoever carries it holds it at the coupling at the end of its boom."""
        T, L, step = mujoco.mjtGeom, self.L, self.L / (NX - 1)
        top, up = WIDTH / 2 + ABOVE, WIDTH / 2 + ABOVE + BOOM_UP
        g = s.worldbody.add_body(name='grip', pos=[0, 0, 3])
        g.add_freejoint(name='grip')
        kw = dict(contype=1, conaffinity=1, friction=[0.3, 0.005, 0.0001])
        grey, dark = [.55, .58, .62, 1], [.20, .22, .25, 1]
        g.add_geom(name='boom', type=T.mjGEOM_CAPSULE, size=[BOOM, 0, 0], fromto=[-REACH + 0.02, BEHIND, up, 0, BEHIND, up], mass=BOOM_KG, rgba=dark, **kw)
        g.add_geom(name='bell', type=T.mjGEOM_CYLINDER, size=[BELL, 0.02, 0], pos=[-REACH, BEHIND, up], quat=turn(np.pi / 2, (0, 1, 0)), mass=0.25, rgba=grey, **kw)
        g.add_geom(name='boom_pin', type=T.mjGEOM_CAPSULE, size=[0.007, 0, 0], fromto=[0, BEHIND, top, 0, BEHIND, up], mass=0.02, rgba=dark, contype=0, conaffinity=0)
        self.hinge_names, self.col = [], {}
        for sign in (1, -1):
            b = g
            for k in range(4):
                b = b.add_body(name='link%d%s' % (k, 'lr'[sign < 0]), pos=[0 if k == 0 else sign * 3 * step, 0, 0])
                n = 'hinge%d%s' % (k, 'lr'[sign < 0])
                b.add_joint(name=n, type=mujoco.mjtJoint.mjJNT_HINGE, axis=[0, 0, -sign], range=[-6, 115], armature=0.002, damping=0.05, actfrcrange=[-HINGE, HINGE])
                self.hinge_names.append(n)
                b.add_geom(name='tube%d%s' % (k, 'lr'[sign < 0]), type=T.mjGEOM_CAPSULE, size=[BAR, 0, 0], fromto=[0, BEHIND, top, sign * 3 * step, BEHIND, top], mass=LINK_KG, rgba=grey, **kw)
                for c in STATIONS:
                    x = sign * (c - 12) - 3 * k
                    if 0 < x <= 3:
                        w = ACROSS[c][-1]
                        p = b.add_body(name='prong%d' % c, pos=[sign * x * step, 0, 0])
                        p.add_joint(name='slide%d' % c, type=mujoco.mjtJoint.mjJNT_SLIDE, axis=[0, -1, 0], range=[0, 0.035], stiffness=60, damping=2.0, armature=0.002)
                        p.add_geom(name='rod%d' % c, type=T.mjGEOM_CAPSULE, size=[PRONG, 0, 0], fromto=[0, BEHIND, -w, 0, BEHIND, top], mass=PRONG_KG, rgba=dark, contype=32, conaffinity=0)
                        self.col[c] = p, w
        s.add_exclude(bodyname1='link0l', bodyname2='link0r')
        for i, v in enumerate(HELD):
            c, j = divmod(v, NY)
            p, w = self.col[c]
            h = p.add_body(name='magnet%d' % i, pos=[0, FACE, w if j == 0 else -w])
            h.add_geom(name='tool%d' % i, type=T.mjGEOM_CYLINDER, size=[0.008, 0.004, 0], quat=turn(np.pi / 2), mass=0.002, rgba=[.97, .63, .12, 1], contype=96, conaffinity=0)
        E, B = mujoco.mjtEq.mjEQ_CONNECT, mujoco.mjtObj.mjOBJ_BODY
        for i, v in enumerate(HELD):
            s.add_equality(name='hold%d' % i, type=E, objtype=B, name1='magnet%d' % i, name2='belt_%d' % v, active=False)
            s.add_equality(name='wide%d' % i, type=E, objtype=B, name1='magnet%d' % i, name2='belt_%d' % NEXT[i], active=False)
        for n in self.hinge_names:
            a = s.add_actuator(name='m_' + n, target=n, trntype=mujoco.mjtTrn.mjTRN_JOINT)
            a.set_to_position(kp=45, kv=2.0)
            a.forcerange, a.forcelimited = [-HINGE, HINGE], True

    def find(self):
        """Numbers of everything that is looked at later."""
        m = self.m
        ids = lambda kind, names: np.array([kind(n).id for n in names], int)                             # noqa: E731
        self.belt_bodies = ids(m.body, ['belt_%d' % v for v in range(NX * NY)])
        self.tool, self.pad = ids(m.geom, ['tool%d' % i for i in range(len(HELD))]), ids(m.geom, ['pad%d' % i for i in range(len(HELD))])
        self.hold, self.wide = ids(m.equality, ['hold%d' % i for i in range(len(HELD))]), ids(m.equality, ['wide%d' % i for i in range(len(HELD))])
        self.ball = ids(m.geom, ['buckle0', 'buckle1'])
        self.plate = ids(m.equality, ['buckle', 'buckle_up', 'buckle_low'])
        self.handle = ids(m.body, ['handle%d' % n for n in range(4)])
        self.bar = ids(m.geom, ['bar%d' % n for n in range(4)])
        self.carry, self.dock = m.equality('carry').id, m.equality('dock').id
        self.gripper = m.body('grip').id
        self.gq = m.jnt_qposadr[m.joint('grip').id]
        j = ids(m.joint, self.hinge_names)
        self.hq, self.hv = m.jnt_qposadr[j], m.jnt_dofadr[j]
        self.slides = m.jnt_qposadr[ids(m.joint, ['slide%d' % c for c in STATIONS])]
        self.root = m.body(PREFIX + 'chest').id
        name, body = [m.geom(g).name for g in range(m.ngeom)], [m.body(m.geom_bodyid[g]).name for g in range(m.ngeom)]
        B = lambda f: np.array([bool(f(n, b)) for n, b in zip(name, body)] + [False])                    # noqa: E731
        self.human = B(lambda n, b: n.startswith(PREFIX))
        self.chair = B(lambda n, b: n in ('seat', 'back', 'post0', 'post1', 'leg0', 'leg1'))
        self.low = B(lambda n, b: n == 'floor')
        self.stand = B(lambda n, b: n.startswith('shelf'))
        self.is_handle = B(lambda n, b: b.startswith('handle') or n.startswith('buckle'))
        self.is_grip = B(lambda n, b: b.startswith(('grip', 'link', 'prong', 'magnet')))
        self.is_arm = B(lambda n, b: '_arm/' in b or b == 'frame')
        self.will.sewn = self.is_handle | self.is_grip | self.is_arm                                     # the person feels all of these
        self.trunk = ids(m.geom, PP.TRUNK)
        self.grips = np.array([[self.hold[2 * i], self.hold[2 * i + 1], self.wide[2 * i], self.wide[2 * i + 1]] for i in range(len(STATIONS))])
        self.prong, self.clasp = np.full(m.neq + 1, -1), np.zeros(m.neq + 1, bool)
        self.prong[self.grips.ravel()], self.clasp[self.plate] = np.arange(self.grips.size), True
        self.grip_bodies = [b for b in range(m.nbody) if m.body(b).name.startswith(('grip', 'link', 'prong', 'magnet'))]

    def reset(self):
        m, d = self.m, self.d
        d.qpos[self.will.bq] = self.start[self.will.sq]
        m.eq_solref[:], m.eq_solimp[:] = [0.004, 1], [0.95, 0.99, 0.001, 0.5, 2]      # firm: MuJoCo's usual ones let so light a belt stretch by centimetres
        m.flex_solref[0], m.flex_solimp[0] = [0.004, 1], [0.95, 0.99, 0.001, 0.5, 2]
        m.eq_solref[np.r_[self.hold, self.wide]] = [0.012, 1]
        for g in range(m.ngeom):
            if m.geom(g).name.startswith(PREFIX) and 'sole' not in m.geom(g).name:
                m.geom_friction[g, 0] = 0.3                            # skin on skin, clothes on the seat (the seat's own value counts there)
        mujoco.mj_kinematics(m, d)
        for n in self.sewn:                                            # the patch is sewn to the belt where it lies on it
            e = m.equality(n).id
            m.eq_data[e, :3] = d.xmat[m.eq_obj1id[e]].reshape(3, 3).T @ (d.xpos[m.eq_obj2id[e]] - d.xpos[m.eq_obj1id[e]])
            m.eq_data[e, 3:6] = 0
        self.wish = PP.Sit(self.will, PP.UPRIGHT)
        self.waist = PP.Waist(m, d)
        self.k, self.t0 = 0, 0.0
        self.catching = self.closing = False
        self.shut, self.short, self.tension, self.belt0 = False, 0.0, 0.0, 0.0
        self.pulled = np.zeros(len(STATIONS))
        self.load, self.belt_kg = 0.0, float(m.body_mass[np.r_[self.belt_bodies, self.handle]].sum())      # share of the belt's weight that hangs on the gripper
        self.pull = np.zeros((4, 3))                                   # N on every handle now
        self.now = dict.fromkeys(('belt', 'grip', 'arm', 'chair', 'stand', 'floor'), 0.0)
        self.peak, self.stage, self.touch = {}, '', np.zeros(3)
        self.before = None
        self.watchers = []
        pos, q = self.p0 + self.R0 @ [0, 0.15, 0], quat(self.R0)       # the gripper starts above the belt
        d.qpos[self.gq:self.gq + 3], d.qpos[self.gq + 3:self.gq + 7] = pos, q
        self.want = [pos.copy(), q.copy()]
        self.curl = np.zeros(8)
        if self.robot is None:
            self.mocap = m.body_mocapid[m.body('carrier').id]
            d.mocap_pos[self.mocap], d.mocap_quat[self.mocap] = pos, q
            m.eq_data[self.carry, :11] = [0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 1]
        else:
            self.robot.bind(self)
        mujoco.mj_forward(m, d)

    # ------------------------------------------------------------- running
    def step(self, seconds, hands=None, watch=None):
        m, d, w = self.m, self.d, self.will
        for _ in range(max(int(round(seconds / DT)), 1)):
            if self.k % EVERY == 0:
                w.look(d)
                w.think(self.wish.goal(d.time, EVERY * DT))
            if hands is not None:
                hands(self)
            d.qfrc_applied[w.bv[6:]] = w.act(DT)
            d.ctrl[:] = self.curl
            if self.robot is None:
                d.mocap_pos[self.mocap], d.mocap_quat[self.mocap] = self.want
                self.push()
            else:
                self.robot.act(self)
            mujoco.mj_step(m, d)
            self.k += 1
            if self.closing and not self.shut:
                self.meet()
            if self.k % 2 == 0:
                self.feel()
            for f in self.watchers:
                f(self)
            if watch is not None:
                watch(self)
            if not np.isfinite(d.qpos).all():
                raise RuntimeError('unstable')
        return True

    def point(self, n):
        """Where handle ``n`` is held."""
        b = self.handle[n]
        return self.d.xpos[b] + self.d.xmat[b].reshape(3, 3) @ POINT

    def push(self):
        """The ideal hands' pull."""
        d = self.d
        d.xfrc_applied[self.handle] = 0
        for n in range(4):
            f = self.pull[n]
            if f.any():
                b = self.handle[n]
                d.xfrc_applied[b, :3] = f
                d.xfrc_applied[b, 3:] = np.cross(self.point(n) - d.xipos[b], f)

    def feel(self):
        """What touches what, how hard; magnets that catch or let go; how tight the strap is."""
        d, n = self.d, self.d.ncon
        c, g = d.contact, d.contact.geom[:n]
        cloth = (c.flex[:n] >= 0).any(axis=1) | self.is_handle[g].any(axis=1)
        grip, arm = self.is_grip[g].any(axis=1), self.is_arm[g].any(axis=1)
        human, chair, stand, low = (x[g].any(axis=1) for x in (self.human, self.chair, self.stand, self.low))
        k = np.flatnonzero((cloth | grip | arm) & (human | chair | stand | low) & (c.efc_address[:n] >= 0))
        cloth, grip, human, chair, stand, g = cloth[k], grip[k], human[k], chair[k], stand[k], g[k]
        F, at, dim = np.zeros((len(k), 3)), c.efc_address[k], c.dim[k]
        for a in range(3):                                             # the cones are elliptic: the force stands there as it is, across first, then along
            F[dim > a, a] = d.efc_force[at[dim > a] + a]
        size = np.linalg.norm(F, axis=1)
        sort = np.where(human, np.where(cloth, 0, np.where(grip, 1, 2)), np.where(chair, 3, np.where(stand, 4, 5)))
        out = dict(zip(('belt', 'grip', 'arm', 'chair', 'stand', 'floor'), np.bincount(sort, size, 6).tolist()))
        out['chest'] = float(np.abs(F[human & (g == self.trunk[0]).any(axis=1), 0]).sum())
        mine = np.flatnonzero(human & grip)
        self.now, self.touch = out, np.einsum('kji,kj,k->i', c.frame[k[mine]].reshape(-1, 3, 3), F[mine], np.where(self.is_grip[g[mine, 1]], 1.0, -1.0))      # N on the gripper by the person
        P = self.peak.setdefault(self.stage, {})
        for k, v in out.items():
            P[k] = max(P.get(k, 0.0), v)
        P['together'] = max(P.get('together', 0.0), out['belt'] + out['grip'] + out['arm'])
        if self.catching:
            self.catch()
        n = d.nefc
        rows = np.flatnonzero(d.efc_type[:n] == 0)                     # the equality constraints' rows, three for each connection
        ids = d.efc_id[rows]
        if d.eq_active[self.hold].any():
            k = self.prong[ids]
            j, F = np.flatnonzero(k >= 0), np.zeros((len(self.grips), 4, 3))
            F[k[j] // 4, k[j] % 4, self.axis(ids[j])] = d.efc_force[rows[j]]
            self.pulled += 0.2 * (np.linalg.norm(F.sum(axis=1), axis=1) - self.pulled)      # over about 0.02 s
            for i in np.flatnonzero(self.pulled > MAGNET):
                d.eq_active[self.grips[i]] = False
        if self.shut:
            j = np.flatnonzero(self.clasp[ids])
            self.tension = float(np.linalg.norm(d.efc_force[rows[j]].reshape(-1, 3).sum(axis=0)))

    @staticmethod
    def axis(ids):
        """0, 1, 2 for the three rows of every connection."""
        first = np.r_[True, ids[1:] != ids[:-1]] if len(ids) else np.zeros(0, bool)
        at = np.arange(len(ids))
        return at - np.maximum.accumulate(np.where(first, at, 0)) if len(ids) else at

    def catch(self):
        """A magnet takes its plate when it touches it and is not further than CATCH beside it. It holds it where it touched it."""
        m, d = self.m, self.d
        for i in np.flatnonzero(~d.eq_active[self.hold].astype(bool)):
            b = m.eq_obj1id[self.hold[i]]
            R, o = d.xmat[b].reshape(3, 3), d.xpos[b]
            at = R.T @ (d.xpos[m.eq_obj2id[self.hold[i]]] - o)
            if math.hypot(at[0], at[2]) <= CATCH and -at[1] <= FACE + 0.0015:
                beside = R.T @ (d.xpos[m.eq_obj2id[self.wide[i]]] - o)
                m.eq_data[self.hold[i], :6] = [*at, 0, 0, 0]
                m.eq_data[self.wide[i], :6] = [*beside, 0, 0, 0]
                d.eq_active[[self.hold[i], self.wide[i]]] = True

    def meet(self):
        """The buckle's two halves lock when they touch, look at each other and are slow (Dot's conditions, dot-tasks PR 92)."""
        m, d = self.m, self.d
        p, V = d.geom_xpos[self.ball], d.flexvert_xpos
        to = p[1] - p[0]
        gap, to = np.linalg.norm(to) - 2 * BALL, unit(to)
        straight = min(unit(p[0] - V[ENDS[0] + NY]) @ to, -unit(p[1] - V[ENDS[1] - NY]) @ to)
        speed = 9.0 if self.before is None else np.linalg.norm(p - self.before, axis=1).max() / DT
        self.before = p.copy()
        self.last_try = dict(gap=float(gap), straight=float(straight), speed=float(speed))
        if -0.003 <= gap <= 0.001 and straight >= 0.60 and speed <= 0.08:
            down = unit(V[ENDS[0] + 1] - V[ENDS[0] - 1] + V[ENDS[1] + 1] - V[ENDS[1] - 1])
            for e, j in zip(self.plate, (0, -1, 1)):                   # points of the cloth do not turn, so these are directions in the room
                mid = p.mean(axis=0) + j * STRAP / 2 * down
                m.eq_data[e, :6] = [*(mid - d.xpos[m.eq_obj1id[e]]), *(mid - d.xpos[m.eq_obj2id[e]])]
                d.eq_active[e] = True
            self.shut = True
            m.geom_contype[self.ball] = 0                              # the two halves are now one thing
            m.geom_conaffinity[self.ball] = 1

    def tighten(self, by):
        """A small motor in the buckle: the two ends of the strap come ``by`` m nearer to each other."""
        self.short += by
        self.m.eq_data[self.plate, 0] -= by / 2                        # the strap runs from side to side in front
        self.m.eq_data[self.plate, 3] += by / 2

    def let_go(self, i=None):
        self.d.eq_active[self.grips.ravel() if i is None else self.grips[i].ravel()] = False
        self.load = min(self.load, self.held() / len(self.hold))

    def latch(self):
        """The stand's catch closes on the gripper, and whoever carried it lets go."""
        m, d = self.m, self.d
        a, b = m.eq_obj1id[self.dock], m.eq_obj2id[self.dock]
        R = d.xmat[a].reshape(3, 3)
        q, back = np.zeros(4), np.zeros(4)
        mujoco.mju_negQuat(back, d.xquat[a])
        mujoco.mju_mulQuat(q, back, d.xquat[b])
        m.eq_data[self.dock, :11] = [0, 0, 0, *(R.T @ (d.xpos[b] - d.xpos[a])), *q, 1]
        d.eq_active[self.dock], d.eq_active[self.carry] = True, False

    # ------------------------------------------------------------- looking
    def held(self):
        return int(self.d.eq_active[self.hold].sum())

    def grip_at(self):
        return self.d.xpos[self.gripper].copy(), self.d.xquat[self.gripper].copy()

    def lean(self):
        q = self.d.xquat[self.root]
        return 2 * math.atan2(q[1], q[0])

    def belt(self):
        """How far the belt's middle has moved up the back from the waist, m (its middle, and its highest side); how far the ribs' widest place is."""
        d = self.d
        V = d.flexvert_xpos.reshape(NX, NY, 3)[:, 1]
        up = (V - d.xpos[self.root]) @ d.xmat[self.root].reshape(3, 3)[:, 2]
        return float(up.mean() - self.waist.at), float(up.max() - self.waist.at), self.waist.ribs - self.waist.at

    def looks(self):
        """Is it on? How much of the way round it goes and how upright it is, seen along the back."""
        d = self.d
        V = (d.flexvert_xpos - d.xpos[self.root]) @ d.xmat[self.root].reshape(3, 3)
        V = V.reshape(NX, NY, 3)
        mid = [0.0, (self.waist.outline[:, 1].max() + self.waist.outline[:, 1].min()) / 2]
        a = np.unwrap(np.arctan2(V[:, 1, 0] - mid[0], V[:, 1, 1] - mid[1]))
        return dict(around=float(abs(a[-1] - a[0]) / (2 * np.pi)), upright=float(unit(V[:, 0] - V[:, 2])[:, 2].min()), at=float(V[:, 1, 2].mean() - self.waist.at))
