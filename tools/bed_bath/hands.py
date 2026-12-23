"""Ideal hands: one holds the person's hand, one carries what washes (card #362). No robot yet."""
import math

import mujoco
import numpy as np

import hug
from scene import BED, EDGE, PREFIX, SETTLE, Bath, cross, frame, quat

FEET = np.array([0.0, -1.0, 0.0])                                      # the person's feet point to -y
FAR = 0.80                                                             # where the hand goes first: above the shoulder, a little outwards, not as far as the arm reaches
BROAD = 1.22, 1.10                                                     # a person more than so many times as thick as the usual one counts as very broad; and one whose elbow can be straightened
HOLDS = [(55, 95), (62, 95), (48, 95)]                                 # degrees, how far up and out the arm can be held; the first is right for most
LOWER = [(40, 95), (55, 95), (48, 95)]                                 # beside a high chest there is more room at the armpit when the arm is held lower
RISE, NEARER = 0.7, 0.9                                                 # the lift: the hand first goes up for this share of the way, then to this share of the arm's length
STRAIGHT, PULL, MORE = math.radians(15), 50.0, 20.0                    # then it pulls gently until the elbow is as straight as this, or it feels this force, or for a heavy arm this much more than its weight (N)
GENTLE = 400.0                                                         # N/m: the soft mount between gripper and hand
DAMP, TWIST, DAMP_TWIST = 25.0, 10.0, 0.3                              # Ns/m, Nm/rad, Nm s/rad: of the soft mount
TICK = 5                                                               # physics steps
TAUT = 0.01                                                            # m: on the way down the hand pulls the arm this far beyond its length, against its own spring
SUPPORT = 3.0                                                          # how late (3: in the last third) the hand stops carrying the weight on the way down
SIDE = 10.0                                                            # N: sideways it leads a bent arm no harder than this on the way down
LAYS, TURNS = (5.0, 7.0), 0.55                                         # s, to lay down an arm, and a bent one; the share of it before the forearm turns down
OVER = 20.0                                                            # N: with so much more than its weight it leads the arm down at most
FOLDED = math.radians(35)                                              # an elbow that is still so bent when the arm hangs from the hand stays bent
RAISED = 0.15                                                          # m: so far the elbow is lifted over the bed on its way back to where it lay, for a very broad person
INWARD = 0.7                                                           # share of the way down from which on the hand comes nearer to the shoulder again, if the arm did not lie straight
LIGHT = 0.010                                                          # m: on the way up the soft cuff is never pushed further than this towards the shoulder
STIFF = 1000.0                                                         # N/m: the soft cuff round the person's hand
LOOSE = 0.2                                                            # rad
ROUNDS = 2                                                             # from the wrist to the armpit and back, each way round
SPEED = 0.12                                                           # m/s along the arm
RUB, TIGHT = 2.5 * 5 * 133.322 * 0.02, 1.30                            # N/m, pressure times width of the band: 2.5 times what one wipe needs; N, but never tighter than this
ROLL = math.radians(25)                                                # the gripper also turns about the limb, this far to both sides
LEAN_AT = (0.27, 0.17)                                                 # m from the shoulder: from here on the gripper leans, and fully
BRAKE = 0.02                                                           # Nm s/rad, of the finger's motor
ROUND, SWING = 0.020, 0.045                                            # m, how gently the way turns at the elbow, and the gripper with it
SPARE, BENT = 0.45, (50, 75)                                           # share, degrees: from the first bend on, and fully at the second
SLACK = 0.010                                                          # m: the band is loose when the finger could close this much further (by its own reckoning)
LAG = 0.02                                                             # s, over which the force at the band's root is averaged


def broad(who):
    """Is this someone with a high chest beside the arm? Then the arm is held lower and the washing robot stands further out."""
    return who['thickness'] > BROAD[0 if who['bent'] else 1]


def ease(u):
    return u * u * (3 - 2 * u)


