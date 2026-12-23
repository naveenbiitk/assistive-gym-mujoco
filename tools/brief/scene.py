"""A brief for a person who stands and holds a grab bar (card 356). The task, the garment's shape, the way it is held and closed and the
order of the steps are Dot's (dot-tasks issue 88, draft pull request 89, ``side_route3.py``); this is the same scene for any body.

Four ideal grippers hold the brief at its corners: they take it from a table on touch, carry it to the side of the lifted leg, bring it
under the foot, pull it up between the legs, wrap it, close it left and right, and let go. A tab closes only when its two pads touch, face
each other and hardly move, and opens again above 6 N. The person's trunk and standing leg do not move; the right leg has motors. No
balance, no skin, no robots.
"""
import math

import mujoco
import numpy as np

from assistive_mujoco.envs.agents.human import group_joints
from assistive_mujoco.envs.human_creation import PREFIX, BodySize, add_human, servo_name

NX, NY = 7, 17                                                          # points of the brief across and along
SIDES = ((0, 2), (1, 3))                                                # corners: front right, front left, rear right, rear left of the person
STAND = dict(j_waist_x=-10, j_right_hip_x=-3, j_left_hip_x=-3, j_right_knee=6, j_left_knee=6, j_right_ankle_x=-3, j_left_ankle_x=-3,
             j_right_shoulder_x=25, j_left_shoulder_x=-25, j_right_elbow=-85, j_left_elbow=-85)
USUAL = dict(gender='female', height=1.0, thickness=1.0, lift=0.12, apart=0.0)     # Dot's person
BRIEF = dict(front=0.18, rear=0.19, length=0.68, crotch=0.035)          # half widths and length, m
TOUCH, PAD, TOOL = 0.0005, 0.014, 0.018


def draw(person):
    """Person number ``person``: man or woman, height and thickness (times the usual), how high the foot goes (m), how far each leg stands out (degrees)."""
    r = np.random.default_rng([356, person])
    return dict(gender=str(r.choice(['male', 'female'])), height=r.uniform(0.9, 1.1), thickness=r.uniform(0.85, 1.25), lift=r.uniform(0.08, 0.14), apart=r.uniform(0, 5))


def body_size(who):
    """``who['body'] == 'real'`` (card #375): legs, feet and buttocks with real outlines. The same person: trunk and arms as thick as before, the legs
    follow with 0.8 of it (round mid-thigh then 47 to 64 cm for men, the middle at 80 years and the 95th of 100 of all)."""
    t = who['thickness']
    if who.get('body') == 'real':
        return BodySize(None, t, who['height'], shape='real', legs=1 + 0.8 * (t - 1))
    return None if t == 1 and who['height'] == 1 else BodySize(None, t, who['height'])


def surface(m, d, g):
    """Points on geom ``g``, world frame, close enough together to measure from."""
    kind, size, G = m.geom_type[g], m.geom_size[g], mujoco.mjtGeom
    if kind == G.mjGEOM_MESH:
        k = m.geom_dataid[g]
        p = m.mesh_vert[m.mesh_vertadr[k]:m.mesh_vertadr[k] + m.mesh_vertnum[k]].astype(float)
    else:
        t, a = np.meshgrid(np.linspace(-np.pi / 2, np.pi / 2, 61), np.linspace(0, 2 * np.pi, 72, endpoint=False))
        u = np.c_[(np.cos(t) * np.cos(a)).ravel(), (np.cos(t) * np.sin(a)).ravel(), np.sin(t).ravel()]
        p = u * (size if kind == G.mjGEOM_ELLIPSOID else size[0])
        if kind == G.mjGEOM_CAPSULE:
            p = np.vstack([p + [0, 0, h] for h in (-size[1], size[1])] + [p[abs(p[:, 2]) < 0.05 * size[0]] + [0, 0, h] for h in np.linspace(-size[1], size[1], 9)])
    return p @ d.geom_xmat[g].reshape(3, 3).T + d.geom_xpos[g]


