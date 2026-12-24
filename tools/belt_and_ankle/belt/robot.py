"""The belt put on by a robot instead of ideal hands: one Franka Panda beside the wheelchair holds the wrap gripper of ``gripper.py`` by its boom.

Every motor has a real limit: the arm's joints 87 and 12 N m (Franka's own), each of the gripper's eight hinges 3 N m (a servo of about 80 g). The belt hangs on eight
spring-loaded prongs with a magnet at each end; the magnets let go when the belt is tight, or when it pulls them with more than MAGNET newtons. The arm, the boom and the links press on the person, the chair and the belt like
any other body. Not real: nothing bends that is stiff in reality, the robot knows the person's shape and pose, sees the trunk
sway without error (0.1 s late), and starts with the belt already on the gripper."""
import mujoco
import numpy as np
from scipy.interpolate import PchipInterpolator

import gripper as G
from assistive_mujoco.core.scene import load_asset_spec
from scene import FINER, HELD, KEYS, NEXT, NX, NY, STATIONS, Scene, TOOL, unit

LINK, PRONG_KG, BOOM_KG, HINGE = 0.085, 0.010, 0.16, 3.0               # kg of a link with its motor, of a sprung prong, of the boom; N m
FAR = 0.90                                                             # it comes in from this far to the side, m
ARM = ['arm_panda_joint%d' % k for k in range(1, 8)]
LET = {8: 6.0, 6: 6.0, 4: 10.0, 2: 12.0}                                    # N in the strap when the next two magnets let go, by how many still hold
MAGNET = 4.0                                                           # N, what the two magnets of a prong hold together
LAG = 0.07                                                             # s, how long the arm takes to follow its orders
LATE = 0.1                                                             # s
SOFT = 0.8                                                             # N m, the hinges while the strap is pulled tight
KP, KV, TOP = (3000, 3000, 2500, 2500, 900, 900, 500), (220, 220, 160, 160, 50, 50, 25), (87, 87, 87, 87, 12, 12, 12)
BASE = dict(pos=(-1.125, 0.617, 0.664), yaw=-0.159, mount=1.5708, q=(-1.247, 0.232, -0.291, -2.172, 1.528, 1.442, -0.830))      # found with base.py for four practice people; the same for everybody


def turn(a, axis):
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


