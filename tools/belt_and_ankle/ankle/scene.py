"""A small thick towel under the ankle of a person in bed, for many different people.

The task, the towel, the four ideal hands and their order of work are Dot's (dot-tasks issue 90, draft PR 91, ``experiments/ankle_towel/run.py``).
New here: any body size, people who can lift the leg only a little or whose leg shakes, a leg that really rests on the towel with its own weight at the
end, and a script that looks where the foot is.

A hand takes a corner only on touch. Everything is let go before the leg comes down. Not real: ideal hands (no robot), a flat hard mattress, the
rest of the body does not move, the towel is a sheet with a 24 mm thick skin and cannot be pressed flat.
"""
import math
import os

import mujoco
import numpy as np
from scipy.spatial import ConvexHull

from assistive_mujoco.envs.agents.human import group_joints
from assistive_mujoco.envs.human_creation import PREFIX, BodySize, add_human, servo_name
from assistive_mujoco.envs.human_setups import BedSettler

assert mujoco.__version__ == '4.2.0', 'this experiment is for MuJoCo 4.2.0 only, not %s' % mujoco.__version__

FINER = int(os.environ.get('FINER', 1))                               # 2: half the time step, to see whether the result hangs on it
BED = TABLE = 0.720                                                    # height of the mattress and of the table, m
NX = NY = 7
WIDTH, LENGTH, THICK = 0.18, 0.22, 0.012                               # towel; THICK is the radius of its skin: 24 mm in all
TOOL, PAD = 0.012, 0.009                                               # radius of a hand's tip and of a corner's pad
TOWEL_AT = np.array([-0.86, -0.876])                                   # where it lies on the table (Dot's place)
CORNERS = [0, NX - 1, (NY - 1) * NX, NY * NX - 1]                      # near toe, far toe, near knee, far knee (near = the robot's side)
OUT = np.array([-1.0, -1.0, 1.0, 1.0])                                 # which way along the leg each corner looks
USUAL = dict(group='usual', gender='female', height=1.0, thickness=1.0, lift=0.0937, shake=0.0, hz=5.0, tired=0.0, noise=None, firm=True, aside=0.0, rules=0.0, skin=0.45, mattress=1.0, seen=0.0)      # Dot's person
GROUPS = ('usual', 'lifts little', 'leg shakes', 'leg gets tired', 'very broad')
KP, KV, TONE = 90.0, 9.0, 0.1                                          # the leg's muscles; TONE is what is left of them at rest
NEAR = 0.12                                                            # what lies this near the ankle's joint is heel or ankle; the calf may lie on the mattress
KEYS = ('tool', 'towel', 'floor', 'person')                             # person: robot and towel together, the towel only until the leg comes down on it


def surface(m, d, g):
    """Points on geom ``g`` (ball, tube, ellipsoid or convex mesh), world frame, at most 1 cm apart."""
    kind, size, G = m.geom_type[g], m.geom_size[g], mujoco.mjtGeom
    if kind == G.mjGEOM_MESH:
        k = m.geom_dataid[g]
        v = m.mesh_vert[m.mesh_vertadr[k]:m.mesh_vertadr[k] + m.mesh_vertnum[k]].astype(float)
        t = v[ConvexHull(v).simplices]
        n = 1 + int(np.linalg.norm(t - np.roll(t, 1, axis=1), axis=2).max() / 0.01)
        w = np.array([[i, j, n - i - j] for i in range(n + 1) for j in range(n + 1 - i)]) / n
        p = np.unique(np.einsum('wk,tkc->twc', w, t).reshape(-1, 3).round(5), axis=0)
    else:
        t, a = np.meshgrid(np.linspace(-np.pi / 2, np.pi / 2, 61), np.linspace(0, 2 * np.pi, 72, endpoint=False))
        u = np.c_[(np.cos(t) * np.cos(a)).ravel(), (np.cos(t) * np.sin(a)).ravel(), np.sin(t).ravel()]
        p = u * (size if kind == G.mjGEOM_ELLIPSOID else size[0])
        if kind == G.mjGEOM_CAPSULE:
            p = np.vstack([p + [0, 0, h] for h in (-size[1], size[1])] + [p[abs(p[:, 2]) < 0.05 * size[0]] + [0, 0, h] for h in np.linspace(-size[1], size[1], 41)])
    return p @ d.geom_xmat[g].reshape(3, 3).T + d.geom_xpos[g]


