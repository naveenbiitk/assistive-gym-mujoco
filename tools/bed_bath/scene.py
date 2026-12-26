"""A person lies in bed; one arm is washed (card #362). MuJoCo 4.2.0 only.

The arm is limp: it has its real weight, its joints only give a little resistance, nothing helps. The skin from the wrist to the armpit is divided into small patches. A
patch gets one *wipe* when the washing cloth rubs over it in one direction for at least ``SLIDE``, with ``PRESS`` over that length (pressure times path; more of one makes up
for less of the other, but not for a path below ``SLIDE``); it counts as washed after three wipes. Number and pressure follow a nursing study: three wipes at 5 to 10 mmHg remove at least 80 % of oily and watery dirt from a forearm (doi 10.1186/s12912-022-01162-z).
"""
import math

import mujoco
import numpy as np

from assistive_mujoco.envs.agents.human import group_joints
from assistive_mujoco.envs.human_creation import DEFAULT_MASS, PREFIX, BodySize, add_human
from assistive_mujoco.envs.human_setups import BedSettler

assert mujoco.__version__ == '4.2.0', 'this experiment is for MuJoCo 4.2.0 only, not %s' % mujoco.__version__

BED, EDGE = 0.720, -0.60                                               # height of the mattress, and its edge on the robots' side (x), m
MMHG = 133.322
PRESS, SLIDE, WIPES = 5 * MMHG, 0.02, 3                                # what one wipe is, and how many a patch needs
NEAR = 0.015                                                           # the pressure on a patch is that on the 1.5 cm around it
LIMIT = 10.0                                                           # N, the most the washing tool may press in total, at any physics step
MUSCLE = 0.14                                                          # the forearm's muscle ends this far from the elbow, m
STEP = 0.015                                                           # distance of the patches, m
SETTLE = 4.0                                                           # s: the arm first comes to rest on the bed
LOOK = 5                                                               # the wiping is read every so many physics steps (10 ms); the forces at every one
ROUND = int(mujoco.mjtGeom.mjGEOM_SPHERE), int(mujoco.mjtGeom.mjGEOM_CAPSULE)
LATEST = 4.0                                                           # s: so long a part of the work waits for a robot that lags behind
GROUPS = ('usual', 'very broad', 'elbow stays bent', 'arm shakes', 'stiff shoulder')
USUAL = dict(group='usual', gender='male', height=1.0, thickness=1.0, bent=0.0, shake=0.0, hz=5.0, reach=1.0, noise=None, rub=0.4, body='real')


def draw(person):
    """Person number ``person``; the five groups take turns. ``bent``: the elbow cannot be straightened further than this (rad). ``shake``: Nm at shoulder and elbow.
    ``reach``: share of the usual range of the arm's joints. ``rub``: friction between wet cloth and skin. ``body``: the gym's body with real legs, feet and buttocks (card #375),
    or 'tubes', the original one."""
    r, group = np.random.default_rng([362, person]), GROUPS[person % 5]
    return dict(group=group, gender=str(r.choice(['male', 'female'])), height=float(r.uniform(0.9, 1.1)),
                thickness=float(r.uniform(1.25, 1.5) if group == 'very broad' else r.uniform(0.85, 1.2)),
                bent=float(np.radians(r.uniform(40, 75))) if group == 'elbow stays bent' else 0.0,
                shake=float(r.uniform(0.5, 1.5)) if group == 'arm shakes' else 0.0, hz=float(r.uniform(4, 6)),
                reach=float(r.uniform(0.45, 0.6)) if group == 'stiff shoulder' else 1.0, rub=0.4, body='real', noise=r.uniform(-0.1, 0.1, 41))


def cross(a, b):
    out = np.zeros(3)
    mujoco.mju_cross(out, a, b)                                        # ten times as fast as numpy's
    return out


def frame(z, y):
    """Rotation matrix with this z axis and y as near as possible to ``y``."""
    z = z / np.linalg.norm(z)
    y = y - (y @ z) * z
    y = y / np.linalg.norm(y)
    return np.column_stack([cross(y, z), y, z])