class RobotScene(Scene):
    robot = True
    turned = (np.sqrt(0.5), -np.sqrt(0.5), 0, 0)

    def __init__(self, who, belt, P, base=None):
        self.P, self.base = P, {**BASE, **(base or {})}
        self.far = self.base.get('far', FAR)
        super().__init__(who, belt)
        far = np.abs(np.diff(P, axis=0) * [0.4, 0.3, 0.2, 0.1, 0.5, 1, 1]).sum(axis=1) + 0.002      # about how far things move in each step, m: the same speed all the way
        self.clock = np.r_[0, np.cumsum(far)] / far.sum()
        self.knots = PchipInterpolator(self.clock, P)
        self.ready()

    # ------------------------------------------------------------- the scene
    def start(self):
        *_, tilt, y, z = self.P[0]
        self.turned = tuple(times(turn(tilt, (1, 0, 0)), turn(-np.pi / 2, (1, 0, 0))))
        v = np.array([[u, 0, -w] for u, q in zip(self.along, self.across) for w in q])
        return G.turned(v, tilt) + [-self.far, y, z]

    def fit(self, s):
        T, A = mujoco.mjtGeom, s.worldbody
        b, half, step = self.base, self.belt['width'] / 2, self.belt['length'] / (NX - 1)
        self.top = half + G.ABOVE
        x, y, z = b['pos']
        A.add_geom(name='robot_stand', type=T.mjGEOM_BOX, size=[0.09, 0.09, z / 2], pos=[x, y, z / 2], rgba=[.35, .38, .42, 1], contype=1, conaffinity=1)
        arm = load_asset_spec('panda/panda.xml')
        arm.delete(arm.body('panda_hand'))
        s.attach(arm, prefix='arm_', frame=A.add_frame(pos=[x, y, z], quat=turn(b['yaw'], (0, 0, 1))))
        for n, top in zip(ARM, TOP):
            j = s.joint(n)
            j.armature, j.actgravcomp, j.actfrcrange = 0.1, 1, [-top, top]
        flange = s.body('arm_panda_link8')
        # the gripper's own frame, seen from the flange: the flange looks along the gripper's x
        q = times(turn(b['mount'], (0, 0, 1)), turn(-np.pi / 2, (0, 1, 0)))
        R = np.zeros(9)
        mujoco.mju_quat2Mat(R, q)
        up = self.top + G.BOOM_UP
        g = flange.add_body(name='grip', pos=R.reshape(3, 3) @ np.array([G.REACH, -G.BEHIND, -up]), quat=q)
        kw = dict(contype=1, conaffinity=1, friction=[0.3, 0.005, 0.0001])
        grey, dark = [.55, .58, .62, 1], [.20, .22, .25, 1]
        g.add_geom(name='boom', type=T.mjGEOM_CAPSULE, size=[G.BOOM, 0, 0], fromto=[-G.REACH + 0.01, G.BEHIND, up, 0, G.BEHIND, up], mass=BOOM_KG, rgba=dark, **kw)
        g.add_geom(name='boom_plate', type=T.mjGEOM_CYLINDER, size=[0.032, 0.005, 0], pos=[-G.REACH + 0.005, G.BEHIND, up], quat=turn(np.pi / 2, (0, 1, 0)), mass=0.05, rgba=grey, **kw)
        g.add_geom(name='boom_pin', type=T.mjGEOM_CAPSULE, size=[0.007, 0, 0], fromto=[0, G.BEHIND, self.top, 0, G.BEHIND, up], mass=0.02, rgba=dark, contype=0, conaffinity=0)
        self.hinges, self.links, col = [], [], {}
        for sign in (1, -1):
            body = g
            for k in range(4):
                body = body.add_body(name='link%d%s' % (k, 'lr'[sign > 0]), pos=[0 if k == 0 else sign * 3 * step, 0, 0])
                n = 'hinge%d%s' % (k, 'lr'[sign > 0])
                body.add_joint(name=n, type=mujoco.mjtJoint.mjJNT_HINGE, axis=[0, 0, -sign], range=[-6, 115], armature=0.002, damping=0.05, actfrcrange=[-HINGE, HINGE])
                self.hinges.append(n)
                body.add_geom(name='tube%d%s' % (k, 'lr'[sign > 0]), type=T.mjGEOM_CAPSULE, size=[G.BAR, 0, 0], fromto=[0, G.BEHIND, self.top, sign * 3 * step, G.BEHIND, self.top], mass=LINK, rgba=grey, **kw)
                self.links.append(body.name)
                for c in STATIONS:
                    d = sign * (c - 12) - 3 * k
                    if 0 < d <= 3:
                        w = self.across[c][-1]
                        p = body.add_body(name='prong%d' % c, pos=[sign * d * step, 0, 0])
                        p.add_joint(name='slide%d' % c, type=mujoco.mjtJoint.mjJNT_SLIDE, axis=[0, -1, 0], range=[0, 0.035], stiffness=60, damping=2.0, armature=0.002)
                        p.add_geom(name='rod%d' % c, type=T.mjGEOM_CAPSULE, size=[G.PRONG, 0, 0], fromto=[0, G.BEHIND, -w, 0, G.BEHIND, self.top], mass=PRONG_KG, rgba=dark, contype=0, conaffinity=0)
                        col[c] = p, w
        s.add_exclude(bodyname1='link0l', bodyname2='link0r')
        for i, v in enumerate(HELD):
            c, j = divmod(v, NY)
            p, w = col[c]
            h = p.add_body(name='hand%d' % i, pos=[0, 0.009, w if j == 0 else -w])
            h.add_geom(name='tool%d' % i, type=T.mjGEOM_CYLINDER, size=[0.008, 0.004, 0], quat=turn(np.pi / 2, (1, 0, 0)), mass=0.002, rgba=[.97, .63, .12, 1], contype=0, conaffinity=0)
        for k, n in enumerate(ARM + self.hinges):
            kp, kv, top = (KP[k], KV[k], TOP[k]) if k < 7 else (45, 2.0, HINGE)
            a = s.add_actuator(name='m_' + n, target=n, trntype=mujoco.mjtTrn.mjTRN_JOINT)
            a.set_to_position(kp=kp, kv=kv)
            a.forcerange, a.forcelimited = [-top, top], True

    def ready(self):
        """Joint numbers, the belt on its magnets, and the arm's way there and back."""
        m, d = self.m, self.d
        self.arm = np.array([m.joint(n).id for n in ARM])
        self.aq, self.av = m.jnt_qposadr[self.arm], m.jnt_dofadr[self.arm]
        hinge = np.array([m.joint(n).id for n in self.hinges])
        self.hq, self.hv = m.jnt_qposadr[hinge], m.jnt_dofadr[hinge]
        self.grip = m.body('grip').id
        self.slides = np.array([m.jnt_qposadr[m.joint('slide%d' % c).id] for c in STATIONS])
        self.mine = np.zeros(m.ngeom + 1, bool)
        for g in range(m.ngeom):
            n = m.body(m.geom_bodyid[g]).name
            self.mine[g] = n.startswith(('arm_', 'grip', 'link', 'prong')) or n.startswith('hand') and not n.startswith('handle') or m.geom(g).name == 'robot_stand'
        bodies = [b for b in range(m.nbody) if m.body(b).name.startswith(('arm_', 'grip', 'link', 'prong', 'hand')) and not m.body(b).name.startswith('handle')]
        soft = [g for g in range(m.ngeom) if m.geom(g).name.startswith(('rod', 'tool'))]     # the prongs and magnets press on the person and the chair, not on the belt they carry
        m.geom_contype[soft], m.geom_conaffinity[soft] = 32, 0
        m.geom_conaffinity[np.r_[self.limbs, self.pieces]] |= 32
        for g in range(m.ngeom):                                       # MuJoCo looks at the bodies first
            m.body_contype[m.geom_bodyid[g]] |= m.geom_contype[g]
            m.body_conaffinity[m.geom_bodyid[g]] |= m.geom_conaffinity[g]
        self.links = np.array([m.body(n).id for n in self.links])
        m.body_gravcomp[bodies] = 1
        self.load = (self.belt['mass'] + 0.12) / m.body_mass[self.links].sum()      # the arm knows what the belt weighs
        m.body_gravcomp[self.links] = 1 + self.load
        step = self.belt['length'] / (NX - 1)
        for i, (v, w) in enumerate(zip(HELD, NEXT)):
            (c, j), (c2, _) = divmod(v, NY), divmod(w, NY)
            m.eq_data[self.hold[i], :6] = [0, -0.009, 0, 0, 0, 0]
            z = -self.across[c][j], -self.across[c2][j]
            m.eq_data[self.wide[i], :6] = [(c2 - c) * step, -0.009, z[1] - z[0], 0, 0, 0]
        d.eq_active[np.r_[self.hold, self.wide]] = True
        self.grips, self.pull = np.array([[self.hold[2 * i], self.hold[2 * i + 1], self.wide[2 * i], self.wide[2 * i + 1]] for i in range(len(STATIONS))]), np.zeros(len(STATIONS))
        self.table()
        d.qpos[self.aq] = self.Q[0]
        d.ctrl[:7] = self.Q[0]
        d.ctrl[7:] = 0
        self.want, self.seen, self.gain, self.follow = d.ctrl.copy(), [], 0.0, 0.0
        mujoco.mj_forward(m, d)
        self.most, self.touched = np.zeros(7), set()
        self.peak = dict.fromkeys(KEYS + ('robot', 'robot_chair'), 0.0)
        self.most_hinge = 0.0
        self.feel, self.force, self.felt, self.give, self.most_give = False, np.zeros(3), np.zeros(3), np.zeros(3), 0.0      # what the coupling's force sensor feels, and how far the gripper has given way, m
        self.rng = np.random.default_rng([372, int(1e6 * self.waist)])

    # ------------------------------------------------------------- where the arm has to be
    def where(self, q, x):
        *_, tilt, y, z = q
        return np.array([x, y, z]), turn(tilt, (1, 0, 0))

    def solve(self, q, pos, quat, rest, tries=60):
        m, k = self.m, self.k
        e, Jp, Jr, R = np.zeros(6), np.zeros((3, m.nv)), np.zeros((3, m.nv)), np.zeros(4)
        lo, hi = m.jnt_range[self.arm].T
        for _ in range(tries):
            k.qpos[self.aq] = q
            mujoco.mj_kinematics(m, k)
            mujoco.mj_comPos(m, k)
            e[:3] = pos - k.xpos[self.grip]
            inv = k.xquat[self.grip] * [1, -1, -1, -1]
            mujoco.mju_mulQuat(R, np.asarray(quat, float), inv)
            mujoco.mju_quat2Vel(e[3:], R, 1.0)
            mujoco.mj_jacBody(m, k, Jp, Jr, self.grip)
            J = np.vstack([Jp, Jr])[:, self.av]
            inverse = J.T @ np.linalg.inv(J @ J.T + 1e-5 * np.eye(6))
            dq = inverse @ e + (np.eye(7) - inverse @ J) @ (0.05 * (rest - q))
            if np.abs(e).max() < 1e-4 and np.abs(dq).max() < 2e-3:
                break
            q = np.clip(q + np.clip(dq, -0.2, 0.2), lo + 0.02, hi - 0.02)
        return q, float(np.abs(e).max())

    def table(self, n=90):
        """The arm's joints for the way in (x from -far to 0) and round the waist."""
        self.k = mujoco.MjData(self.m)
        self.k.qpos[:] = self.d.qpos
        self.k.mocap_pos[:], self.k.mocap_quat[:] = self.d.mocap_pos, self.d.mocap_quat
        self.X = np.r_[np.linspace(-self.far, 0, 25), np.zeros(n)]
        self.U = np.r_[np.zeros(25), np.linspace(0, 1, n)]
        rest = np.array(self.base['q'])
        self.off_by, out = 0.0, {}
        middle, e = self.solve(rest.copy(), *self.where(self.knots(0), self.X[12]), rest, 400)
        for ks in (range(12, -1, -1), range(13, len(self.X))):         # from the middle of the way in, backwards and forwards
            q = middle
            for k in ks:
                q, e = self.solve(q, *self.where(self.knots(self.U[k]), self.X[k]), rest)
                self.off_by = max(self.off_by, e)
                out[k] = q
        self.Q = np.array([out[k] for k in range(len(self.X))])

    def angles_at(self, u):
        return np.r_[self.knots(u)[0], np.diff(self.knots(u)[:4])]

    def goal(self, x=None, u=None):
        """What the motors are told: on the way in (``x`` 0 to 1) or round the waist (``u`` 0 to 1)."""
        if x is not None:
            i, a = x * 24, self.angles_at(0)
        else:
            i, a = 25 + u * (len(self.Q) - 26), self.angles_at(u)
        k = min(int(i), len(self.Q) - 2)
        return np.r_[self.Q[k] + (i - k) * (self.Q[k + 1] - self.Q[k]), a, a]

    def steer(self, u, to):
        """The motors' orders for this moment. The gripper also follows the person's trunk when it sways, as a camera would see it, LATE seconds late."""
        m, d = self.m, self.d
        if to is not None:
            self.want = to(u)
        self.seen.append((d.mocap_pos[self.root] - self.root0)[:2].copy())
        self.gain += np.clip(self.follow - self.gain, -m.opt.timestep, m.opt.timestep)
        if len(self.seen) % (10 * FINER) == 1:
            Jp, Jr = np.zeros((3, m.nv)), np.zeros((3, m.nv))
            mujoco.mj_jacBody(m, d, Jp, Jr, self.grip)
            J = np.vstack([Jp, Jr])[:, self.av]
            self.across_to_joints = (J.T @ np.linalg.inv(J @ J.T + 1e-4 * np.eye(6)))[:, :3]
        if self.k_feel and len(self.seen) % (5 * FINER) == 1:
            self.yield_()
        d.ctrl[:] = self.want
        k = max(len(self.seen) - 1 - int(LATE / m.opt.timestep), 0)
        now, before = self.seen[k], self.seen[max(k - 25 * FINER, 0)]          # where the trunk was, and 0.05 s before that: where will it be when the arm gets there?
        d.ctrl[:7] += self.across_to_joints @ self.give
        d.ctrl[:7] += self.gain * self.across_to_joints[:, :2] @ (now + (now - before) / (25 * FINER * m.opt.timestep) * (LATE + LAG))
        return None, None

    k_feel, magnet, lets, most_far = False, MAGNET, 1.0, 0.05
    GIVES_WAY = ('in behind the back', 'round the waist', 'close the buckle', 'open', 'back round the waist', 'out')

    def yield_(self, step=0.01):
        """As in card 376: the gripper touches the person, a force sensor in its coupling feels it (error 1 N), and it goes on more slowly and moves away from the touch until that is gone."""
        if self.stage not in self.GIVES_WAY:
            self.pace, self.felt[:] = 1.0, 0
            self.give = self.give * (1.0 if self.stage in ('tighten', 'down to the waist') else 0.98)
            return
        self.felt += 0.2 * (self.force + self.rng.normal(size=3) - self.felt)      # over about 0.05 s
        f = float(np.linalg.norm(self.felt))
        self.pace = float(np.clip(1 - (f - 2.0) / 4.0, 0, 1))
        if f > 2.0:
            self.give = self.give + self.felt / f * min(0.04 * (f - 2.0), 0.10) * step
            self.give = self.give * min(1.0, self.most_far / np.linalg.norm(self.give))
        else:
            self.give = self.give * self.keep
        self.most_give = max(self.most_give, float(np.linalg.norm(self.give)))

    keep = 1.0

    # ------------------------------------------------------------- what is measured
    def forces(self):
        out = super().forces()
        m, d, f, n = self.m, self.d, np.zeros(6), self.d.ncon
        g = d.contact.geom[:n]
        mine, human, chair = self.mine[g].any(axis=1), self.is_human[g].any(axis=1), (self.is_chair[g] | (g == self.floor)).any(axis=1)
        x = [0.0, 0.0]
        if self.k_feel:                                                # all that the person and the chair do to the gripper and to the belt it carries
            held, F, total = d.eq_active[self.hold].any(), np.zeros(3), np.zeros(3)
            ours = mine | held & ((d.contact.flex[:n] >= 0).any(axis=1) | self.is_hard[g].any(axis=1))
            for i in np.flatnonzero(ours & (human | chair)):
                mujoco.mj_contactForce(m, d, i, f)
                mujoco.mju_mulMatTVec(F, d.contact.frame[i].reshape(3, 3), f[:3])
                total += F if g[i][0] >= 0 and (self.is_human | self.is_chair)[g[i][0]] else -F
            self.force = total
        for i in np.flatnonzero(mine & (human | chair)):
            mujoco.mj_contactForce(m, d, i, f)
            x[int(chair[i])] += float(np.linalg.norm(f[:3]))
            if not chair[i] and np.linalg.norm(f[:3]) > self.most_touch:
                self.most_touch, self.touch = float(np.linalg.norm(f[:3])), ' on '.join(m.geom(int(k)).name if k >= 0 else 'belt' for k in sorted(g[i], key=lambda k: self.is_human[k]))
            if np.linalg.norm(f[:3]) > 3 and len(self.touched) < 6:
                self.touched.add((self.stage, *(m.geom(k).name if k >= 0 else 'belt' for k in g[i])))
        out['robot'], out['robot_chair'] = x
        if not self.loose and d.eq_active[self.hold].any():            # a magnet holds no more than MAGNET newtons
            row = np.isin(d.efc_type, 0) & np.isin(d.efc_id, self.grips.ravel())
            ids, F = d.efc_id[row], d.efc_force[row]
            pull = np.array([np.linalg.norm(F[np.isin(ids, e)].reshape(-1, 3).sum(axis=0)) for e in self.grips])
            self.pull += 0.1 / FINER * (pull - self.pull)                      # over about 0.02 s
            for e in self.grips[self.pull > self.magnet]:
                d.eq_active[e] = False
        self.most = np.maximum(self.most, np.abs(d.qfrc_actuator[self.av]))
        self.most_hinge = max(self.most_hinge, float(np.abs(d.qfrc_actuator[self.hv]).max()))
        for k in ('robot', 'robot_chair'):                             # all the time, not only until the buckle is closed
            self.peak[k] = max(self.peak[k], out[k])
        self.now = out
        return out

    def clearances(self):
        """Nothing goes through anything here, so there is nothing to look for: the forces show it."""
        self.near_now = 9.0

    # ------------------------------------------------------------- what it does
    def shut(self):
        """The hinges' angles that press the two ends together: bent a little further than where they meet."""
        a = self.P[-1][:4]
        k = 1 + 0.02 / (self.belt['length'] / 4 * (np.sin(a) * a).sum())
        return np.r_[a[0] * k, np.diff(a * k)]

    def tighten(self, until, most=0.30, speed=0.03, watch=None):
        """A small motor in the buckle winds the strap in until it is ``until`` newtons tight. The prongs give way on their springs. Each time the strap pulls hard enough (LET), the magnets of
        the next two prongs let go, from the front to the back, so that the rest still carries the belt; also those whose spring is at its end."""
        m, d, force, last = self.m, self.d, 0.0, -1.0
        while self.short < most and (force < until or d.eq_active[self.hold].any()):
            self.short += speed * 0.1
            m.eq_data[self.plate, 0] -= speed * 0.1 / 2
            m.eq_data[self.plate, 3] += speed * 0.1 / 2
            if not self.move('tighten', 0.1, watch=watch):
                return False
            force += 0.4 * (self.tension - force)
            on = [i for i in range(len(STATIONS)) if d.eq_active[self.hold[2 * i]]]
            off = [i for i in on if d.qpos[self.slides[i]] > 0.03]
            if on and force > self.lets * LET.get(len(on), 28.0) and d.time - last > 0.25:
                off += [on[0], on[-1]]
                last = d.time
            for i in off:
                d.eq_active[np.r_[self.hold[2 * i:2 * i + 2], self.wide[2 * i:2 * i + 2]]] = False
            if off:
                self.m.body_gravcomp[self.links] = 1 + self.load * d.eq_active[self.hold].mean()
        return self.move('tighten', 0.3, watch=watch)

    def soften(self, share):
        """How stiffly the arm keeps its place: 1 as usual, less while the belt is pulled tight, so that the gripper follows the person instead of pressing."""
        m, k = self.m, np.arange(7)
        m.actuator_gainprm[k, 0], m.actuator_biasprm[k, 1], m.actuator_biasprm[k, 2] = np.array(KP) * share, -np.array(KP) * share, -np.array(KV) * share

    def off(self):
        return None

    def let_go(self):
        super().let_go()
        self.m.body_gravcomp[self.links] = 1