def draw(person):
    """Person number ``person``; the five groups take turns. ``lift``: how high the foot goes, m. ``shake``: how far the lifted foot swings to each side, m.
    ``tired``: how fast the lifted foot sinks, m/s."""
    r, group = np.random.default_rng([91, person]), GROUPS[person % 5]
    return dict(group=group, gender=str(r.choice(['male', 'female'])), height=float(r.uniform(0.9, 1.1)),
                thickness=float(r.uniform(1.3, 1.6) if group == 'very broad' else r.uniform(0.85, 1.25)),
                lift=float(r.uniform(0.04, 0.07) if group == 'lifts little' else r.uniform(0.08, 0.12)), shake=float(r.uniform(0.005, 0.015)) if group == 'leg shakes' else 0.0,
                hz=float(r.uniform(4, 6)), tired=float(r.uniform(0.008, 0.016)) if group == 'leg gets tired' else 0.0, noise=r.uniform(-0.1, 0.1, 41))


class Scene:
    def __init__(self, who=None):
        self.who = {**USUAL, **(who or {})}
        self.build()
        self.taking, self.resting = False, False
        self.peak, self.stage, self.why = dict.fromkeys(KEYS, 0.0), '', ''
        self.at_peak, self.touch, self.over, self.drag = ('', ''), '', 0.0, 0.0
        self.lifted, self.up_time, self.muscle = 0.0, 0.0, 1.0
        self.anchor = np.zeros((4, 3))

    # ------------------------------------------------------------- the scene
    def build(self):
        w = self.who
        size = None if w['height'] == 1 and w['thickness'] == 1 else BodySize(None, w['thickness'], w['height'])
        b = BedSettler(w['gender'], size, timestep=0.002)
        lie = b.settle(np.zeros(41) if w['noise'] is None else w['noise'], steps=500)
        pose = dict(zip(b.hinge_names, lie.q))
        self.joints = list(group_joints('right_leg'))
        z = TABLE + THICK + 0.002
        V = np.array([[TOWEL_AT[0] + x, TOWEL_AT[1] + y, z] for y in np.linspace(-LENGTH / 2, LENGTH / 2, NY) for x in np.linspace(-WIDTH / 2, WIDTH / 2, NX)])
        F = [t for j in range(NY - 1) for i in range(NX - 1) for k in [j * NX + i] for t in ([k, k + 1, k + NX + 1], [k, k + NX + 1, k + NX])]
        V = V + self.towel_start(V)
        s = mujoco.MjSpec.from_string('''<mujoco><option timestep=".002" integrator="implicitfast" solver="CG" iterations="60"/>
<visual><global offwidth="1280" offheight="960"/><headlight ambient=".5 .5 .5" diffuse=".4 .4 .4" specular="0 0 0"/></visual>
<asset><texture name="sky" type="skybox" builtin="gradient" rgb1=".95 .97 .99" rgb2=".84 .89 .94" width="128" height="128"/></asset>
<worldbody><light pos="-1 -2 3" dir=".2 .4 -1" diffuse=".5 .5 .5"/>
<geom name="floor" type="plane" size="4 4 .1" rgba=".87 .89 .91 1"/>
<geom name="bed" type="box" pos="-.10 0 %g" size=".5 1.24 .09" rgba=".93 .94 .97 1" contype="1" conaffinity="7" friction=".6"/>
<geom name="bedframe" type="box" pos="-.10 0 .32" size=".48 1.22 .31" rgba=".62 .66 .72 1" contype="0" conaffinity="0"/>
%s
<flexcomp name="towel" type="direct" dim="2" point="%s" element="%s" radius="%g" mass=".075" rgba=".10 .66 .64 1"><edge equality="true"/>
<contact condim="3" selfcollide="auto" friction=".6" contype="4" conaffinity="1" solref=".025 1"/></flexcomp></worldbody></mujoco>'''
                                             % (BED - 0.09, self.carrier_xml(V), ' '.join('%.6g' % x for x in V.ravel()), ' '.join(map(str, np.ravel(F))), THICK))
        add_human(s, w['gender'], self.joints, pose=pose, servo_force=60.0, gravcomp=1.0, size=size)
        chest = s.body(PREFIX + 'chest')
        s.add_exclude(bodyname1=PREFIX + 'chest', bodyname2=PREFIX + 'right_thigh')       # in very thick, short bodies the two shapes overlap at the hip and lock the leg
        chest.pos, chest.quat = lie.root_pos, lie.root_quat
        for k in self.joints:
            s.actuator(servo_name(k)).set_to_position(kp=KP, kv=KV)
        for g in s.geoms:
            if g.name.startswith(PREFIX):
                g.rgba = [0.80, 0.62, 0.50, 1]
        self.add_carrier(s, V)
        self.rest = np.array([pose[k] for k in self.joints])

        def compiled():
            s.option.timestep = 0.002 / FINER
            self.m = s.compile()
            self.d = mujoco.MjData(self.m)
            self.adr = np.array([self.m.jnt_qposadr[self.m.joint(PREFIX + k).id] for k in self.joints])
            self.dof = np.array([self.m.jnt_dofadr[self.m.joint(PREFIX + k).id] for k in self.joints])
            self.d.qpos[self.adr] = self.rest
            mujoco.mj_forward(self.m, self.d)
        compiled()
        leg = [self.m.geom(PREFIX + 'right_' + k).id for k in ('foot', 'shin', 'thigh')]
        low = min(surface(self.m, self.d, g)[:, 2].min() if self.m.geom_type[g] == mujoco.mjtGeom.mjGEOM_MESH else
                  self.d.geom_xpos[g][2] - abs(self.d.geom_xmat[g][8]) * self.m.geom_size[g][1] - self.m.geom_size[g][0] for g in leg[:2])
        if w['noise'] is not None:                                     # the gym's bed is not quite flat: the lower leg starts just on the flat one
            chest.pos = np.asarray(chest.pos) + [0, 0, BED + 0.001 - low]
            compiled()
        m, d = self.m, self.d
        if w['firm']:                                                  # with MuJoCo's usual contacts so light a towel gives way like air under the weight of a leg
            m.flex_solref[0], m.flex_solimp[0] = [0.004, 1], [0.99, 0.999, 0.001, 0.5, 2]
            m.eq_solref[:], m.eq_solimp[:] = [0.006, 1], [0.95, 0.99, 0.001, 0.5, 2]
        self.act = np.array([m.actuator(servo_name(k)).id for k in self.joints])
        d.ctrl[self.act] = self.rest
        self.exact()
        if w['rules']:
            self.friction()
        self.bind_carrier()
        n = m.ngeom + 1                                                # the last place is for contacts with a cloth (geom -1)
        self.is_human, self.is_leg, self.is_tool, self.is_pad = (np.zeros(n, bool) for _ in range(4))
        self.is_human[[g for g in range(m.ngeom) if m.geom(g).name.startswith(PREFIX) and m.geom_contype[g]]] = True
        self.is_leg[leg[:2]], self.is_tool[self.tool], self.is_pad[self.pad] = True, True, True
        self.foot_g, self.shin_g, self.thigh_g = leg
        self.floor, self.bed = m.geom('floor').id, m.geom('bed').id
        self.legbody = [m.body(PREFIX + 'right_' + k).id for k in ('thigh', 'shin', 'foot')]
        mujoco.mj_forward(m, d)
        self.foot0 = d.geom_xpos[self.foot_g].copy()
        self.heel0 = self.heel()
        self.ankle0 = self.ankle().copy()
        self.down = self.set_aside()
        self.raised, self.want, self.sunk = self.leg_up(), self.rest.copy(), 0.0

    # what carries the towel: four ideal hands here; ``fork.py`` has a robot's
    def towel_start(self, V):
        return np.zeros(3)

    def carrier_xml(self, V):
        hands = ''.join('<body mocap="true" name="hand%d" pos="%g %g %g"><geom name="tool%d" type="sphere" size="%g" rgba=".95 .62 .12 1" contype="2" conaffinity="9"/></body>'
                        % (i, V[c][0], V[c][1], V[c][2] + 0.14, i, TOOL) for i, c in enumerate(CORNERS))
        return '''<geom name="table" type="box" pos="%g %g %g" size=".19 .22 .03" rgba=".62 .43 .27 1" contype="1" conaffinity="7"/>
<geom name="tableleg" type="box" pos="%g %g .33" size=".03 .03 .33" rgba=".5 .35 .22 1" contype="0" conaffinity="0"/>''' % (*TOWEL_AT, TABLE - 0.03, *TOWEL_AT) + hands

    def add_carrier(self, s, V):
        E, B = mujoco.mjtEq.mjEQ_CONNECT, mujoco.mjtObj.mjOBJ_BODY
        for i, c in enumerate(CORNERS):
            p = s.worldbody.add_body(name='pad%d' % i, pos=V[c])
            p.add_freejoint()
            p.add_geom(name='pad%d' % i, type=mujoco.mjtGeom.mjGEOM_SPHERE, size=[PAD, 0, 0], mass=0.002, rgba=[0.2, 0.75, 0.3, 1], contype=8, conaffinity=3)
            s.add_equality(name='sewn%d' % i, type=E, objtype=B, name1='pad%d' % i, name2='towel_%d' % c, active=True).solref = [0.018, 1]
            s.add_equality(name='hold%d' % i, type=E, objtype=B, name1='hand%d' % i, name2='pad%d' % i, active=False).solref = [0.018, 1]

    def bind_carrier(self):
        m = self.m
        self.tool, self.pad = [m.geom('tool%d' % i).id for i in range(4)], [m.geom('pad%d' % i).id for i in range(4)]
        self.hold = np.array([m.equality('hold%d' % i).id for i in range(4)])
        for i in range(4):
            m.eq_data[m.equality('sewn%d' % i).id, :6] = 0

    def ankle(self):
        return self.d.xpos[self.legbody[2]]

    def heel(self):
        """The lowest point of the foot."""
        if self.m.geom_type[self.foot_g] == mujoco.mjtGeom.mjGEOM_MESH:
            p = surface(self.m, self.d, self.foot_g)
            low = p[:, 2].min()
            return np.array([*p[p[:, 2] < low + 0.004, :2].mean(axis=0), low])
        a = self.d.geom_xmat[self.foot_g].reshape(3, 3)[:, 2]
        p = self.d.geom_xpos[self.foot_g] - np.sign(a[2]) * a * self.m.geom_size[self.foot_g][1]
        return p - [0, 0, self.m.geom_size[self.foot_g][0]]

    def side(self, along, leg='right'):
        """How far a resting leg reaches towards the hands' side (x, m), next to the stretch ``along`` (from, to) of the bed; only what lies lower than
        12 cm, for the left leg 8 cm (feet lean outwards higher up)."""
        x = []
        for g in (self.m.geom(PREFIX + leg + '_' + k).id for k in ('foot', 'shin')):
            if self.m.geom_type[g] == mujoco.mjtGeom.mjGEOM_MESH:
                p = surface(self.m, self.d, g)
                x += list(p[(p[:, 1] > along[0]) & (p[:, 1] < along[1]) & (p[:, 2] < BED + (0.12 if leg == 'right' else 0.08)), 0])
                continue
            a, h = self.d.geom_xmat[g].reshape(3, 3)[:, 2], self.m.geom_size[g][1]
            p = self.d.geom_xpos[g] + np.linspace(-h, h, 41)[:, None] * a
            x += list(p[(p[:, 1] > along[0]) & (p[:, 1] < along[1]) & (p[:, 2] - self.m.geom_size[g][0] < BED + (0.12 if leg == 'right' else 0.08)), 0] - self.m.geom_size[g][0])
        return min(x, default=self.foot0[0] - self.m.geom_size[self.foot_g][0] if leg == 'right' else 9.0)

    def aim(self, off, beyond=0.0, spare=0.015, knee=0.0):
        """Where the towel's middle goes: under the heel (``beyond``: that much further, for what the tray takes along when it leaves), but clear of the other foot where the two
        lie close together, up to ``spare`` to the hands' side. ``off``: how wrong the legs' place is seen."""
        reach, x = LENGTH / 2 + 0.03, self.heel0[0]
        room = self.side((self.heel0[1] - reach, self.heel0[1] + reach), 'left') - 0.015 - WIDTH / 2 - THICK
        return np.array([np.clip(room, x - spare, x + beyond), self.heel0[1] + knee * (self.ankle0[1] - self.heel0[1])]) + off

    def set_aside(self):
        """Where the leg comes down again. Where the other foot leaves too little room for the towel, or lies less than 2 cm from this leg, the person moves the leg to the
        outside, by up to ``who['aside']`` m, and the towel goes there."""
        m, k, most, reach = self.m, mujoco.MjData(self.m), self.who['aside'], LENGTH / 2 + 0.03
        room = self.side((self.heel0[1] - reach, self.heel0[1] + reach), 'left') - 0.015 - WIDTH / 2 - THICK
        q, jac, line = self.rest.copy(), np.zeros((3, m.nv)), np.zeros(6)
        self.shift = float(np.clip(self.heel0[0] + 0.01 - room, 0, most))
        k.qpos[:] = self.d.qpos
        while most:
            for _ in range(5):                                         # the second hip joint swings the leg sideways
                k.qpos[self.adr] = q
                mujoco.mj_forward(m, k)
                mujoco.mj_jacGeom(m, k, jac, None, self.foot_g)
                q[1] += (self.foot0[0] - self.shift - k.geom_xpos[self.foot_g][0]) / jac[0, self.dof[1]]
            gap = min(mujoco.mj_geomDistance(m, k, a, m.geom(PREFIX + b).id, 0.1, line) for a in (self.foot_g, self.shin_g) for b in ('left_foot', 'left_shin'))
            if gap >= 0.02 or self.shift >= most:
                break
            self.shift = min(self.shift + 0.005, most)
        if self.shift:
            d, self.d = self.d, k
            self.heel0 = self.heel()
            self.d = d
        return q

    def leg_up(self):
        """The hip's angle that brings the foot up by ``lift`` with the knee as it is; and how a shaking hip has to push for the foot to swing by ``shake``."""
        m, k, lo, hi = self.m, mujoco.MjData(self.m), 0.0, 0.5
        k.qpos[:] = self.d.qpos
        for _ in range(30):
            mid = (lo + hi) / 2
            k.qpos[self.adr] = self.down
            k.qpos[self.adr[0]] -= mid
            mujoco.mj_kinematics(m, k)
            lo, hi = (mid, hi) if k.geom_xpos[self.foot_g][2] - self.foot0[2] < self.who['lift'] else (lo, mid)
        q = self.down.copy()
        q[0] -= mid
        full = np.zeros((m.nv, m.nv))
        mujoco.mj_fullM(m, self.d, full)
        jac = np.zeros((3, m.nv))
        mujoco.mj_jacGeom(m, self.d, jac, None, self.foot_g)
        self.push = np.zeros((2, 2))                                   # up and down with the first hip joint, sideways with the second
        for n, (j, ax) in enumerate(((0, 2), (1, 0))):
            arm = abs(jac[ax, self.dof[j]])
            self.push[n] = self.dof[j], (full[self.dof[j], self.dof[j]] * (2 * math.pi * self.who['hz']) ** 2 * self.who['shake'] / max(arm, 0.2)) if self.who['shake'] else 0.0
        if self.who['shake']:                                          # knee and ankle give way too: try it on a copy and scale it until the foot swings as far as it should
            for _ in range(2):
                k = mujoco.MjData(m)
                k.qpos[:], k.ctrl[:], see = self.d.qpos, self.d.ctrl, []
                k.qpos[self.adr], k.ctrl[self.act] = q, q
                k.mocap_pos[:] = self.d.mocap_pos
                for n in range(700 * FINER):
                    for j, push in self.push:
                        k.qfrc_applied[int(j)] = push * min(1, n / FINER / 200) * math.sin(2 * math.pi * self.who['hz'] * k.time + j)
                    mujoco.mj_step(m, k)
                    if n > 400 * FINER:
                        see.append(k.geom_xpos[self.foot_g].copy())
                swing = np.std(see, axis=0) * math.sqrt(2)
                self.push[:, 1] *= self.who['shake'] / np.maximum(swing[[2, 0]], 1e-4)
        return q

    # ------------------------------------------------------------- one step
    def tick(self):
        mujoco.mj_step(self.m, self.d)

    def forces(self):
        m, d, f, n = self.m, self.d, np.zeros(6), self.d.ncon
        g, dist = d.contact.geom[:n], d.contact.dist[:n]
        cloth = (d.contact.flex[:n] >= 0).any(axis=1) | self.is_pad[g].any(axis=1)
        human, out = self.is_human[g].any(axis=1), dict(tool=0.0, towel=0.0, floor=0.0, leg_bed=0.0)
        most, pull, F = 0.0, np.zeros(3), np.zeros(3)
        self.on_towel = []                                             # (force, place) of every contact between the leg and the towel
        for i in np.flatnonzero(human | (cloth & (g == self.floor).any(axis=1))):
            mujoco.mj_contactForce(m, d, i, f)
            x = float(np.linalg.norm(f[:3]))
            if not human[i]:
                out['floor'] += x
            elif self.is_tool[g[i]].any():
                out['tool'] += x
                if x > most:
                    most, self.touch = x, '%s on %s' % tuple(m.geom(int(k)).name for k in sorted(g[i], key=lambda k: self.is_human[k]))
            elif cloth[i]:
                out['towel'] += x
                if x > most:
                    most, self.touch = x, 'towel'
                mujoco.mju_mulMatTVec(F, d.contact.frame[i].reshape(3, 3), f[:3])
                pull += F if g[i][1] >= 0 and self.is_human[g[i][1]] else -F
                if self.is_leg[g[i]].any() and x > 0:
                    self.on_towel.append((x, *d.contact.pos[i]))
            elif (g[i] == self.bed).any() and self.is_leg[g[i]].any() and np.linalg.norm(d.contact.pos[i] - self.ankle()) < NEAR:
                out['leg_bed'] += x
        out['drag'] = float(np.linalg.norm(pull[:2]))
        if self.taking:
            for i, e in enumerate(self.hold):
                pair = {self.tool[i], self.pad[i]}
                if not d.eq_active[e] and any({int(a), int(b)} == pair and q <= 0.0005 for (a, b), q in zip(g, dist)):
                    p, q = d.geom_xpos[self.tool[i]], d.geom_xpos[self.pad[i]]
                    if -0.004 <= np.linalg.norm(p - q) - TOOL - PAD <= 0.001:
                        for k, b in enumerate((m.eq_obj1id[e], m.eq_obj2id[e])):
                            m.eq_data[e, 3 * k:3 * k + 3] = d.xmat[b].reshape(3, 3).T @ ((p + q) / 2 - d.xpos[b])
                        d.eq_active[e], self.anchor[i] = True, p - q
        self.now = out
        return out

    def steady(self, extra=0.05):
        """For the time the leg rests: every point of the towel gets ``extra`` kg of inertia, no weight. MuJoCo makes a contact as stiff as the lighter side is heavy, so a leg would
        press through a 75 g towel. On a towel that lies still this changes only how far it is pressed in."""
        m = self.m
        b = np.asarray(m.flex_vertbodyid, dtype=int)
        light = m.body_mass[b[0]]
        for k in b:
            m.dof_armature[m.body_dofadr[k]:m.body_dofadr[k] + m.body_dofnum[k]] = extra
            m.dof_invweight0[m.body_dofadr[k]:m.body_dofadr[k] + m.body_dofnum[k]] *= light / (light + extra)
        m.body_invweight0[b] *= light / (light + extra)
        m.flexedge_invweight0[:] *= light / (light + extra)

    def exact(self):
        """With the solver settings of Dot's scene (CG, pyramidal friction) a light touch flickers and lets the towel creep; so all ways use these."""
        o = self.m.opt
        o.solver, o.iterations, o.cone = mujoco.mjtSolver.mjSOL_NEWTON, 30, mujoco.mjtCone.mjCONE_ELLIPTIC

    def friction(self):
        """Friction as in our cloth tasks (hub cards 381, 384, 395): really held (elliptic, ``impratio`` 100), 0.45 between towel and dry skin, 1.0 between towel and mattress. Before,
        the leg's own 1.0 counted, because MuJoCo takes the larger of the two, and a pressed towel could creep."""
        m = self.m
        m.opt.impratio = 100
        m.flex_friction[:, 0] = min(self.who['skin'], self.who['mattress'])
        m.geom_friction[[g for g in range(m.ngeom) if m.geom(g).name.startswith(PREFIX)], 0] = self.who['skin']
        m.geom_friction[m.geom('bed').id, 0] = self.who['mattress']

    def relax(self, share):
        """What share of the leg's muscles works: at 0 the leg is limp but for its tone and has its whole weight."""
        self.muscle, k = share, KP * (TONE + (1 - TONE) * share)
        self.m.actuator_gainprm[self.act, 0], self.m.actuator_biasprm[self.act, 1] = k, -k
        self.m.body_gravcomp[self.legbody] = share

    def move(self, name, seconds, to=None, turn=None, leg=None, relax=None, watch=None, guide=None):
        """The hands go softly to ``to``; ``turn`` (from, to) turns them, 0: above the towel's corners, 1: beside them; the leg goes to the angles ``leg``. ``guide(u)``
        drives something else."""
        m, d, n = self.m, self.d, int(round(seconds / self.m.opt.timestep))
        start, c0, self.stage = d.mocap_pos.copy(), self.want.copy(), name
        to, c1 = start if to is None else to, c0 if leg is None else leg
        for k in range(n):
            u = (k + 1) / n
            u = u * u * (3 - 2 * u)
            d.mocap_pos[:] = start + (to - start) * u
            if guide is not None:
                guide(u)
            if turn is not None:
                a = (turn[0] + (turn[1] - turn[0]) * u) * math.pi / 2
                d.mocap_quat[:, 0], d.mocap_quat[:, 1] = math.cos(a / 2), -OUT * math.sin(a / 2)
            self.want = c0 + (c1 - c0) * u
            if self.who['tired'] and np.allclose(self.want, self.raised, atol=0.002):          # a tired leg sinks back towards the bed while it should stay up
                self.sunk = min(1.0, self.sunk + m.opt.timestep * self.who['tired'] / self.who['lift'])
            d.ctrl[self.act] = self.down + (self.want - self.down) * (1 - self.sunk)
            if relax is not None:
                self.relax(relax[0] + (relax[1] - relax[0]) * u)
            high = float(np.clip((d.geom_xpos[self.foot_g][2] - self.foot0[2]) / (0.8 * self.who['lift']), 0, 1)) ** 2 * self.muscle      # it shakes while it is held up
            for j, push in self.push:
                d.qfrc_applied[int(j)] = push * high * math.sin(2 * math.pi * self.who['hz'] * d.time + j)
            t = d.time
            self.tick()
            if d.time <= t or not np.isfinite(d.qpos).all():
                self.why = 'unstable'
                return False
            out, up = self.forces(), float(d.geom_xpos[self.foot_g][2] - self.foot0[2])
            self.lifted = max(self.lifted, up)
            self.up_time += m.opt.timestep * (up > 0.5 * self.who['lift'] and self.muscle == 1)
            out['person'] = out['tool'] + (0.0 if self.resting else out['towel'])
            if out['person'] > self.peak['person']:
                self.at_peak = name, self.touch
            for q in KEYS:
                if q != 'towel' or not self.resting:
                    self.peak[q] = max(self.peak[q], out[q])
            self.over += m.opt.timestep * (out['person'] > 10)
            if self.resting and self.muscle == 1:                      # how hard the towel pulls the heel along while the tray slides out
                self.drag = max(self.drag, out['drag'])
            if watch is not None and k % 50 == 0:
                watch(self)
            if self.who['rules']:                                      # every run goes on to its end and keeps its highest force; only a towel on the floor ends it
                if self.peak['floor'] > 0.01:
                    self.why = 'the towel falls down'
                    return False
                if getattr(self, 'halt', False):                       # the robot felt that something holds the towel back
                    break
                continue
            if self.peak['tool'] > 1 or self.peak['towel'] > 10 or self.peak['floor'] > 0.01:
                self.why = 'a hand touches the person' if self.peak['tool'] > 1 else 'the towel presses before the leg comes down' if self.peak['towel'] > 10 else 'the towel falls down'
                return False
        return True

    # ------------------------------------------------------------- the end
    def rests(self):
        """Where the leg's weight is: on the towel (N), on the mattress at heel and ankle (N), and how far (m) the middle of the weight is from the towel's nearest edge."""
        V = self.d.flexvert_xpos.reshape(NY, NX, 3)
        if not self.on_towel:
            return dict(on_towel=0.0, on_bed=self.now['leg_bed'], edge=-1.0)
        c = np.array(self.on_towel)
        p = c[:, 0] @ c[:, 1:3] / c[:, 0].sum()
        q, inside, near = np.vstack([V[0, :], V[1:, -1], V[-1, -2::-1], V[-2:0:-1, 0]])[:, :2], False, 9.0
        for a, b in zip(q, np.roll(q, -1, axis=0)):
            if (a[1] > p[1]) != (b[1] > p[1]) and p[0] < (b[0] - a[0]) * (p[1] - a[1]) / (b[1] - a[1]) + a[0]:
                inside = not inside
            s = np.clip((p - a) @ (b - a) / max((b - a) @ (b - a), 1e-12), 0, 1)
            near = min(near, float(np.linalg.norm(p - a - s * (b - a))))
        return dict(on_towel=float(c[:, 0].sum()), on_bed=self.now['leg_bed'], edge=near if inside else -near)