def quat(R):
    q = np.zeros(4)
    mujoco.mju_mat2Quat(q, np.asarray(R, dtype=float).ravel())
    return q


class Bath:
    """The bed, the person and the skin. ``tools`` adds what washes and what holds the hand."""

    def __init__(self, who=None, timestep=0.002):
        self.who = {**USUAL, **(who or {})}
        self.build(timestep)
        self.peak, self.hold_peak, self.stage, self.why = 0.0, 0.0, '', ''
        self.trunk_peak = 0.0
        self.log = {}

    def tools(self, spec):
        pass

    def bind_tools(self):
        pass

    def build(self, timestep):
        w = self.who
        size = BodySize(DEFAULT_MASS[w['gender']] * w['thickness'] ** 1.5 * w['height'], w['thickness'], w['height'], shape=w['body'])
        b = BedSettler(w['gender'], size, timestep=0.002)
        lie = b.settle(np.zeros(41) if w['noise'] is None else w['noise'], steps=800)
        pose = dict(zip(b.hinge_names, lie.q))
        self.joints = list(group_joints('right_arm'))
        s = mujoco.MjSpec.from_string('''<mujoco><compiler angle="radian"/><option timestep="%g" integrator="discrete" solver="Newton" iterations="50" cone="elliptic" impratio="100"/>
<visual><global offwidth="1280" offheight="960"/><headlight ambient=".5 .5 .5" diffuse=".4 .4 .4" specular="0 0 0"/></visual>
<asset><texture name="sky" type="skybox" builtin="gradient" rgb1=".95 .97 .99" rgb2=".84 .89 .94" width="128" height="128"/></asset>
<worldbody><light pos="-1 -2 3" dir=".2 .4 -1" diffuse=".5 .5 .5"/>
<geom name="floor" type="plane" size="4 4 .1" rgba=".87 .89 .91 1"/>
<geom name="bed" type="box" pos="-.10 0 %g" size=".5 1.24 .09" rgba=".93 .94 .97 1" friction=".6"/>
<geom name="bedframe" type="box" pos="-.10 0 .32" size=".48 1.22 .31" rgba=".62 .66 .72 1" contype="0" conaffinity="0"/>
</worldbody></mujoco>''' % (timestep, BED - 0.09))
        add_human(s, w['gender'], self.joints, pose=pose, gravcomp=0.0, size=size, servos=False)
        chest = s.body(PREFIX + 'chest')
        chest.pos, chest.quat = lie.root_pos, lie.root_quat
        for j in self.joints:
            q = s.joint(PREFIX + j)
            q.damping = [0.2 if 'wrist' in j or 'forearm' in j else 0.8, 0, 0]
            q.solref_limit = [0.02, 1]
            if 'pecs' not in j:
                q.range = np.array(q.range) * w['reach']
            if j == 'j_right_elbow':
                q.range = [q.range[0], -w['bent']]
        for g in s.geoms:
            if g.name.startswith(PREFIX):
                g.rgba = [0.80, 0.62, 0.50, 1]
                g.friction = [w['rub'], 0.005, 0.0001]
        fore, hand = s.geom(PREFIX + 'right_forearm'), s.body(PREFIX + 'right_hand')
        r = float(fore.size[0])                                        # the gym's hand and forearm are two balls that touch in one point; people have a wrist there
        s.body(PREFIX + 'right_forearm').add_geom(name=PREFIX + 'right_wrist', type=mujoco.mjtGeom.mjGEOM_CAPSULE, size=[0.92 * r, 0, 0], mass=0.0, rgba=[0.80, 0.62, 0.50, 1],
                                                  fromto=[0, 0, float(hand.pos[2]) + 1.2 * r, 0, 0, float(hand.pos[2]) - 0.4 * r], friction=[w['rub'], 0.005, 0.0001])
        R = float(s.geom(PREFIX + 'right_upperarm').size[0])           # and between the thin forearm and the thick upper arm a step of 1 cm; people have a muscle there
        L = MUSCLE * w['height']
        cone = [(c * math.cos(x), c * math.sin(x), -L * q) for q in np.linspace(0, 1, 9) for c in [r + (R - r) * math.cos(q * math.pi / 2) ** 1.5] for x in np.arange(24) * math.pi / 12]
        s.add_mesh(name='muscle', uservert=np.ravel(cone))
        s.body(PREFIX + 'right_forearm').add_geom(name=PREFIX + 'right_muscle', type=mujoco.mjtGeom.mjGEOM_MESH, meshname='muscle', mass=0.0, rgba=[0.80, 0.62, 0.50, 1],
                                                  friction=[w['rub'], 0.005, 0.0001])
        self.muscle = lambda q: r + (R - r) * np.cos(np.clip(q / L, 0, 1) * math.pi / 2) ** 1.5             # the forearm's radius, q metres from the elbow
        self.tools(s)
        self.m = m = s.compile()
        self.d = d = mujoco.MjData(m)
        self.adr = np.array([m.joint(PREFIX + j).qposadr[0] for j in self.joints])
        self.dof = np.array([m.joint(PREFIX + j).dofadr[0] for j in self.joints])
        lo, hi = m.jnt_range[[m.joint(PREFIX + j).id for j in self.joints]].T
        self.range = np.array([lo, hi])
        d.qpos[self.adr] = np.clip([pose[j] for j in self.joints], lo, hi)
        mujoco.mj_forward(m, d)
        self.S, self.E, self.W = (m.body(PREFIX + 'right_' + k).id for k in ('upperarm', 'forearm', 'hand'))
        self.gu, self.gf, self.gh = (m.geom(PREFIX + 'right_' + k).id for k in ('upperarm', 'forearm', 'hand'))
        self.gw, self.gm = (m.geom(PREFIX + 'right_' + k).id for k in ('wrist', 'muscle'))
        low = min(d.geom_xpos[g][2] - abs(d.geom_xmat[g][8]) * m.geom_size[g][1] - m.geom_size[g][0] for g in (self.gu, self.gf))
        if low < BED:                                                  # the gym's bed is not quite flat: start the arm just on the flat one
            m.body_pos[m.body(PREFIX + 'chest').id][2] += BED + 0.001 - low
            mujoco.mj_forward(m, d)
        self.is_human = np.array([m.geom(g).name.startswith(PREFIX) and bool(m.geom_contype[g]) for g in range(m.ngeom)] + [False])
        self.is_arm = np.zeros(m.ngeom + 1, bool)
        self.is_arm[[self.gu, self.gf, self.gm]] = True
        self.is_tool = np.zeros(m.ngeom + 1, bool)
        self.cloth_geom = np.zeros(m.ngeom + 1, bool)                  # a rigid washing surface
        self.ru, self.rf, self.rh = (float(m.geom_size[g][0]) for g in (self.gu, self.gf, self.gh))
        self.shake = [(self.dof[self.joints.index('j_right_' + k)], a) for k, a in (('shoulder_x', 1.0), ('shoulder_y', 1.0), ('elbow', 0.6))]
        self.bind_tools()
        self.make_skin()

    # ------------------------------------------------------------- the skin
    def make_skin(self):
        """The patches, in the frames of upper arm and forearm; chosen with the arm raised and the elbow a little bent, the same way for everybody."""
        m = self.m
        k = mujoco.MjData(m)
        k.qpos[:] = self.d.qpos
        q = dict.fromkeys(self.joints, 0.0)
        q.update({'j_right_shoulder_x': 0.7, 'j_right_shoulder_y': -1.0, 'j_right_elbow': -0.7})
        k.qpos[self.adr] = [q[j] for j in self.joints]
        mujoco.mj_kinematics(m, k)
        body = [g for g in range(m.ngeom) if self.is_human[g] and not self.is_arm[g] and g not in (self.gh, self.gw) and m.geom_type[g] in ROUND]                                                 # chest, shoulders and neck are
        P, part = [], []
        for n, g in enumerate((self.gu, self.gf)):
            r, h = m.geom_size[g][:2]
            zs = np.arange(-h, h + 1e-9, 2 * h / round(2 * h / STEP))
            thick = (lambda z: float(self.muscle(h - z))) if n else (lambda z: r)
            ring = [(z, thick(z)) for z in zs]
            if n == 0:                                                 # and the round end at the elbow (the arm points to -z)
                ring += [(-h - r * math.sin(a), r * math.cos(a)) for a in np.arange(STEP / r, math.pi / 2, STEP / r)]
            for i, (z, c) in enumerate(ring):
                cnt = max(1, int(round(2 * math.pi * c / STEP)))
                a = (np.arange(cnt) + 0.5 * (i % 2)) * 2 * math.pi / cnt
                P += [(c * math.cos(x), c * math.sin(x), z) for x in a]
                part += [n] * cnt
        P, part = np.array(P), np.array(part)
        world = np.where(part[:, None] == 0, self.out(k, self.gu, P), self.out(k, self.gf, P))

        def gap(g, x):
            y = (x - k.geom_xpos[g]) @ k.geom_xmat[g].reshape(3, 3)
            h = m.geom_size[g][1] if m.geom_type[g] == mujoco.mjtGeom.mjGEOM_CAPSULE else 0.0
            y[:, 2] -= np.clip(y[:, 2], -h, h)
            return np.linalg.norm(y, axis=1) - m.geom_size[g][0]
        trunk = np.min([gap(g, world) for g in body], axis=0)
        other = np.where(part == 0, gap(self.gf, world), gap(self.gu, world))
        keep = other > 0.002
        rings = np.round(P[:, 2], 4)
        bad = [z for z in np.unique(rings[part == 0]) if trunk[(part == 0) & (rings == z)].min() < 0.02]
        top = min(bad) if bad else 9.0                                 # the armpit: from here up some skin is nearer than 2 cm to the trunk
        keep &= (part == 1) | (P[:, 2] < top)
        self.skin, self.part = P[keep], part[keep]
        self.armpit = float(self.m.geom_size[self.gu][1] - top) if bad else 0.0            # its distance from the shoulder joint, along the arm
        n = len(self.skin)
        self.wipes, self.slid, self.pushed, self.way, self.idle = np.zeros(n, int), np.zeros(n), np.zeros(n), np.zeros(n), np.zeros(n)
        self.hardest = np.zeros(n)

    @staticmethod
    def out(d, g, p):
        return d.geom_xpos[g] + p @ d.geom_xmat[g].reshape(3, 3).T

    def skin_now(self):
        return np.where(self.part[:, None] == 0, self.out(self.d, self.gu, self.skin), self.out(self.d, self.gf, self.skin))

    def washed(self):
        return self.wipes + self.counts_now() >= WIPES

    def counts_now(self):
        return (self.slid >= SLIDE) & (self.pushed >= PRESS * SLIDE)

    def close_pass(self, which):
        self.wipes[which] += self.counts_now()[which]
        self.slid[which] = self.pushed[which] = 0.0

    # ------------------------------------------------------------- one step
    def contacts(self):
        """(numbers, normal force, whole force, slip velocity) of all contacts between the washing tool and the person."""
        d, n = self.d, self.d.ncon
        g, fl, adr = d.contact.geom[:n], d.contact.flex[:n], d.contact.efc_address[:n]
        cloth = (fl >= 0).any(axis=1)
        on = (self.is_human[g].any(axis=1) & (cloth | self.is_tool[g].any(axis=1))) & (adr >= 0)
        i = np.flatnonzero(on)
        a = adr[i]
        f, v = d.efc_force, d.efc_vel
        return i, g[i], cloth[i], f[a], np.sqrt(f[a] ** 2 + f[a + 1] ** 2 + f[a + 2] ** 2), np.sqrt(v[a + 1] ** 2 + v[a + 2] ** 2)

    def read(self, k):
        i, g, cloth, fn, f, slip = self.contacts()
        total = float(f.sum())
        self.now = total
        self.peak = max(self.peak, total)
        arm = self.is_arm[g].any(axis=1)
        self.trunk_peak = max(self.trunk_peak, float(f[~arm & ~((g == self.gh) | (g == self.gw)).any(axis=1)].sum()))
        if k % LOOK:
            return
        dt = LOOK * self.m.opt.timestep
        wash = arm & (cloth | self.cloth_geom[g].any(axis=1)) & (fn > 0)
        touched = np.zeros(len(self.skin), bool)
        if wash.any():
            x, fw, sw = self.d.contact.pos[i[wash]], fn[wash], slip[wash]
            near = np.linalg.norm(self.skin_now()[:, None] - x[None], axis=2) < NEAR
            touched = near.any(axis=1)
            load = near @ fw
            p = load / (math.pi * NEAR ** 2)
            v = np.divide(near @ (fw * sw), load, out=np.zeros_like(load), where=load > 0)
            flip = touched & (self.way != 0) & (self.heading != 0) & (self.way != self.heading)
            self.close_pass(flip)
            self.way[touched] = self.heading or self.way[touched]
            self.slid[touched] += v[touched] * dt
            self.pushed[touched] += p[touched] * v[touched] * dt
            self.hardest = np.maximum(self.hardest, p)
        q = self.d.qpos[self.adr]
        if self.stage != 'the arm lies':                               # not while the simulated arm still drops onto the bed at the very start
            self.beyond = max(self.beyond, float(np.max(np.maximum(self.range[0] - q, q - self.range[1]))))
        self.idle = np.where(touched, 0.0, self.idle + dt)
        self.close_pass(self.idle > 0.15)

    beyond = -9.0                                                      # rad: how far a joint of the arm was pushed beyond its range
    heading = 0                                                        # +1: the tool moves towards the shoulder, -1: towards the wrist

    def control(self, k):
        pass

    def run(self, name, seconds, watch=None):
        """``control`` is called before every physics step, with the share of the time that has passed."""
        m, d, n, self.stage = self.m, self.d, int(round(seconds / self.m.opt.timestep)), name
        k, waited = -1, 0
        while k < n - 1:
            if waited < LATEST / m.opt.timestep and k > 0 and self.late():
                waited += 1
            else:
                k += 1
            self.control((k + 1) / n)
            if self.who['shake']:
                for j, a in self.shake:
                    d.qfrc_applied[j] = self.who['shake'] * a * math.sin(2 * math.pi * self.who['hz'] * d.time + j)
            t = d.time
            mujoco.mj_step(m, d)
            if d.time <= t or not np.isfinite(d.qpos).all():
                self.why = 'unstable'
                return False
            self.read(k)
            if watch is not None and k % 50 == 0:
                watch(self)
        return True

    def late(self):
        """Whether time has to stand still, because a robot is not where it should be."""
        return False

    # ------------------------------------------------------------- where the arm is
    def seen(self):
        """Shoulder, elbow and wrist, as the hands or robots are told: each one off by ``wrong`` (m, a fixed vector for each)."""
        return tuple(self.d.xpos[b] + e for b, e in zip((self.S, self.E, self.W), self.wrong))

    wrong = np.zeros((3, 3))

    def score(self):
        self.close_pass(np.ones(len(self.skin), bool))
        w = self.wipes
        c = lambda q: round(100 * float(np.mean(q)), 1)
        out = dict(washed=c(w >= WIPES), once=c(w >= 1), upper=c(w[self.part == 0] >= WIPES), fore=c(w[self.part == 1] >= WIPES), peak=round(self.peak, 2), trunk=round(self.trunk_peak, 2),
                   hold=round(self.hold_peak, 1), press=round(float(self.hardest.max()) / MMHG, 1), time=round(self.d.time, 1), patches=len(w))
        return out