def garment(front, rear, length, crotch):
    y = np.linspace(-length / 2, length / 2, NY)
    w = np.interp(abs(y) / length * 0.68, [0, 0.10, 0.20, 0.34], [crotch, crotch, 0.145, 0.215])
    w = w + np.maximum((abs(y) / length * 0.68 - 0.16) / 0.18, 0) * np.where(y < 0, front - 0.215, rear - 0.215)
    v = np.array([[x * b, a, 0.0] for a, b in zip(y, w) for x in np.linspace(-1, 1, NX)])
    f = [t for j in range(NY - 1) for i in range(NX - 1) for k in [j * NX + i] for t in ([k, k + 1, k + NX + 1], [k, k + NX + 1, k + NX])]
    return v, f


class Scene:
    def __init__(self, who=None, brief=None, leg=True):
        self.who, self.brief, self.leg = {**USUAL, **(who or {})}, {**BRIEF, **(brief or {})}, leg
        self.build()
        self.active, self.taking, self.broken = None, False, set()
        self.events, self.lifted, self.kept = [], 0.0, True
        self.peak = dict(cloth=0.0, tab=0.0, tool=0.0, floor=0.0)
        self.stage_peak, self.stage = {}, ''

    # ---------------------------------------------------------------- the scene
    def cloth(self):
        v, f = garment(**self.brief)
        v = v + [-1.45, 0.07, 0.80]
        self.corner = [0, NX - 1, (NY - 1) * NX, NY * NX - 1]
        grips = ''.join('<body mocap="true" name="gripper%d" pos="%g %g %g"><geom name="tool%d" type="sphere" size="%g" rgba=".95 .65 .12 1" contype="2" conaffinity="9"/></body>'
                        % (i, v[c][0], v[c][1], v[c][2] + 0.12, i, TOOL) for i, c in enumerate(self.corner))
        xml = '''<mujoco><option timestep=".002" integrator="implicitfast" solver="CG" iterations="60"/><worldbody><light pos="0 -1.5 3" dir="0 .2 -1"/>
<geom name="floor" type="plane" size="2 2 .1" rgba=".82 .85 .87 1"/>
<geom name="tabletop" type="box" pos="-1.45 .07 .735" size=".36 %g .025" rgba=".65 .45 .28 1" contype="1" conaffinity="3"/>%s
<flexcomp name="brief" type="direct" dim="2" point="%s" element="%s" radius=".004" mass=".12" rgba=".35 .78 .82 1"><edge equality="true"/>
<contact condim="3" selfcollide="auto" friction=".8" contype="4" conaffinity="5" solref=".025 1"/></flexcomp></worldbody></mujoco>''' % (
            self.brief['length'] / 2 + 0.06, grips, ' '.join('%.6g' % x for x in v.ravel()), ' '.join(map(str, np.ravel(f))))
        s = mujoco.MjSpec.from_string(xml)
        for i, c in enumerate(self.corner):
            b = s.worldbody.add_body(name='pad%d' % i, pos=v[c])
            b.add_freejoint()
            b.add_geom(name='pad%d' % i, type=mujoco.mjtGeom.mjGEOM_SPHERE, size=[PAD, 0, 0], mass=0.008, rgba=[0.95, 0.35, 0.15, 1], contype=8, conaffinity=9)
            b.add_geom(name='back%d' % i, type=mujoco.mjtGeom.mjGEOM_BOX, pos=[0, (-1 if i < 2 else 1) * 0.008, 0], size=[0.020, 0.004, 0.012], mass=0.002, rgba=[0.95, 0.75, 0.2, 1], contype=0, conaffinity=0)
            e = s.add_equality(name='hold%d' % i, type=mujoco.mjtEq.mjEQ_WELD, objtype=mujoco.mjtObj.mjOBJ_BODY, name1='gripper%d' % i, name2='pad%d' % i, active=False)
            e.solref = [0.015, 1]
            e = s.add_equality(name='sewn%d' % i, type=mujoco.mjtEq.mjEQ_CONNECT, objtype=mujoco.mjtObj.mjOBJ_BODY, name1='pad%d' % i, name2='brief_%d' % c, active=True)
            e.solref = [0.018, 1]
        for k, (i, j) in enumerate(SIDES):
            e = s.add_equality(name='latch%d' % k, type=mujoco.mjtEq.mjEQ_CONNECT, objtype=mujoco.mjtObj.mjOBJ_BODY, name1='pad%d' % i, name2='pad%d' % j, active=False)
            e.solref, e.solimp = [0.025, 1], [0.9, 0.95, 0.002, 0.5, 2]
        return s

    def build(self):
        s, w = self.cloth(), self.who
        self.joints = list(group_joints('right_leg'))
        pose = {k: math.radians(x) for k, x in STAND.items()}
        pose['j_right_hip_y'], pose['j_left_hip_y'] = math.radians(w['apart']), -math.radians(w['apart'])
        add_human(s, w['gender'], self.joints, pose=pose, servo_force=40.0, gravcomp=1.0, size=body_size(w))
        chest = s.body(PREFIX + 'chest')
        chest.quat = [math.cos(math.radians(5)), math.sin(math.radians(5)), 0, 0]
        for k in self.joints:
            s.actuator(servo_name(k)).set_to_position(kp=90.0, kv=9.0)
        for g in s.geoms:
            if g.name.startswith(PREFIX):
                g.rgba = [0.40, 0.56, 0.68, 1]
        self.rest = np.array([pose.get(k, 0.0) for k in self.joints])

        def compiled():
            self.m = s.compile()
            self.d = mujoco.MjData(self.m)
            self.adr = np.array([self.m.jnt_qposadr[self.m.joint(PREFIX + k).id] for k in self.joints])
            self.dof = np.array([self.m.jnt_dofadr[self.m.joint(PREFIX + k).id] for k in self.joints])
            self.d.qpos[self.adr] = self.rest
            mujoco.mj_forward(self.m, self.d)
        compiled()
        real = w.get('body') == 'real'
        feet = [self.m.geom(PREFIX + x + '_foot').id for x in ('left', 'right')]
        low = min(surface(self.m, self.d, g)[:, 2].min() if real else self.d.geom_xpos[g][2] - abs(self.d.geom_xmat[g][8]) * self.m.geom_size[g][1] - self.m.geom_size[g][0] for g in feet)
        chest.pos = np.asarray(chest.pos) + [0, 0, 0.003 - low]
        compiled()
        m, d = self.m, self.d
        self.act = np.array([m.actuator(servo_name(k)).id for k in self.joints])
        d.ctrl[self.act] = self.rest
        self.human = np.array([g for g in range(m.ngeom) if m.geom(g).name.startswith(PREFIX) and (m.geom_contype[g] or m.geom_conaffinity[g])])
        self.is_human, self.floor = np.zeros(m.ngeom + 1, bool), m.geom('floor').id
        self.is_human[self.human] = True
        self.bind_cloth()
        self.foot = m.body(PREFIX + 'right_foot').id
        self.foot0 = d.xpos[self.foot].copy()
        mujoco.mj_forward(m, d)
        g = m.geom(PREFIX + 'hips').id
        self.hips, self.hips_r, self.hips_half = d.geom_xpos[g].copy(), float(m.geom_size[g][0]), float(m.geom_size[g][1])
        self.foot_middle = float(d.geom_xpos[feet[1]][1])
        if real:                                                       # the same three numbers with the buttocks: half as deep as the hips at their widest place, and what they are wider
            P = np.vstack([surface(m, d, m.geom(PREFIX + x).id) for x in ('hips', 'right_buttock', 'left_buttock')])
            f = surface(m, d, feet[1])[:, 1]
            self.foot_middle = float((f.min() + f.max()) / 2)
            self.hips[1], self.hips_r = (P[:, 1].min() + P[:, 1].max()) / 2, float(np.ptp(P[:, 1]) / 2)
            self.hips_half = float(max(np.ptp(P[:, 0]) / 2 - self.hips_r, 0.0))
        self.leg_path()

    def bind_cloth(self):
        m, d = self.m, self.d
        self.tool, self.pad = [m.geom('tool%d' % i).id for i in range(4)], [m.geom('pad%d' % i).id for i in range(4)]
        self.padbody = [m.body('pad%d' % i).id for i in range(4)]
        self.hold, self.latch = [m.equality('hold%d' % i).id for i in range(4)], [m.equality('latch%d' % i).id for i in range(2)]
        for i in range(4):
            m.eq_data[m.equality('sewn%d' % i).id, :6] = 0
        mujoco.mj_forward(m, d)
        self.before, self.offset = d.geom_xpos[self.pad].copy(), np.zeros((4, 3))

    def leg_path(self, points=21):
        """The leg's joints for the foot going straight up by ``lift`` and level all the way."""
        m, k = self.m, mujoco.MjData(self.m)
        k.qpos[:] = self.d.qpos
        q, lo, hi = self.rest.copy(), *m.jnt_range[[m.joint(PREFIX + j).id for j in self.joints]].T
        level, self.path, jp, jr = self.d.xmat[self.foot].reshape(3, 3).copy(), [], np.zeros((3, m.nv)), np.zeros((3, m.nv))
        for up in np.linspace(0, self.who['lift'], points):
            for _ in range(60):
                k.qpos[self.adr] = q
                mujoco.mj_kinematics(m, k)
                mujoco.mj_comPos(m, k)
                R = k.xmat[self.foot].reshape(3, 3)
                turn = 0.5 * sum(np.cross(R[:, a], level[:, a]) for a in range(3))
                err = np.r_[self.foot0 + [0, 0, up] - k.xpos[self.foot], 0.15 * turn, 0.02 * (self.rest - q)]
                mujoco.mj_jacBody(m, k, jp, jr, self.foot)
                J = np.vstack([jp[:, self.dof], 0.15 * jr[:, self.dof], 0.02 * np.eye(len(q))])
                q = np.clip(q + np.linalg.solve(J.T @ J + 1e-5 * np.eye(len(q)), J.T @ err), lo + 1e-6, hi - 1e-6)
            self.path.append(q.copy())
        self.path = np.array(self.path)

    # ---------------------------------------------------------------- one step
    def facing(self, i):
        return self.d.xmat[self.padbody[i]].reshape(3, 3)[:, 1] * (1 if i < 2 else -1)

    def grips_and_tabs(self, touching):
        m, d = self.m, self.d
        p = d.geom_xpos[self.pad].copy()
        v, self.before = (p - self.before) / m.opt.timestep, p
        if self.taking:
            for i in range(4):
                e = self.hold[i]
                if d.eq_active[e] or frozenset((self.tool[i], self.pad[i])) not in touching:
                    continue
                apart = p[i] - d.mocap_pos[i]
                if -0.003 <= np.linalg.norm(apart) - PAD - TOOL <= 0.001 and np.linalg.norm(v[i]) < 0.08:
                    m.eq_data[e, :10] = [0, 0, 0, *apart, *d.xquat[self.padbody[i]]]
                    d.eq_active[e], self.offset[i] = True, -apart
                    self.events.append(('taken', i, round(float(d.time), 2)))
        for k, (i, j) in enumerate(SIDES):
            e = self.latch[k]
            if d.eq_active[e]:
                if np.linalg.norm(d.efc_force[(d.efc_type == 0) & (d.efc_id == e)]) > 6:
                    d.eq_active[e] = False
                    self.broken.add(k)
                    self.events.append(('opened', k, round(float(d.time), 2)))
            elif k == self.active and k not in self.broken and frozenset((self.pad[i], self.pad[j])) in touching:
                to = p[j] - p[i]
                gap, to = np.linalg.norm(to) - 2 * PAD, to / max(np.linalg.norm(to), 1e-12)
                if -0.004 <= gap <= 0.001 and min(self.facing(i) @ to, -self.facing(j) @ to) >= 0.60 and np.linalg.norm(v[i] - v[j]) <= 0.08:
                    mid = p[[i, j]].mean(axis=0)
                    for n, b in enumerate((m.eq_obj1id[e], m.eq_obj2id[e])):
                        m.eq_data[e, 3 * n:3 * n + 3] = d.xmat[b].reshape(3, 3).T @ (mid - d.xpos[b])
                    d.eq_active[e] = True
                    self.events.append(('closed', k, round(float(d.time), 2)))

    def forces(self):
        m, d, f, out = self.m, self.d, np.zeros(6), dict(cloth=0.0, tab=0.0, tool=0.0, floor=0.0)
        n = d.ncon
        g, touching = d.contact.geom[:n], set()
        flex = (d.contact.flex[:n] >= 0).any(axis=1)
        human = self.is_human[g].any(axis=1)
        for i in np.flatnonzero(human | (flex & (g == self.floor).any(axis=1)) | (~flex & np.isin(g, self.pad).any(axis=1))):
            a, b = int(g[i][0]), int(g[i][1])
            if not flex[i] and d.contact.dist[i] <= TOUCH:
                touching.add(frozenset((a, b)))
            if human[i] or flex[i]:
                mujoco.mj_contactForce(m, d, i, f)
                x = float(np.linalg.norm(f[:3]))
                if flex[i]:
                    out['cloth' if human[i] else 'floor'] += x
                elif a in self.tool or b in self.tool:
                    out['tool'] += x
                elif a in self.pad or b in self.pad:
                    out['tab'] += x
        return out, touching

    def move(self, name, target, seconds, leg=None, watch=None, turn=None, until=None):
        """The grippers go to ``target`` (or along ``target(u)``: places and directions) in ``seconds``, softly; ``leg`` (from, to) moves the leg along its path meanwhile, ``turn`` the grippers' directions (quaternions); ``until()`` ends it early. False: stopped, ``self.why`` says why."""
        m, d, start, n, turn0 = self.m, self.d, self.d.mocap_pos.copy(), int(round(seconds / self.m.opt.timestep)), self.d.mocap_quat.copy()
        self.stage, top = name, dict(cloth=0.0, tab=0.0, tool=0.0, floor=0.0)
        self.stage_peak[name] = top
        for k in range(n):
            u = (k + 1) / n
            u = u * u * (3 - 2 * u)
            if callable(target):
                d.mocap_pos[:], d.mocap_quat[:] = target(u)
            else:
                d.mocap_pos[:] = start + (target - start) * u
            if turn is not None:
                for i in range(len(turn)):
                    q = turn[i] if turn[i] @ turn0[i] >= 0 else -turn[i]
                    q = turn0[i] + (q - turn0[i]) * u
                    d.mocap_quat[i] = q / np.linalg.norm(q)
            if leg is not None and self.leg:
                x = (leg[0] + (leg[1] - leg[0]) * u) * (len(self.path) - 1)
                d.ctrl[self.act] = [np.interp(x, range(len(self.path)), self.path[:, j]) for j in range(len(self.joints))]
            t = d.time
            mujoco.mj_step(m, d)
            if d.time <= t or not np.isfinite(d.qpos).all():
                self.why = 'unstable'
                return False
            out, touching = self.forces()
            self.grips_and_tabs(touching)
            self.lifted = max(self.lifted, float(d.xpos[self.foot][2] - self.foot0[2]))
            for q, x in out.items():
                top[q], self.peak[q] = max(top[q], x), max(self.peak[q], x)
            if watch is not None and k % 50 == 0:
                watch(self)
            if self.peak['tool'] > 1 or self.peak['cloth'] + self.peak['tab'] > 10 or self.broken:
                self.why = 'gripper on the person' if self.peak['tool'] > 1 else 'tab opened' if self.broken else 'cloth and tabs over 10 N'
                return False
            if self.active is not None and d.eq_active[self.latch[self.active]]:
                return True
            if until is not None and until():
                return True
        return True

    def pads(self):
        return self.d.geom_xpos[self.pad].copy()