def robotic(s, more=None, watch=None):
    more, last = more or {}, s.clock[-5]
    s.k_feel = bool(more.get('feel'))
    s.magnet, s.lets, s.most_far = more.get('magnet', MAGNET), more.get('lets', 1.0), more.get('far', 0.05)
    if s.k_feel:
        s.soften(0.5)
    if not s.move('settle', 0.5, watch=watch) or not s.move('in behind the back', more.get('in', 5.0), lambda u: s.goal(x=u), watch=watch):
        return None
    s.follow = 0.5                                                     # half of it, so that it stays as far from the chair as from the person
    if not s.move('round the waist', more.get('round', 10.0), lambda u: s.goal(u=u * last), watch=watch):
        return None
    s.follow = 1.0
    s.closing, more_bent = True, np.r_[np.zeros(7), np.tile(s.shut() - s.angles_at(1), 2)]
    tips = [G.turned(np.c_[G.chain(s, s.knots(u)[:4])[0], np.zeros(NX)], s.knots(u)[4])[[0, -1]] + [0, *s.knots(u)[5:]] for u in np.linspace(last, 1, 5)]
    far = np.linalg.norm(np.diff(tips, axis=0), axis=2).sum(axis=0).max() + 0.01
    at = [0.0]

    def closer(u):
        at[0] = u
        return s.goal(u=last + (1 - last) * u) + more_bent * u
    ok = s.move('close the buckle', max(2.0, 1.5 * far / 0.04), closer, watch=watch) and (s.d.eq_active[s.buckle] or s.move('close the buckle', 0.5, watch=watch))
    s.closing = False
    if not ok or not s.d.eq_active[s.buckle]:
        s.why = s.why or 'the buckle did not close %s' % getattr(s, 'last_try', '')
        return None
    s.m.actuator_forcerange[7:] = -SOFT, SOFT                          # the buckle holds the fingers together now, so they may be soft
    held = s.want.copy()                                               # it often closes before the arm is where it wants to be, at the waist: go on down there
    if at[0] < 0.98 and not s.move('down to the waist', 1.5, lambda u: np.r_[s.goal(u=last + (1 - last) * (at[0] + (1 - at[0]) * u))[:7], held[7:]], watch=watch):
        return None
    s.soften(more.get('soft', 0.5))
    snug = more.get('snug')                                            # N: only so tight while the gripper is there; the motor in the buckle does the rest when the robot has gone
    if not s.tighten(snug or more.get('tight', 30.0), watch=watch):
        return None
    s.let_go()
    s.want[:7] += s.d.qpos[s.aq] - s.d.ctrl[:7]                                      # stiff again, from where it is now
    s.soften(0.5 if s.k_feel else 1)
    s.m.actuator_forcerange[7:] = -HINGE, HINGE
    c = s.want.copy()
    if not s.move('let go', 0.5, watch=watch) or not s.move('open', 1.5, lambda u: c + (s.goal(u=1) - c) * u, watch=watch):
        return None
    s.follow = 0.5
    if not s.move('back round the waist', more.get('round', 10.0) * 0.7, lambda u: s.goal(u=1 - u), watch=watch):
        return None
    s.follow = 0.0
    if not s.move('out', 4.0, lambda u: s.goal(x=1 - u), watch=watch):
        return None
    if snug and not s.tighten(more.get('tight', 30.0), watch=watch):
        return None
    from steps import finish
    return finish(s, None, watch, 0.0, more.get('pull', 150.0))
