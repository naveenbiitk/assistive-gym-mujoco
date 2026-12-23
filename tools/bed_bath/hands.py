"""Ideal hands: one holds the person's hand, one carries what washes (card #362). No robot yet."""
import math

import mujoco
import numpy as np

import hug
from scene import BED, PREFIX, Bath, frame, quat

FEET = np.array([0.0, -1.0, 0.0])                                      # the person's feet point to -y
LIFT = dict(up=math.radians(70), out=math.radians(90), far=0.80)      # where the hand goes first: above the shoulder, a little outwards, not as far as the arm reaches
STRAIGHT, PULL = math.radians(15), 40.0                                # then it pulls gently until the elbow is as straight as this, or it feels this much weight (N)
SPEED = 0.12                                                           # m/s along the arm
AIM = 7.0                                                              # mmHg, how hard the strips should press
BRAKE = 0.15                                                           # Nm s/rad, of the fingers' motors
ROUND = 0.06                                                           # m, how gently the way turns at the elbow
MOST = 7.5                                                             # N, what the strips may press in total by the robot's own estimate


def ease(u):
    return u * u * (3 - 2 * u)


class Lifted(Bath):
    """A hand takes the person's hand, lifts the arm until it hangs from there like a chain, and lays it down again at the end."""

    def tools(self, s):
        s.worldbody.add_body(name='holder', mocap=True).add_geom(name='holder', type=mujoco.mjtGeom.mjGEOM_SPHERE, size=[0.012, 0, 0], contype=0, conaffinity=0, rgba=[0.95, 0.62, 0.12, 1])
        e = s.add_equality(name='hold', type=mujoco.mjtEq.mjEQ_CONNECT, objtype=mujoco.mjtObj.mjOBJ_BODY, name1='holder', name2=PREFIX + 'right_hand', active=False)
        e.solref = [0.01, 1]
        self.add_washer(s)

    def add_washer(self, s):
        pass

    def bind_tools(self):
        m = self.m
        self.hold = m.equality('hold').id
        m.eq_data[self.hold, :3] = 0
        m.eq_data[self.hold, 3:6] = [0, 0, -self.rh]
        self.holder = m.body('holder').mocapid[0]
        self.d.mocap_pos[self.holder] = self.d.geom_xpos[self.gh]
        self.hand_goal = self.d.geom_xpos[self.gh].copy()
        self.bind_washer()

    def bind_washer(self):
        pass

    def read(self, k):
        super().read(k)
        if self.d.eq_active[self.hold]:
            n = self.d.nefc
            rows = np.flatnonzero((self.d.efc_type[:n] == mujoco.mjtConstraint.mjCNSTR_EQUALITY) & (self.d.efc_id[:n] == self.hold))
            self.hold_now = float(np.linalg.norm(self.d.efc_force[rows]))
            self.hold_peak = max(self.hold_peak, self.hold_now)

    def lift_goal(self):
        S, E, W = self.seen()
        L = np.linalg.norm(S - E) + np.linalg.norm(E - W) + self.rh
        u, o = LIFT['up'], LIFT['out']
        return S + LIFT['far'] * L * np.array([-math.sin(o) * math.cos(u), -math.cos(o) * math.cos(u), math.sin(u)])

    def lift(self, watch=None):
        a, b = self.d.geom_xpos[self.gh].copy(), self.lift_goal()
        self.laid = a
        self.d.mocap_pos[self.holder] = a
        self.d.eq_active[self.hold] = True
        self.path = lambda u: (1 - u) ** 2 * a + 2 * u * (1 - u) * ((a + b) / 2 + [-0.12, 0, 0.2]) + u * u * b
        self.at = self.path
        if not (self.run('the arm is lifted', 4.0, watch) and self.run('the arm comes to rest', 0.5, watch)):
            return False
        u = b - self.seen()[0]
        u, done, k0 = u / np.linalg.norm(u), [0.0, False], self.m.opt.timestep

        def pull(_):
            if not done[1]:
                S, E, W = self.seen()
                self.felt = 0.98 * self.felt + 0.02 * self.hold_now
                done[1] = self.bend() < STRAIGHT or self.felt > PULL
                done[0] += 0.04 * k0
            return b + done[0] * u
        self.felt, self.at = self.hold_now, pull
        if not self.run('it is pulled straight', 3.0, watch):
            return False
        self.up = b + done[0] * u
        self.at = lambda _: self.up
        return self.run('the arm comes to rest', 0.5, watch)

    def bend(self):
        S, E, W = self.seen()
        return math.acos(np.clip((E - S) @ (W - E) / np.linalg.norm(E - S) / np.linalg.norm(W - E), -1, 1))

    def lower(self, watch=None):
        self.at = lambda u: self.path(1 - u) + (self.up - self.path(1.0)) * (1 - u) + [0, 0, 0.004]
        ok = self.run('the arm is laid down', 4.0, watch)
        self.d.eq_active[self.hold] = False
        self.at = None
        return ok and self.run('nobody touches the arm', 1.0, watch)

    at = None

    def control(self, u):
        if self.at is not None:
            self.d.mocap_pos[self.holder] = self.at(ease(min(1.0, u)))
            if u >= 1.0:
                last = self.d.mocap_pos[self.holder].copy()
                self.at = lambda _: last

    # ------------------------------------------------------------- the way along the arm
    def line(self, S, E, W, n=200):
        """The arm's middle line from ``BEYOND`` the wrist to the shoulder, its corner at the elbow rounded: points, directions, thickness, distance along it."""
        beyond = W + (W - E) / np.linalg.norm(W - E) * 0.03
        a, b = np.linalg.norm(E - beyond), np.linalg.norm(S - E)
        s = np.linspace(-0.05, a + b, n)
        raw = lambda q: np.where((q < a)[:, None], beyond + np.clip(q, None, a)[:, None] * (E - beyond) / a, E + np.clip(q - a, 0, None)[:, None] * (S - E) / b)
        P = np.mean([raw(s + o) for o in np.linspace(-ROUND, ROUND, 17)], axis=0)
        T = np.gradient(P, s, axis=0)
        T /= np.linalg.norm(T, axis=1)[:, None]
        r = np.where(s < a, self.muscle(a - s), self.ru)
        return s, P, T, r

    def begin_end(self):
        """How far along the line the washer's middle goes: from the wrist to the armpit."""
        S, E, W = self.seen()
        length = np.linalg.norm(E - W) + 0.03 + np.linalg.norm(S - E)
        return self.FIRST, length - self.armpit - self.SHY

    FIRST, SHY = 0.005, 0.0