def hand(s, name, pos, size):
    """An ideal hand: a weight of 3 kg that is led along its way (``name`` is the point that leads it, ``name`` + _flange the weight)."""
    s.worldbody.add_body(name=name, mocap=True, pos=pos)
    f = s.worldbody.add_body(name=name + '_flange', pos=pos, gravcomp=1.0)
    f.add_freejoint()
    f.add_geom(name=name, type=mujoco.mjtGeom.mjGEOM_BOX, pos=[0, -0.05, 0], size=size, mass=3.0, contype=0, conaffinity=0, rgba=[0.95, 0.62, 0.12, 1])
    w = s.add_equality(name=name, type=mujoco.mjtEq.mjEQ_WELD, objtype=mujoco.mjtObj.mjOBJ_BODY, name1=name, name2=name + '_flange')
    w.solref, w.solimp = [0.004, 1], [0.9999, 0.9999, 0.001, 0.5, 2]     # stiff: an ideal hand does not give way, its soft mount does
    return f


def about(axis, a):
    q, R = np.zeros(4), np.zeros(9)
    mujoco.mju_axisAngle2Quat(q, axis, a)
    mujoco.mju_quat2Mat(R, q)
    return R.reshape(3, 3)


class Lifted(Bath):
    """A hand takes the person's hand, lifts the arm until it hangs from there like a chain, and lays it down again at the end."""

    def tools(self, s):
        self.soft_cuff(self.carrier(s, 'holder', self.HOLD_AT, [0.02, 0.02, 0.02]))
        e = s.add_equality(name='hold', type=mujoco.mjtEq.mjEQ_CONNECT, objtype=mujoco.mjtObj.mjOBJ_BODY, name1='cuff', name2=PREFIX + 'right_hand', active=False)
        e.solref = [0.01, 1]
        self.add_washer(s)

    HOLD_AT = np.array([-1.0, 1.2, 1.3])
    carrier = staticmethod(hand)                                       # what carries the cuff and the gripper

    def soft_cuff(self, flange):
        """What holds the person's hand gives way like a spring in every direction."""
        c = flange.add_body(name='cuff', gravcomp=1.0)
        for i, ax in enumerate(np.eye(3)):
            c.add_joint(name='cuff_%d' % i, type=mujoco.mjtJoint.mjJNT_SLIDE, axis=ax, stiffness=[STIFF, 0, 0], damping=[40.0, 0, 0])
        c.add_geom(name='cuff', type=mujoco.mjtGeom.mjGEOM_SPHERE, size=[0.012, 0, 0], mass=0.15, contype=0, conaffinity=0, rgba=[0.95, 0.62, 0.12, 1])

    def add_washer(self, s):
        pass

    def bind_tools(self):
        m = self.m
        self.hold = m.equality('hold').id
        m.eq_data[self.hold, :3] = 0
        m.eq_data[self.hold, 3:6] = [0, 0, -self.rh]
        self.bind_holder()
        self.bind_washer()

    def bind_holder(self):
        m, d = self.m, self.d
        self.holder, q = m.body('holder').mocapid[0], m.jnt_qposadr[m.body_jntadr[m.body('holder_flange').id]]
        d.mocap_pos[self.holder] = d.qpos[q:q + 3] = d.geom_xpos[self.gh]

    def bind_washer(self):
        pass

    def grip(self, x, watch):
        """Take the person's hand, which is at ``x``. The ideal hand is simply there."""
        m, d = self.m, self.d
        self.hold_to(x)
        q = m.jnt_qposadr[m.body_jntadr[m.body('holder_flange').id]]
        d.qpos[q:q + 7], d.qpos[[m.joint('cuff_%d' % i).qposadr[0] for i in range(3)]] = [*x, 1, 0, 0, 0], 0
        d.eq_active[self.hold] = True
        mujoco.mj_forward(m, d)
        return True

    def let_go(self, watch):
        self.d.eq_active[self.hold] = False
        self.at = None
        return self.run('nobody touches the arm', 1.0, watch)

    def read(self, k):
        super().read(k)
        if self.d.eq_active[self.hold]:
            n = self.d.nefc
            rows = np.flatnonzero((self.d.efc_type[:n] == mujoco.mjtConstraint.mjCNSTR_EQUALITY) & (self.d.efc_id[:n] == self.hold))
            self.hold_now = float(np.linalg.norm(self.d.efc_force[rows]))
            self.hold_peak = max(self.hold_peak, self.hold_now)

    def directions(self):
        return LOWER if broad(self.who) else HOLDS

    def lift_goal(self):
        S, E, W = self.seen()
        self.long = L = np.linalg.norm(S - E) + np.linalg.norm(E - W) + self.rh
        u, o = np.radians(self.directions()[0])
        return S + FAR * L * np.array([-math.sin(o) * math.cos(u), -math.cos(o) * math.cos(u), math.sin(u)])

    aside = 0.0                                                        # the hand can go up and down further towards the person's feet, where a robot needs that

    def sideways(self, e, u):
        e = e + self.aside * math.sin(math.pi * u) * np.array([0.3, -1.0, 0.0])
        return e / np.linalg.norm(e)

    def round_shoulder(self, a, b):
        """From ``a`` to ``b`` round the shoulder; the hand first comes a little nearer to it, as the elbow hangs down, so nothing pulls on the arm."""
        S = self.seen()[0]
        ra, rb = np.linalg.norm(a - S), np.linalg.norm(b - S)
        p, q = (a - S) / ra, (b - S) / rb
        w = math.acos(np.clip(p @ q, -1, 1))
        near = min(ra, rb, NEARER * self.long)

        def at(u):
            e = self.sideways((math.sin((1 - u) * w) * p + math.sin(u * w) * q) / math.sin(w), u)
            return S + e * (ra + (near - ra) * ease(np.clip((u - RISE) / 0.25, 0, 1)) + (rb - near) * ease(max(0, 4 * u - 3)))
        return at

    def lift(self, watch=None):
        a, b = self.d.geom_xpos[self.gh].copy(), self.lift_goal()
        if not self.grip(a, watch):
            return False
        self.laid = a = self.d.geom_xpos[self.gh].copy()
        self.path, self.lay = self.round_shoulder(a, b), self.seen()
        lightly = self.lightly()
        self.at = lambda u: lightly(self.path(u))
        if not self.run('the arm is lifted', 4.0, watch):
            return False
        self.at = lambda _: lightly(b)
        if not self.run('the arm comes to rest', 0.5, watch):
            return False
        b = lightly(b)
        u = b - self.seen()[0]
        u, done, k0 = u / np.linalg.norm(u), [0.0, False], self.m.opt.timestep

        def pull(_):
            if not done[1]:
                S, E, W = self.seen()
                self.felt = 0.98 * self.felt + 0.02 * self.hold_now
                done[1] = self.bend() < STRAIGHT or self.felt > most
                done[0] += 0.04 * k0
            return b + done[0] * u
        self.felt, self.at, most = self.hold_now, pull, max(PULL, self.hold_now + MORE)
        self.weighs = self.hold_now                                    # N: so much of the arm hangs from the hand before it is pulled
        if not self.run('it is pulled straight', 4.0, watch):
            return False
        self.up = b + done[0] * u
        self.at = lambda _: self.up
        return self.run('the arm comes to rest', 0.5, watch)

    def lightly(self):
        """An elbow that will not bend this way is not pushed: then the hand goes round the shoulder further out."""
        given = [0.0]

        def at(x):
            S = self.seen()[0]
            v = (x - S) / np.linalg.norm(x - S)
            given[0] += 0.05 * max(0.0, (self.d.geom_xpos[self.gh] - x) @ v - given[0] - LIGHT)
            return x + given[0] * v
        return at

    def hold_elsewhere(self, up, out, watch):
        """Leads the lifted arm round the shoulder to another direction (degrees)."""
        S, a, up, out = self.seen()[0], self.up.copy(), math.radians(up), math.radians(out)
        r = np.linalg.norm(a - S)
        p, q = (a - S) / r, np.array([-math.sin(out) * math.cos(up), -math.cos(out) * math.cos(up), math.sin(up)])
        w, lightly = math.acos(np.clip(p @ q, -1, 1)), self.lightly()
        if w < 0.01:
            return True

        def way(u):
            return S + r * (math.sin((1 - u) * w) * p + math.sin(u * w) * q) / math.sin(w)
        seconds = max(1.5, 1.5 * w * r / 0.15)
        if not self.before_moving(way, seconds):
            return False
        self.at = lambda u: lightly(way(u))
        if not self.run('the arm is held another way', seconds, watch):
            return False
        self.at = lambda _: lightly(way(1.0))
        if not self.run('the arm comes to rest', 0.5, watch):
            return False
        self.up = up = lightly(way(1.0))
        self.at = lambda _: up
        return True

    def before_moving(self, way, seconds):
        return True

    def bend(self):
        S, E, W = self.seen()
        return math.acos(np.clip((E - S) @ (W - E) / np.linalg.norm(E - S) / np.linalg.norm(W - E), -1, 1))

    def lower(self, watch=None):
        S, a, b, weight = self.seen()[0], self.laid + [0, 0, 0.004], self.up.copy(), self.hold_now
        ra, rb = np.linalg.norm(a - S), np.linalg.norm(b - S)
        p, q = (a - S) / ra, (b - S) / rb
        w = math.acos(np.clip(p @ q, -1, 1))

        def down(u):                                                   # nearly straight, with a little pull, so that the elbow does not reach the bed long before the hand
            pull = TAUT * ease(min(1, 5 * u)) * ease(min(1, 5 * (1 - u)))
            e = self.sideways((math.sin(u * w) * p + math.sin((1 - u) * w) * q) / math.sin(w), u)
            return S + e * (rb + (ra - rb) * ease(np.clip((u - INWARD) / (1 - INWARD), 0, 1)) + pull) + [0, 0, weight / STIFF * ease(min(1, 5 * u)) * ease(min(1, SUPPORT * (1 - u)))]

        easy = weight + OVER                                           # a heavy arm is carried fully, or its elbow sinks onto the bed at once and drags

        # An elbow that stays bent: the upper arm first comes down to where it lay, with the forearm upright, and then the forearm turns down about it. Straight back down the elbow
        # would touch the bed in a wrong place, stay there, and the shoulder be twisted.
        (S0, E0, W0), H0 = self.lay, self.laid + [0, 0, 0.004]
        axis = (E0 - S0) / np.linalg.norm(E0 - S0)
        o = E0 + ((H0 - E0) @ axis) * axis
        side, high = H0 - o, np.array([0, 0, 1.0]) - axis[2] * axis
        turn = math.atan2(cross(side, high) @ axis, side @ high)       # so far the forearm turns, from upright to lying
        over = o + about(axis, turn) @ side - S0
        rh, t = np.linalg.norm(over), b - S0
        rt = np.linalg.norm(t)
        v = math.acos(np.clip(over @ t / rh / rt, -1, 1))

        high_up = RAISED * (1.0 if broad(self.who) else 0.6)           # and lifted over the bed

        def back(u):
            q = ease(min(1, 5 * u)) * ease(min(1, SUPPORT * (1 - u)))
            if u < TURNS:
                k = u / TURNS
                e = self.sideways((math.sin((1 - k) * v) * t / rt + math.sin(k * v) * over / rh) / math.sin(v), k)
                x = S0 + e * (rt + (rh - rt) * k) + [0, 0, high_up * math.sin(math.pi * k)]
            else:
                x = o + about(axis, turn * (1 - (u - TURNS) / (1 - TURNS))) @ side
            return x + [0, 0, weight / STIFF * q]

        def gently(u):                                                 # and never with much more than the arm weighs, or shoulder and wrist are twisted: the forearm sinks down by itself
            H = self.d.geom_xpos[self.gh]
            e = back(u) - H
            e *= min(1.0, easy / STIFF / max(1e-9, np.linalg.norm(e)))
            side = np.linalg.norm(e[:2])
            return H + np.append(e[:2] * min(1.0, SIDE / STIFF / max(1e-9, side)), max(e[2], -SIDE / STIFF))
        folded = self.bend() > FOLDED
        self.lays = LAYS[folded]
        self.before_lowering(back if folded else down)
        self.at = gently if folded else down
        ok = self.run('the arm is laid down', self.lays, watch)
        return ok and self.let_go(watch)

    def before_lowering(self, way):
        pass

    at = None                                                          # where the hand wants to be
    hold_now = 0.0                                                     # N, the force at the person's hand

    def hold_to(self, x):
        self.d.mocap_pos[self.holder] = x

    def control(self, u):
        if self.at is not None:
            last = self.at(ease(min(1.0, u)))
            self.hold_to(last)
            if u >= 1.0:
                self.at = lambda _: last

    # ------------------------------------------------------------- the way along the arm
    def line(self, S, E, W, n=90):
        """The arm's middle line from ``BEYOND`` the wrist to the shoulder, its corner at the elbow rounded: points, directions, thickness, distance along it."""
        key = np.concatenate([S, E, W]).tobytes()
        if key not in self.lines:                                      # the planner asks for the same one again and again
            self.lines = dict([*self.lines.items()][-15:]) | {key: self.new_line(S, E, W, n)}
        return self.lines[key]

    lines = {}

    def new_line(self, S, E, W, n):
        beyond = W + (W - E) / np.linalg.norm(W - E) * 0.03
        a, b = np.linalg.norm(E - beyond), np.linalg.norm(S - E)
        s = np.linspace(-0.05, a + b, n)
        raw = lambda q: np.where((q < a)[:, None], beyond + np.clip(q, None, a)[:, None] * (E - beyond) / a, E + np.clip(q - a, 0, None)[:, None] * (S - E) / b)
        o = np.linspace(-1, 1, 9)[:, None]
        P, T = (raw((s[None] + o * q).ravel()).reshape(9, n, 3).mean(axis=0) for q in (ROUND, SWING))
        T = np.gradient(T, s, axis=0)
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
    """The washing gripper of ``hug.py`` in an ideal hand."""
    AT = np.array([-1.2, -0.6, 1.3])
    SIDE = np.array([0.0, -1.0, 1.0])                                  # the gripper comes from here: from above, on the side of the person's feet
    FROM = 0.036                                                       # m, the washing starts here, counted from 3 cm beyond the wrist: nearer the bands climb onto the hand

    def add_washer(self, s):
        self.shape = hug.Shape(hug.size_for(float(s.geom(PREFIX + 'right_upperarm').size[0])))
        f = self.carrier(s, 'washer', self.AT, [0.03, 0.01, 0.03])
        self.soft_mount(f)
        p = s.body('palm')
        hug.add(s, p, self.shape)
        s.body('hug/finger').gravcomp = 1.0                            # the motor knows the finger's weight

    loose, first = False, True
    spare, back = 1.0, 1.0                                             # back: how far (m) the gripper still is from its place
    pulls = 0.0                                                        # the pull of the band that the hand holds against, N
    tight, uneven = 0.0, 0.0                                           # how tight the finger pulls the band (N), and the logarithm of how much tighter it is at its root

    def soft_mount(self, flange):
        """The gripper sits on the hand (or later on the robot's wrist) with a soft rubber mount, so that it finds its own place round the limb and follows a trembling arm."""
        p = flange.add_body(name='palm', gravcomp=1.0)                 # whoever carries it knows its weight
        for i, ax in enumerate(np.eye(3)):
            p.add_joint(name='mount_s%d' % i, type=mujoco.mjtJoint.mjJNT_SLIDE, axis=ax, stiffness=[GENTLE, 0, 0], damping=[DAMP, 0, 0])
        for i, ax in enumerate(np.eye(3)):
            p.add_joint(name='mount_t%d' % i, type=mujoco.mjtJoint.mjJNT_HINGE, axis=ax, stiffness=[TWIST, 0, 0], damping=[DAMP_TWIST, 0, 0])
        p.add_geom(name='palm_weight', type=mujoco.mjtGeom.mjGEOM_BOX, pos=[0, -0.03, 0], size=[0.05, 0.01, 0.03], mass=0.3, contype=0, conaffinity=0, rgba=[0, 0, 0, 0])

    def bind_washer(self):
        m = self.m
        self.palm = m.body('palm').id
        self.bind_carrier()
        self.mount = [m.joint('mount_' + k).qposadr[0] for k in ('s0', 's1', 's2', 't0', 't1', 't2')]
        self.is_tool[[g for g in range(m.ngeom) if m.geom(g).name.startswith('hug/')]] = True
        j = m.joint('hug/finger')
        a = m.sensor('hug/root').adr[0]
        self.root = slice(a, a + 2)                                    # across the limb; along it the band is only dragged
        self.finger = j.qposadr[0], j.dofadr[0], m.actuator('hug/finger').id
        self.cloth_geom[:-1] = hug.cloth(m)
        self.old, self.new, self.tick = None, None, 0
        self.turn, self.where, self.radius = 0.0, None, self.ru        # turn: how fast the finger turns, rad/s, + closes
        self.toolgeoms = [g for g in range(m.ngeom) if self.is_tool[g]]
        self.trunk = [g for g in range(m.ngeom) if self.is_human[g] and not self.is_arm[g] and g not in (self.gh, self.gw)]

    def guide(self, x, R):
        """Brings the gripper to ``x``, ``R``. The hand holds against the pull of the gripper's own band, or the soft mount would be drawn to one side."""
        x = x - R[:, :2] @ self.shape.pull(self.radius) * self.pulls / GENTLE
        self.carry(x, R)

    def bind_carrier(self):
        m = self.m
        self.washer, self.free = m.body('washer').mocapid[0], m.jnt_qposadr[m.body_jntadr[m.body('washer_flange').id]]

    def carry(self, x, R):
        self.d.mocap_pos[self.washer], self.d.mocap_quat[self.washer] = x, quat(R)

    def place(self, along, back=0.0, roll=0.0, flip=False):
        """The palm so that the point ``along`` the arm is in its grasp, ``back`` metres before that, turned about the limb by ``roll``; ``flip``: the other way round, its
        finger on the other side."""
        self.back, roll = back, roll + self.approach
        s, P, T, r = self.line(*self.seen())
        c, t = (np.array([np.interp(along, s, A[:, i]) for i in range(3)]) for A in (P, T))
        self.radius = float(np.interp(along, s, r))
        S, E, W = self.seen()
        near = max(0.0, 1 - ((along - np.linalg.norm(E - W) - 0.03) / 0.06) ** 2)
        self.spare = 1 - SPARE * near * float(np.clip((math.degrees(self.bend()) - BENT[0]) / (BENT[1] - BENT[0]), 0, 1))                # a very bent elbow is squeezed between the edges of the band: pull less there
        R = frame(t, -self.SIDE) @ np.array([[math.cos(roll), -math.sin(roll), 0], [math.sin(roll), math.cos(roll), 0], [0, 0, 1]])
        lean = self.lean * float(np.clip((LEAN_AT[0] - np.linalg.norm(S - c)) / (LEAN_AT[0] - LEAN_AT[1]), 0, 1))
        R = about(np.cross(R[:, 1], t), lean) @ R
        if flip:
            R = R * [-1, 1, -1]
        return c - R[:, 1] * (self.radius + hug.GAP + back), R

    def control(self, u):
        super().control(u)
        d = self.d
        if self.where is not None:
            if self.tick % TICK == 0:                                  # the way is worked out 100 times a second, and followed evenly in between
                self.old, self.new = self.new, self.where(u)
            q = (self.tick % TICK + 1) / TICK
            (x0, R0), (x1, R1) = self.old or self.new, self.new
            R = R0 + q * (R1 - R0)
            self.guide(x0 + q * (x1 - x0), frame(R[:, 2], R[:, 1]))
            self.tick += 1
            if u >= 1.0:
                last = self.where(1.0)
                self.where = lambda _: last
        # The finger. There is no sensor on the skin: it knows its own torque and angle, and the force at the band's root.
        q, v, a = self.finger
        lever, rest = self.shape.lever(self.shape.rest + d.qpos[q], self.radius)
        w, dt = -d.qvel[v], self.m.opt.timestep                        # how fast the finger closes
        slack = rest > SLACK
        root, tip, known = max(math.hypot(*d.sensordata[self.root]), 0.02), max(self.tight, 0.02), self.tight and w < 0.4
        self.uneven += ((min(2.5, max(-2.5, math.log(root / tip))) if known else 0.0) - self.uneven) * dt / LAG
        e = self.uneven
        mean = min(RUB * self.radius, TIGHT) * self.spare              # so tight should the band be on average: it rubs enough, and does not press too hard
        T = mean * (e / (math.exp(e) - 1) if abs(e) > 0.05 else 1 - e / 2)
        push = T * max(lever, 0.02) - BRAKE * w
        if self.turn > 0:
            push = min(push, T * max(lever, 0.05), 0.4 * ((1.5 if slack else 9.0) - w))
        if self.turn < 0:                                              # open; it folds round the limb while that comes in, so that the band has slack
            goal = math.radians(60 + 50 * min(1.0, self.back / 0.1))
            push = min(0.06, max(-0.06, 0.4 * (d.qpos[q] + self.shape.rest - goal))) - 0.03 * w
        if self.first:                                                 # until the band sits on the skin the finger closes slowly
            push = min(push, 0.5 * (0.3 + 40 * max(0.0, rest - 0.004) - w))
        if self.loose:                                                 # the band hangs a little loose round the limb
            push = 0.6 * (d.qpos[q] + self.shape.rest - self.shape.closed(self.radius) - LOOSE) - 0.03 * w
        d.ctrl[a] = -min(0.3, max(-0.3, push))
        self.first = self.loose or self.turn < 0 or (self.first and not (root > 0.6 * RUB * self.radius and w < 0.1))
        self.tight = T if self.turn > 0 and not slack and not self.loose else 0.0
        self.pulls += ((mean if self.tight else 0.0) - self.pulls) * dt / 0.08

    def free_until(self, lo, hi, ways=[(r, f) for r in (-ROLL, 0.0, ROLL) for f in (False, True)]):
        """How far up the arm the closed gripper can go without coming nearer than 1 cm to the trunk or the head."""
        k = mujoco.MjData(self.m)
        k.qpos[:] = self.d.qpos
        k.qpos[self.mount] = 0
        pair = np.zeros(6)
        for s in np.arange(hi, lo, -0.01):
            for roll, flip in ways:
                x, R = self.place(s, 0.0, roll, flip)
                self.jump(k, x, R)
                k.qpos[self.finger[0]] = self.shape.closed(self.radius) - self.shape.rest
                mujoco.mj_kinematics(self.m, k)
                if min(mujoco.mj_geomDistance(self.m, k, a, b, 0.05, pair) for a in self.toolgeoms for b in self.trunk) < 0.01:
                    break
            else:
                return s
        return lo

    def ends(self):
        """From where to where the gripper's middle goes, along the arm: from the wrist to the armpit, or as near as the trunk allows."""
        S, E, W = self.seen()
        elbow = np.linalg.norm(E - W) + 0.03
        return self.FROM, elbow, self.free_until(elbow + 0.05, elbow + np.linalg.norm(S - E) - self.armpit)

    def plan(self):
        """The way of the washing, as (place along the arm, turn about it): up and down the whole arm, and at both ends it turns to and fro a little."""
        a, e, b = self.ends()
        r, m = ROLL, (a + b) / 2
        fro = lambda x, n: [(x, r), (x, -r)] * n
        return [(m, 0), (a, -r)] + (fro(a, 1) + [(a, r), (b, r), (b, -r)] + fro(b, 1) + [(a, -r)]) * ROUNDS + fro(a, 1) + [(m, 0)]

    def segments(self):
        """The whole washing twice: once with the finger on one side and once on the other, as the band does not reach all the way round.
        Each part: name, seconds, where the gripper is (as a function of the share of the time), finger (+ closes, - opens), band loose or not, heading."""
        way, out = self.plan(), []
        mid = way[0][0]
        for flip in (False, True):
            put = lambda *a, flip=flip: self.place(*a, flip=flip)
            s = -1 if flip else 1                                      # the other way round the turns are mirrored too
            out += [('it comes', 2.0, lambda u, put=put: put(mid, 0.30 - 0.30 * ease(u)), -1.5, False, 0), ('it closes', 1.5, lambda u, put=put: put(mid), 1.5, False, 0)]
            for n, ((p, v), (q, w)) in enumerate(zip(way, way[1:])):
                out.append(('stroke %d%s' % (n, 'b' if flip else ''), max(0.8, 1.3 * (abs(q - p) + 0.04 * abs(w - v)) / self.speed),
                            lambda u, put=put, s=s, p=p, q=q, v=v, w=w: put(p + (q - p) * ease(u), 0.0, s * (v + (w - v) * ease(u))),
                            1.5, w > v, 1 if n % 2 else -1))           # loose: turning this way the skin would pull the band tighter and tighter, like a rope round a post
            out += [('it opens', 1.5, lambda u, put=put: put(mid), -1.5, False, 0), ('it leaves', 1.5, lambda u, put=put: put(mid, 0.30 * ease(u)), -1.5, False, 0)]
            if not flip:
                def turned(u):
                    x, R = self.place(mid, 0.30)
                    return x, about(R[:, 1], self.turns * math.pi * ease(u)) @ R
                out.append(('it turns round', self.slow, turned, -1.5, False, 0))
        return out

    def wash(self, watch=None):
        parts = self.segments()
        if not self.ready(*parts[0][2](0.0), watch):
            return False
        for name, seconds, where, turn, loose, heading in parts:
            self.where, self.turn, self.loose, self.heading = where, turn, loose, heading
            if not self.run(name, seconds, watch):
                return False
        return self.leave(watch)

    turns = 1                                                          # which way it turns round

    def leave(self, watch):
        x, R = self.new
        out = np.array([EDGE - 0.45, x[1], max(x[2], BED + 0.5)])
        self.where = lambda u: (x + ease(u) * (out - x), R)
        return self.run('it goes away', 1.5, watch)

    def jump(self, d, x, R):
        d.qpos[self.free:self.free + 3], d.qpos[self.free + 3:self.free + 7] = x, quat(R)

    approach = 0.0                                                     # rad: the gripper comes from a side turned this far about the limb
    lean = 0.0                                                         # near the armpit the gripper can lean away from the shoulder, to give a robot's wrist room there
    speed, slow = SPEED, 2.0                                           # m/s along the skin; s to turn the gripper round

    def ready(self, x, R, watch):
        """Brings the gripper near the arm. The ideal hand is simply there."""
        m, d = self.m, self.d
        self.carry(x, R)
        self.jump(d, x, R)
        d.qpos[self.mount] = 0
        self.old, self.new = None, None
        hug.set_open(m, d, self.shape)
        mujoco.mj_forward(m, d)
        return True

    def go(self, watch=None):
        ok = self.run('the arm lies', SETTLE, watch) and self.lift(watch) and self.wash(watch) and self.lower(watch)
        return dict(ok=ok, why=self.why, **self.score())