class Hug(Lifted):
    """The washing gripper of ``hug.py`` in an ideal hand. It washes the forearm first, lets go, and then the upper arm: a bent elbow would jam it."""
    AT = np.array([-1.2, -0.6, 1.3])
    SIDE = FEET                                                        # the gripper comes from here
    AWAY = 0.22                                                        # m, this far back it is clear of the arm
    TRAIL = 0.015                                                      # m, the strips trail about this much behind the gripper

    def add_washer(self, s):
        self.shape = hug.Shape(hug.size_for(float(s.geom(PREFIX + 'right_upperarm').size[0])))
        s.worldbody.add_body(name='washer', mocap=True, pos=self.AT)
        p = s.worldbody.add_body(name='palm', pos=self.AT, gravcomp=1.0)
        p.add_freejoint()
        p.add_geom(name='palm_weight', type=mujoco.mjtGeom.mjGEOM_BOX, pos=[0, -0.05, 0], size=[0.05, 0.03, 0.05], mass=3.0, contype=0, conaffinity=0, rgba=[0, 0, 0, 0])
        w = s.add_equality(name='carry', type=mujoco.mjtEq.mjEQ_WELD, objtype=mujoco.mjtObj.mjOBJ_BODY, name1='washer', name2='palm')
        w.solref, w.solimp = [0.006, 1], [0.95, 0.99, 0.001, 0.5, 2]
        hug.add(s, p, self.shape, self.AT)
        for k in ('left', 'right'):
            s.body('hug/' + k).gravcomp = 1.0

    def bind_washer(self):
        m = self.m
        self.palm, self.washer = m.body('palm').id, m.body('washer').mocapid[0]
        self.is_tool[[g for g in range(m.ngeom) if m.geom(g).name.startswith('hug/')]] = True
        self.fingers = [(m.joint('hug/' + k).qposadr[0], m.joint('hug/' + k).dofadr[0], m.actuator('hug/' + k).id, side) for k, side in (('left', 1), ('right', -1))]
        self.points = hug.cloth(m)
        self.turn, self.where, self.radius = 0.0, None, self.ru        # turn: how fast the fingers turn, rad/s, + closes
        self.toolgeoms = [g for g in range(m.ngeom) if self.is_tool[g]]
        self.trunk = [g for g in range(m.ngeom) if self.is_human[g] and not self.is_arm[g] and g not in (self.gh, self.gw)]

    def place(self, along, back=0.0):
        """The palm so that the point ``along`` the arm is in its grasp, ``back`` metres before that."""
        s, P, T, r = self.line(*self.seen())
        c, t = (np.array([np.interp(along, s, A[:, i]) for i in range(3)]) for A in (P, T))
        self.radius = float(np.interp(along, s, r))
        R = frame(t, -self.SIDE)
        return c - R[:, 1] * (self.radius + hug.GAP + back), R

    def control(self, u):
        super().control(u)
        d = self.d
        if self.where is not None:
            x, R = self.where(u)
            d.mocap_pos[self.washer], d.mocap_quat[self.washer] = x, quat(R)
        T = min(AIM * 133.322 * self.radius * self.shape.wide, MOST / 8.0)          # the tension that presses with AIM on this thickness; no sensor on the skin
        for q, v, a, side in self.fingers:
            lever, rest = self.shape.lever(self.shape.rest + side * d.qpos[q], self.radius)
            w = -side * d.qvel[v]                                      # how fast the finger closes; the motor brakes it, or it would swing on its strip
            push = T * max(lever, 0.02) - BRAKE * w if self.turn > 0 and rest < 0.004 else 0.4 * (self.turn - w)
            if self.turn > 0:
                push = min(push, T * max(lever, 0.05))
            d.ctrl[a] = -side * float(np.clip(push, -0.3, 0.3))

    def free_until(self, lo, hi):
        """How far up the arm the closed gripper can go without coming nearer than 1 cm to the trunk or the head."""
        k = mujoco.MjData(self.m)
        k.qpos[:] = self.d.qpos
        q = self.m.jnt_qposadr[self.m.body_jntadr[self.palm]]
        pair = np.zeros(6)
        for s in np.arange(hi, lo, -0.01):
            x, R = self.place(s)
            k.qpos[q:q + 3], k.qpos[q + 3:q + 7] = x, quat(R)
            for f, v, a, side in self.fingers:
                k.qpos[f] = side * (self.shape.closed(self.radius) - self.shape.rest)
            mujoco.mj_kinematics(self.m, k)
            if min(mujoco.mj_geomDistance(self.m, k, a, b, 0.05, pair) for a in self.toolgeoms for b in self.trunk) > 0.01:
                return s
        return lo

    def parts(self):
        """The two stretches of the arm, each as (from, to): the forearm from the wrist to the elbow, the upper arm from the armpit to the elbow."""
        S, E, W = self.seen()
        elbow = np.linalg.norm(E - W) + 0.03
        end = elbow + np.linalg.norm(S - E)
        top = self.free_until(elbow + 0.05, end - self.armpit + hug.OFFSET + self.TRAIL)
        return [(0.033, elbow - 0.01), (top, elbow + 0.01)]

    def wash(self, passes=5, watch=None, whole=False):
        first = True
        parts = self.parts()
        if whole:
            parts = [(parts[0][0], parts[1][0])]
        for name, (a, b) in zip(('whole arm',) if whole else ('forearm', 'upper arm'), parts):
            mid = (a + b) / 2
            self.turn = -1.5
            if first:
                x, R = self.place(mid, 0.30)                            # the ideal hand is simply there
                self.d.mocap_pos[self.washer], self.d.mocap_quat[self.washer] = x, quat(R)
                self.teleport(x, R)
                self.where = lambda u: self.place(mid, 0.30 * (1 - ease(u)))
            else:
                self.where = lambda u: self.place(old + (mid - old) * ease(min(1, 2 * u)), self.AWAY * (1 - ease(max(0, 2 * u - 1))))
            if not self.run('it comes to the ' + name, 2.0, watch):
                return False
            self.where, self.turn = (lambda u: self.place(mid)), 1.5
            if not self.run('it closes', 1.5, watch):
                return False
            stops = [mid, a] + [b if n % 2 == 0 else a for n in range(passes - 1)] + [mid]          # every place is passed ``passes`` times
            for n, (p, q) in enumerate(zip(stops, stops[1:])):
                self.heading = 1 if q > p else -1
                self.where = lambda u: self.place(p + (q - p) * ease(u))
                if not self.run('%s, stroke %d' % (name, n), max(0.8, 1.3 * abs(q - p) / SPEED), watch):
                    return False
            self.heading, self.turn, old = 0, -1.5, stops[-1]
            self.where = lambda u: self.place(old)
            if not self.run('it opens', 1.5, watch):
                return False
            self.where = lambda u: self.place(old, self.AWAY * ease(u))
            if not self.run('it leaves the ' + name, 1.0, watch):
                return False
            first = False
        x, R = self.place(old, self.AWAY)
        self.where = lambda u: (x + ease(u) * np.array([-0.4, -0.3, 0]), R)
        return True

    def teleport(self, x, R):
        """Before anything is touched: put the gripper and its cloth at its start."""
        m, d = self.m, self.d
        j = m.body_jntadr[self.palm]
        q = m.jnt_qposadr[j]
        d.qpos[q:q + 3], d.qpos[q + 3:q + 7] = x, quat(R)
        d.qvel[m.jnt_dofadr[j]:m.jnt_dofadr[j] + 6] = 0
        for f, v, a, side in self.fingers:
            d.qpos[f], d.qvel[v] = side * (self.shape.open - self.shape.rest), 0
        hug.carry(m, d, self.points, self.AT, x, R, self.shape)
        mujoco.mj_forward(m, d)

    def go(self, watch=None):
        ok = self.run('the arm lies', 0.5, watch) and self.lift(watch) and self.wash(4, watch) and self.lower(watch)
        return dict(ok=ok, why=self.why, **self.score())
