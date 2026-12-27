"""Two ideal hands put the sleeve on the limp arm: the script, without a robot (card #369).

The first hand is slim and long and goes through the sleeve from the start, as a carer's does. It takes the person's hand where it lies, lifts it and holds it. The second
hand holds the sleeve's shoulder end and draws it along the first one, over the person's hand, along the forearm and up the upper arm. Then the arm is laid on the lap, and
the slim hand lets go and leaves through the cuff.

Ideal means: the slim hand hangs in the air and is pushed by a wrench, the clamp moves by itself. The slim hand's jaws, its weight and its touch are real (slim.py).
"""
import mujoco
import numpy as np

from assistive_mujoco.envs.human_creation import PREFIX
from tools.limp_arm import slim
from tools.limp_arm.scene import CUSHION, STEP, TOOL_BIT, Scene, clip, cross, frame, norm, quat, rotation

WAY = dict(straight=0.88, below=-10.0, out=20.0,          # where the hand is held: distance from the shoulder (share of the arm's length), degrees below level (above, so that the elbow hangs through less), degrees to the side
           lift=0.10, draw=0.08, carry=0.25,             # m/s: lifting the arm, drawing the sleeve over it, moving without load
           high=0.09, over=0.030,                        # m: the clamp above the middle of the limb; and above the skin where that is more
           upto=0.76, tilt=0.5, past=1.0,                          # how far up the upper arm the sleeve's middle is led; how much the clamp turns with the limb
           calm=3.0, stop=8.0,                           # N: the drawing slows down from here to here,
           times=1.5, noise=0.2,                         # taking the sleeve to press the person with this many times what it pulls at the clamp, felt with so much noise (N)
           spring=1500.0, damp=60.0, twist=60.0, wrist=3.0, share=0.6, push=5.0,   # N/m, N s/m, Nm/rad: how stiffly the slim hand is led
           most=0.80, feel=1, yields=0.15, back=0.02,    # it gives way when the shoulder is pulled with more than this share of the arm's weight, at most so fast; and returns so fast (m/s)
           raise_to=1.31,                                # rad: the upper arm is not lifted further than this from hanging straight down (75 degrees)
           light=4.0,                                    # N: the most it pushes before it holds the hand
           above=0.050,                                  # m: the hand is let go this high above the cushion
           strong=1.2,                                   # the slim hand never pushes or pulls with more than this times the arm's weight
           rise=0.012, weak=1.0,                         # m: the cup comes this far above the middle of the hand; Nm: its wrist joint, until it holds the hand
           aims=0.5, first=1.5,                          # rad: how far the cup follows the wrist while the jaws close; Nm: how hard they hold until the arm is lifted
           think=1, lifts=1, draws=1, tube=0.018, long=0.45, wrong=0.0)
BEHIND = 0.05                                             # m: the sleeve waits this far behind the slim hand's wrist joint
FROM = np.array([0.75, -1.05, 0.71])                       # m: the slim hand is carried from about here: the shoulder of the first robot arm
LEGS = np.array([[0, 0, 0.05], [0.06, 0, 0.05], [0.03, -0.05, 0.05]])                       # m: up, out, forward: how a lying or hanging arm is freed first
FREE = np.array([[-0.08, -0.12, 0.03], [0.12, -0.06, 0.03]])      # m: how an elbow comes out from behind the armrest: past its inner side, past its outer side
TRIES = ((0, 0), (0, 1), (2, 0), (-2, 0), (0, 2), (0, -2), (2.5, 2.5), (-2.5, 2.5), (2.5, -2.5), (-2.5, -2.5))       # cm
BOWS = (0, 15, -15, 30, -30, 45, 60)                     # degrees: how far the hand goes round on the way, to pass the armrest


def capped(v, most):
    return v * min(1.0, most / max(float(norm(v)), 1e-12))


def smooth(u):
    u = min(1.0, max(0.0, u))
    return u * u * (3 - 2 * u)


def turn_between(R0, R1):
    """The rotation (axis times angle, world) that takes ``R0`` to ``R1``."""
    q, v = quat(R1 @ R0.T), np.zeros(3)
    mujoco.mju_quat2Vel(v, q, 1.0)
    return v


def turned(axis, a):
    """The rotation by ``a`` (rad) about ``axis``."""
    q = np.zeros(4)
    mujoco.mju_axisAngle2Quat(q, axis / max(float(norm(axis)), 1e-9), a)
    return rotation(q)


def ahead(R, bent):
    """Where the cup of a slim hand points whose tube is turned by ``R`` and whose wrist is bent by ``bent``."""
    return R @ np.array([0, np.cos(bent), np.sin(bent)])


def about_y(R, a):
    return R @ np.array([[np.cos(a), 0, np.sin(a)], [0, 1, 0], [-np.sin(a), 0, np.cos(a)]])


class Hold(Scene):
    """Holding the person's hand like a spring, never with more than ``strong`` times the arm's weight, and giving way towards the shoulder before that is pulled too hard.
    Here the spring sits in the middle of the person's hand: this is how the hands think a movement through."""

    def __init__(self, who=None, way=None, cloth=True):
        self.way, self.holds, self.felt_pull, self.give, self.hold_force, self.at = {**WAY, **(way or {})}, False, np.zeros(3), 0.0, 0.0, None
        super().__init__(who, cloth)

    def guess_weight(self):
        """What the hands take the arm to weigh (N): up to 15 % wrong."""
        self.guess = self.arm_weight * (1 + 0.15 * float(np.random.default_rng([371, self.who['person'] + 5]).uniform(-1, 1)))

    def yielding(self):
        """Where the held hand is wanted: at ``at``, and nearer to the shoulder the harder that is pulled."""
        S, E, W, H = self.seen()
        w = self.way
        if w['feel'] and self.gives:
            u = (E - S) / norm(E - S)
            self.pulls = float(u @ (self.felt_pull - [0, 0, self.guess]))             # what the shoulder must feel along the upper arm, from the hand's own force and the arm's weight
            over = self.pulls / self.guess - w['most']
            self.give = min(0.2, max(0.0, self.give + STEP * (min(w['yields'], 1.0 * over) if over > 0 else -w['back'] if over < -0.1 else 0.0)))
        high = np.arccos(clip((S[2] - E[2]) / norm(S - E), -1, 1)) - w['raise_to']      # an arm that does not hang through at the elbow is held lower
        self.low = float(clip(self.low + STEP * (-0.10 if self.level and self.at[2] < self.lap()[2] + 0.12 else clip(0.5 * high, -0.02, 0.10)), 0.0, 0.25))
        self.sag += STEP / 0.5 * (0.8 * max(0.0, float(self.felt_pull[2])) / w['spring'] * self.level - self.sag)       # above the lap, higher by most of what the spring sinks under the arm's weight
        x = self.at + self.give * (S - H) / norm(S - H) - [0, 0, self.low]
        if self.level:
            x[2] = max(x[2], min(self.at[2], self.lap()[2]))
        return x + [0, 0, self.sag]

    def feel(self, f):
        self.felt_pull += STEP / 0.05 * (f - self.felt_pull)
        self.hold_force = float(norm(f))

    def control(self):
        d, w = self.d, self.way
        d.qfrc_applied[self.dof] = 0
        if self.holds:
            v, H, q = np.zeros(6), d.geom_xpos[self.gh].copy(), np.zeros(self.m.nv)
            mujoco.mj_objectVelocity(self.m, d, mujoco.mjtObj.mjOBJ_GEOM, self.gh, v, 0)
            f = capped(w['spring'] * (self.yielding() - H), w['strong'] * self.guess) - w['damp'] * v[3:]
            self.feel(f)
            mujoco.mj_applyFT(self.m, d, f, np.zeros(3), H, self.W, q)
            d.qfrc_applied[self.dof] = q[self.dof]

    def take(self, yes=True):
        self.holds, self.give, self.felt_pull, self.turned, self.level, self.still, self.toward, self.sag, self.low, self.gives = yes, 0.0, np.zeros(3), None, False, False, None, 0.0, 0.0, True

    def seen(self):
        return self.arm()

    def sweep(self, x0, x1, bow):
        """The hand's way from ``x0`` to ``x1`` round the shoulder: distance, height and side change evenly, so the arm is never stretched on the way; ``bow`` (degrees) further
        out in between. Returns it as a function of the share that is done, and its length."""
        S = self.seen()[0]

        def polar(x):
            v = x - S
            return np.array([norm(v), np.arcsin(v[2] / norm(v)), np.arctan2(v[0], -v[1])])
        a, b = polar(x0), polar(x1)

        def f(u):
            r, e, o = a + u * (b - a)
            o = o + np.radians(bow) * np.sin(np.pi * u)
            return S + r * np.array([np.sin(o) * np.cos(e), -np.cos(o) * np.cos(e), np.sin(e)])
        return f, float(sum(norm(f(k / 20 + 0.05) - f(k / 20)) for k in range(20)))

    def carry(self, way, far, leg, most=3.0):
        """Only in thought: the held hand goes by ``leg`` first, and then along ``way``. How much it goes wrong: the hardest pull on the shoulder (share of the arm's weight), more
        if the hand stays behind. It stops thinking when that is over ``most``."""
        n, bad, x, first = int(max(2.0, far / self.way['lift'] * 1.5) / STEP), 0.0, self.at.copy(), 0 if leg is None else int(1.2 / STEP)
        for k in range(-first - 200, n + 100):
            self.at = way(smooth(k / n)) if k >= 0 else x + smooth(1 + k / first) * leg if k >= -first else x
            self.control()
            mujoco.mj_step(self.m, self.d)
            if k % 10 == 0 and k > 250 - first:                                            # what an arm that is wedged in somewhere feels before it moves is the same for every way
                bad = max(bad, float(self.d.sensordata[self.sensor + 2]) / self.guess, 1.0 + 10 * (float(norm(self.at - self.d.geom_xpos[self.gh])) - 0.06 - self.give),
                          0.9 + 3.0 * (self.raised() - 1.4))                                # nor is the elbow lifted above the shoulder
            if bad > most:
                break
        return bad


class Reach(Scene):
    """Only in thought: from where the slim hand can come to the person's hand without touching the legs, the trunk or the chair."""

    def tools(self, spec):
        self.cup = slim.cup(float(spec.geom(PREFIX + 'left_hand').size[0]))
        h = spec.worldbody.add_body(name='slim', pos=[0, -2, 1])
        h.add_freejoint(name='slim')                                 # not a mocap body: MuJoCo sees no contact between those and the still parts of the person
        slim.add(spec, h, self.cup, self.who['tube'], self.who['long'])
        r = 0.085 + 0.02 * (self.who['thickness'] > 1.2)                                       # and the sleeve that hangs on the tube
        h.add_geom(name='slim_sleeve', type=mujoco.mjtGeom.mjGEOM_CAPSULE, fromto=[0, -BEHIND - r, 0, 0, -BEHIND - 0.22, 0], size=[r, 0, 0], mass=0.1, contype=TOOL_BIT, conaffinity=0)
        for g in spec.geoms:
            if g.name.startswith('slim_'):
                g.margin = 0.04

    def bind_tools(self):
        m = self.m
        self.mine = np.array([m.geom(g).name.startswith('slim_') for g in range(m.ngeom)])
        self.jaws, self.free = slim.Jaws(m, self.cup), int(m.joint('slim').qposadr[0])

    def room(self, x, R, bent, wide, but):
        """The least distance (m, at most 0.04) of the slim hand from everything except the geoms ``but``, when the middle of its cup is at ``x``."""
        m, d = self.m, self.d
        d.qpos[self.free:self.free + 3], d.qpos[self.free + 3:self.free + 7] = x - (self.cup + slim.ROOT) * ahead(R, bent), quat(R)
        d.qpos[self.jaws.adr], d.qpos[self.jaws.wadr] = wide, bent
        mujoco.mj_kinematics(m, d)
        mujoco.mj_collision(m, d)
        g = d.contact.geom[:d.ncon]
        k = self.mine[g].any(axis=1) & ~np.isin(g, but).any(axis=1)
        return float(min(0.04, d.contact.dist[:d.ncon][k].min())) if k.any() else 0.04

    def best(self, q, been=()):
        """(the turn of the slim hand's tube, the bend of its wrist, the least room on the way), of some hundred ways to come. The jaws come in line with the person's own hand if
        they can: then its wrist stays straight later on."""
        m, d = self.m, self.d
        d.qpos[self.adr] = q
        mujoco.mj_kinematics(m, d)
        S, E, W, H = self.arm()
        found, fore, palm = None, (E - W) / norm(E - W), (W - H) / norm(W - H)
        out = (palm + fore) / norm(palm + fore)                                          # where the person's arm comes out of the jaws
        for down in (15, 30, 0, 45, 60, -15):
            for side in (0, 20, -20, 40, -40, 60):
                a, b = np.radians([down, side])
                a = np.array([np.sin(b) * np.cos(a), np.cos(b) * np.cos(a), -np.sin(a)])                                    # where the tube points
                if H[2] - 0.5 * a[2] < 0.24:                                                       # its other end stays off the floor
                    continue
                x = cross(a, out)
                turns = [about_y(frame(a), r) for r in np.radians([0, 45, 90, -45])] + ([np.column_stack([x / norm(x), a, cross(x / norm(x), a)])] if norm(x) > 0.2 else [])
                for R in turns:
                    straight = float(np.arctan2(out @ R[:, 2], out @ R[:, 1]))
                    for more in np.radians([0, 25, -25, 50, -50]):
                        bent = straight + more
                        if abs(bent) > slim.WRIST - 0.05:
                            continue
                        c = ahead(R, bent)
                        if any(c @ ahead(*b) > 0.80 and abs(R[:, 0] @ b[0][:, 0]) > 0.80 for b in been):      # as one that was tried in vain, within 37 degrees (card #469)
                            continue
                        score = (-0.02 * (abs(R[:, 0] @ fore) + abs(R[:, 0] @ palm)) - 0.012 * float(np.arccos(clip(c @ out, -1, 1))) - 0.002 * abs(bent)
                                 - 5e-5 * abs(down - 15) - 3e-5 * abs(side))
                        far = float(norm(H - (self.cup + slim.ROOT) * c - (self.who['long'] + 0.12) * a - FROM))          # from the side where the arm that carries it can reach
                        score -= 0.20 * max(0.0, far - 0.72)
                        if found is not None and score + 0.012 < found[0]:
                            continue
                        least = 0.04
                        for back in (0.0, 0.04, 0.08, 0.13):
                            least = min(least, self.room(H - back * c, R, bent, self.jaws.wide, [self.gh]))
                            if least < -0.02:
                                break
                        else:
                            least = min(least, self.room(H, R, bent, 0.0, [self.gh]) + 0.005)
                        score += min(least, 0.012) - 8 * max(0.0, 0.004 - least)
                        if found is None or score > found[0]:
                            found = score, R, bent, least
        return found[1:]


class Hands(Hold):
    TITLE, SLIM = 'two ideal hands', 'slim'

    def __init__(self, who=None, watch=None, **way):
        self.watch = watch
        n = np.random.default_rng([370, (who or {}).get('person', 0) + 5]).normal(size=3)
        self.wrong = {**WAY, **way}['wrong'] * n / norm(n)       # the hands take the arm to be this far off
        super().__init__(who, way)

    # ------------------------------------------------------------- what they are
    def tools(self, spec):
        self.cup = slim.cup(float(spec.geom(PREFIX + 'left_hand').size[0]))
        self.add_slim(spec)
        a = spec.body('cloth/anchor')                                # the clamp, drawn only
        a.add_geom(name='clamp', type=mujoco.mjtGeom.mjGEOM_BOX, size=[0.05, 0.012, 0.010], pos=[0, 0, 0.0], contype=0, conaffinity=0, rgba=[0.95, 0.55, 0.15, 1])

    def add_slim(self, spec):
        h = spec.worldbody.add_body(name='slim', pos=[0, -2, 1], gravcomp=1.0)
        h.add_freejoint(name='slim').armature = 0.02
        slim.add(spec, h, self.cup, self.way['tube'], self.way['long'])

    def bind_tools(self):
        m, d = self.m, self.d
        self.slim, self.cup_body, self.clamp, self.jaws = m.body(self.SLIM).id, m.body('slim_cup').id, self.sleeve.anchor_mocap, slim.Jaws(m, self.cup)
        self.is_tool[:-1] = [m.geom(g).name.startswith('slim_') for g in range(m.ngeom)]
        self.is_grip[:-1] = self.is_tool[:-1]
        self.holds_cloth, self.noise = [m.equality(self.sleeve.n('hold%d' % k)).id for k in self.sleeve.held], np.random.default_rng([372, self.who['person'] + 5])
        self.guess_weight()
        self.high = self.way['high'] + self.sleeve.BASE_RADIUS - 0.11
        self.settle()
        self.home = self.arm()[3]
        self.R, self.jaws.want, self.room = Reach({**self.who, 'tube': self.way['tube'], 'long': self.way['long']}, cloth=False).best(d.qpos[self.adr])
        self.at = self.seen()[3] - 0.12 * ahead(self.R, self.jaws.want)
        self.last, self.smooth = self.at.copy(), np.zeros(3)
        self.cx, self.cR = self.beside(self.root(self.at, self.R, self.jaws.want), self.R)
        self.start()
        self.put()
        self.hang()

    def off(self):
        """How wrong the arm's angles are taken to be (rad)."""
        return np.radians(3) * np.random.default_rng([372, self.who['person'] + 5]).uniform(-1, 1, len(self.adr)) * [0, 0, 0, 1, 1, 1, 1, 1, 0, 0]

    def start(self):
        a = int(self.m.joint('slim').qposadr[0])
        self.d.qpos[a:a + 3], self.d.qpos[a + 3:a + 7] = self.root(self.at, self.R, self.jaws.want), quat(self.R)
        self.jaws.put(self.d)

    def beside(self, at, R):
        """The clamp while the sleeve still hangs on the slim hand: above its root, wherever that turns."""
        F = frame(R[:, 1])
        return at + F @ np.array([0, -self.behind(), self.high]), F

    def behind(self):
        """How far the sleeve waits behind the slim hand's wrist joint: further when that is bent up, since then the person's hand is right above it."""
        return BEHIND + 0.05 * abs(np.sin(self.jaws.bent if self.jaws.bent else self.jaws.want))

    def root(self, at, R, bent):
        """The slim hand's wrist joint, when the middle of its cup is at ``at``."""
        return at - (self.cup + slim.ROOT) * ahead(R, bent)

    def hang(self):
        """The sleeve is on the slim hand from the start."""
        d, c = self.d, self.sleeve
        x = self.cx + self.held_at @ self.cR.T
        d.qpos[c.qadr] = x - (c.vertices - c.top + c.REFERENCE)
        d.qvel[c.dofadr] = 0
        mujoco.mj_forward(self.m, d)

    # ------------------------------------------------------------- moving them
    def seen(self):
        """Where the hands take the shoulder, elbow, wrist and hand to be. A held hand is felt in the jaws, so there they are right; the shoulder stays as wrong as it was."""
        S, E, W, H = self.arm()
        return (S + self.wrong, E + 0.5 * self.wrong, W, H) if self.holds else (S + self.wrong, E + self.wrong, W + self.wrong, H + self.wrong)

    def slim_at(self):
        """The middle of the cup and the cup's turn."""
        return self.d.xpos[self.cup_body].copy(), self.d.xmat[self.cup_body].reshape(3, 3).copy()

    def tube_at(self):
        """The slim hand's wrist joint and the tube's turn."""
        return self.d.xpos[self.slim].copy(), self.d.xmat[self.slim].reshape(3, 3).copy()

    def wrench(self, goal, R):
        """The push at the cup and the turn of the tube that lead the slim hand to ``goal`` and ``R``."""
        w, v, turning = self.way, np.zeros(6), np.zeros(6)
        x, X = self.slim_at()[0], self.tube_at()[1]
        mujoco.mj_objectVelocity(self.m, self.d, mujoco.mjtObj.mjOBJ_XBODY, self.cup_body, v, 0)
        mujoco.mj_objectVelocity(self.m, self.d, mujoco.mjtObj.mjOBJ_XBODY, self.slim, turning, 0)
        fast = capped(goal - self.last, 0.5 * STEP) / STEP                             # how fast the goal moves
        self.last, self.smooth = goal.copy(), self.smooth + 0.1 * (fast - self.smooth)
        f = w['spring'] * (goal - x) + w['damp'] * (self.smooth - v[3:])
        if self.holds:                                                                 # it may pull a limp arm, but hardly push it: the wrist would fold
            S, E, W, H = self.seen()
            u = (E - W) / norm(E - W)
            f = f - max(0.0, float(f @ u) - w['push']) * u
        f = capped(f, w['strong'] * self.guess if self.holds else 25.0 if self.stage == 'leave' else w['light'])      # leaving, it still carries the person's hand until that has slid off the bars
        self.feel(f)
        return f, capped(w['twist'] * turn_between(X, R), w['wrist'] if self.holds else 0.4 * w['wrist']) - 0.04 * w['twist'] * turning[:3]

    def control(self):
        self.d.qfrc_applied[self.dof] = 0
        self.jaws.drive(self.d, STEP)
        self.lead(self.yielding() if self.holds else self.at, self.along_forearm() if self.holds else self.R)

    def palm(self, W, H):
        """Which way the person's wrist lies, seen from the hand."""
        return (W - H) / norm(W - H)

    def along_forearm(self):
        """The slim hand's tube turns until it is in line with the forearm (or points ``toward`` somewhere), but so that its other end stays above the floor or, with ``level``, above the lap (then the jaws' closing
        line (x) is led to be level too); its wrist joint does the rest. The person's wrist and forearm must be able to come out between the two jaws: so the jaws' closing line
        stays square to both. It never rolls round where the forearm would have to go through a bar."""
        S, E, W, H = self.seen()
        X = self.tube_at()[1]
        T = X if self.turned is None else self.turned
        v = turn_between(X, T)
        if norm(v) > 0.35:                                                   # never further ahead of the real tube than 20 degrees
            T = turned(v, 0.35) @ X
        p, u = self.palm(W, H), (E - W) / norm(E - W)
        a, high = u.copy() if self.toward is None else self.toward.copy(), float(clip((H[2] - (self.lap()[2] + 0.05 if self.level else 0.30)) / 0.5, -0.5, 0.5))
        if a[2] > high:
            a[:2] *= np.sqrt(1 - high ** 2) / max(norm(a[:2]), 1e-6)
            a[2] = high
        if self.level:
            v = min((turn_between(T, X) for X in (frame(a), about_y(frame(a), np.pi))), key=norm)          # the two jaws are alike
        else:
            v = cross(T[:, 1], a)
            v = v / max(norm(v), 1e-6) * float(np.arccos(clip(T[:, 1] @ a, -1, 1)))
        A, v = np.array([cross(T[:, 0], p), cross(T[:, 0], u)]), capped(8.0 * v, 1.0)          # it turns slowly where it only would like to, and faster where it must
        G = (0.1 * np.eye(3) + 0.9 * np.outer(T[:, 1], T[:, 1])) @ A.T                                 # it rather rolls about its own line than swings its other end round
        v = v + G @ np.linalg.solve(A @ G + (0.3 if self.level else 0.004) * np.eye(2), -8.0 * np.array([T[:, 0] @ p, T[:, 0] @ u]) - A @ v)
        v = capped(v, 2.5) * STEP
        self.turned = turned(v, float(norm(v))) @ T
        if self.still:
            self.turned = T
        C = self.slim_at()[1]                                                          # the held hand turns with the cup: a bent wrist is mostly straightened by that, so the
        crook = float(clip(np.arctan2(p @ C[:, 2], p @ C[:, 1]), -1.4, 1.4))        # forearm leaves the jaws on the side of the wrist and not over a bar
        if not self.still or abs(crook) > 0.7:
            want = float(np.arctan2(u @ self.turned[:, 2], u @ self.turned[:, 1])) - self.way['share'] * crook - self.jaws.bent
            want = self.jaws.bent + (want + np.pi) % (2 * np.pi) - np.pi
            if self.level:                                                             # the slim hand's wrist joint stays clear of the lap
                most = (H[2] - self.lap()[2] + self.radius['hand'] + 0.025 - 0.030) / (self.cup + slim.ROOT)
                want = next((k for k in np.linspace(want, 0, 12) if ahead(self.turned, k)[2] < most), 0.0)
            self.jaws.want = want
        return self.turned

    def lead(self, goal, R):
        f, t = self.wrench(goal, R)                                                    # MuJoCo applies the push at the tube's centre of mass, 25 cm behind the cup
        self.d.xfrc_applied[self.slim] = [*f, *(t + cross(self.slim_at()[0] - self.d.xipos[self.slim], f))]

    def put(self):
        self.d.mocap_pos[self.clamp], self.d.mocap_quat[self.clamp] = self.cx, quat(self.cR)

    def moved(self):
        """One step; False if the simulation fails or the hand has come out of the jaws (which close further than on a hand, and nothing presses on the palm)."""
        if not self.step(watch=self.watch):
            return False
        self.steps += 1
        if self.steps % 5 == 0 and self.d.eq_active[self.holds_cloth[0]]:
            self.hardest = max(self.hardest, float(norm(self.drag())))
        if self.holds and self.jaws.closing and norm(self.arm()[3] - self.slim_at()[0]) > 0.035:
            self.why = 'hand lost: ' + self.stage
            return False
        return True

    def go(self, name, seconds, slim=None, clamp=None, until=None):
        """Both hands move for ``seconds``; ``slim`` and ``clamp`` give (place, turn), or for a held hand its place, from the share of the time that has passed."""
        self.stage = name
        n = max(1, int(round(seconds / STEP)))
        for k in range(n):
            u = smooth((k + 1) / n)
            if slim is not None:
                x = slim(u)
                self.at, self.R = x if len(x) == 2 else (x, self.R)
            if clamp is not None:
                self.cx, self.cR = clamp(u)
            self.put()
            if not self.moved():
                return False
            if until is not None and until():
                break
        return True

    def think(self, goal, legs=(None,)):
        """The hands go through several ways to ``goal`` in thought first, in a simulation of their own without the sleeve, in which the arm's angles are up to 3 degrees and its
        weight up to 15 % wrong and spasms are not known, and take the gentlest: (the first leg, how far round)."""
        if not self.way['think']:
            return legs[0], 0
        mind = Hold({**self.who, 'tone': 0.0}, self.way, cloth=False)
        mind.guess = self.guess
        q = np.clip(self.d.qpos[self.adr] + self.off(), mind.range[:, 0], mind.range[:, 1])
        best = None
        for bow in BOWS:
            for i, leg in enumerate(legs):
                mujoco.mj_resetData(mind.m, mind.d)
                mind.d.qpos[mind.adr] = q
                mujoco.mj_forward(mind.m, mind.d)
                mind.take()
                mind.at = H = mind.arm()[3]
                way, far = mind.sweep(H if leg is None else H + leg, goal, bow)
                bad = mind.carry(way, far, leg, 3.0 if best is None else best[0])
                if best is None or bad < best[0] - 0.02:
                    best = bad, i, bow
            if best[0] < 0.85:                                                             # good enough
                break
        self.thought = round(best[0], 2), best[1], best[2]
        return legs[best[1]], best[2]

    def between(self, x0, R0, x1, R1):
        q0, q1 = quat(R0), quat(R1)
        if q0 @ q1 < 0:
            q1 = -q1

        def f(u):
            q = (1 - u) * q0 + u * q1
            return x0 + u * (x1 - x0), rotation(q / norm(q))
        return f

    # ------------------------------------------------------------- the script
    def hold_place(self):
        """Where the hand is held while the sleeve goes on."""
        w = self.way
        S, *_ = self.seen()
        L = sum(self.lengths) + self.radius['hand']
        out, e = np.radians(w['out']), np.radians(w['below'])
        v = np.array([np.sin(out) * np.cos(e), -np.cos(out) * np.cos(e), -np.sin(e)])
        return S + min(w['straight'], self.reach_most()) * L * v

    def reach_most(self):
        """An elbow that stays bent leaves the hand nearer to the shoulder."""
        a, b = self.lengths[0], self.lengths[1] + self.radius['hand']
        c = np.pi - (self.who['bent'] + np.radians(12) * (self.who['bent'] > 0))
        return float(np.sqrt(a * a + b * b - 2 * a * b * np.cos(c)) / (a + b))

    def line(self):
        """The line that the sleeve follows: (points from the slim hand's root to the shoulder, height of the clamp above each)."""
        S, E, W, H = self.seen()
        w, r = self.way, self.radius
        x, X = self.tube_at()
        a, b = (E - W) / norm(E - W), (S - E) / norm(S - E)
        E = E + self.past[self.again] * r['upper'] * norm(cross(a, b)) * a             # round a bent elbow it goes on along the forearm first, until the whole ring is past the elbow
        P = np.array([x - self.behind() * X[:, 1], H, W, E, S])
        up = np.array([self.high, max(self.high, self.cup + 0.012 + w['over']), max(self.high, r['fore'] + w['over']), max(self.high, r['upper'] + w['over']), 0.106 * self.who['thickness'] + w['over']])
        return P, up

    def on_line(self, s, P, up):
        """(the clamp's place and turn) when the sleeve's shoulder end is ``s`` metres along the line."""
        far = self.length(P)
        f = lambda x: np.array([np.interp(x, far, P[:, k]) for k in range(3)])       # noqa: E731
        s = min(s, far[-1] + 0.10)
        beyond = max(0.0, s - far[-1])
        x = f(s) + beyond * (P[-1] - P[-2]) / norm(P[-1] - P[-2])
        a = f(min(s + 0.05, far[-1])) - f(max(0.0, s - 0.08))                         # the limb's direction here, over 13 cm
        R = frame(a / norm(a) * [1, 1, self.way['tilt']])
        return x + np.interp(s, far, up) * (0.5 * R[:, 2] + 0.5 * np.array([0, 0, 1.0])), R

    def clear(self, x, R, gap=0.042):
        """The clamp's place ``x``, moved away from the forearm and the upper arm where it is too near to their skin (at a bent elbow, to the inner side), and with its whole
        width from the shoulder."""
        S, E, W, H = self.seen()
        a, b = (E - W) / norm(E - W), (S - E) / norm(S - E)
        inner = b - a + np.array([0, 0, 0.6])
        g = self.m.geom(PREFIX + 'left_shoulders').id
        c, z, r0 = self.d.geom_xpos[g] + self.wrong, self.d.geom_xmat[g].reshape(3, 3)[:, 2] * self.m.geom_size[g][1], float(self.m.geom_size[g][0])
        for _ in range(4):
            for side in (-0.05, 0.0, 0.05):                                                # the clamp's two ends and its middle
                far = gap if side == 0 else 0.65 * gap
                for p, q, r in ((W, E, self.radius['fore']), (E, S, self.radius['upper'])):
                    u, y = q - p, x + side * R[:, 0]
                    k = p + u * float(clip((y - p) @ u / (u @ u), 0, 1))
                    d = y - k
                    if norm(d) < r + far - 1e-4 or side == 0 and d @ inner < 0 and norm(d) < 0.15:
                        e = d if d @ inner > 0 else inner - (inner @ u) * u / (u @ u)
                        x = x + k + e / max(norm(e), 1e-6) * (r + far) - y
                y = x + side * R[:, 0]
                d = y - c - z * float(clip((y - c) @ z / (z @ z), -1, 1))
                x = x + max(0.0, r0 + 0.65 * gap - norm(d)) * d / max(norm(d), 1e-6)
        return x

    @staticmethod
    def length(P):
        return np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])

    def drag(self):
        """What the sleeve does to the clamp beyond its own weight (N, a vector)."""
        d = self.d
        rows = np.flatnonzero((d.efc_type == mujoco.mjtConstraint.mjCNSTR_EQUALITY) & np.isin(d.efc_id, self.holds_cloth))
        return d.efc_force[rows].reshape(-1, 3).sum(axis=0) - [0, 0, 9.81 * self.sleeve.mass]

    def tug(self):
        """How hard the sleeve pulls at the clamp: what the clamp's hand feels in its wrist."""
        return float(norm(self.drag() + self.noise.normal(0, self.way['noise'] / np.sqrt(3), 3)))

    def pace(self):
        c, s = self.way['calm'], self.way['stop']
        return float(clip((s - self.felt) / (s - c), 0, 1))

    def riding(self, u=0):
        return self.beside(*self.tube_at())

    def run(self):
        w = self.way
        self.d.time, self.held, self.end, self.steps, self.hardest = 0.0, -2.0, -2.0, 0, 0.0
        ok = self.go('hang', 0.8)
        self.first = self.thought = (0, 0, 0)
        for self.takes in (1, 2, 3):
            ok = ok and self.grasp()
            self.at = self.slim_at()[0]
            self.take()
            if not ok or not w['lifts']:
                break
            x = self.hold_place()
            (leg, bow), x0, S = self.think(x, LEGS), self.at.copy(), self.seen()[0]
            self.still, self.toward = self.thought[1] == 0, (S - x) * [1, 1, 0.3] / norm((S - x) * [1, 1, 0.3])     # the tube need not turn with a hanging arm: its wrist joint does
            ok = self.go('lift the arm', 1.2, lambda u: x0 + u * leg, self.riding)                                       # free of what it lies on or under first
            if ok or self.takes == 3 or not self.why.startswith('hand lost'):
                break
            self.why, ok = '', self.let_be()                                                                     # it slipped out while it still lay there: once more
        if ok and w['lifts']:
            self.still, self.first, self.jaws.hard = False, self.thought, slim.SQUEEZE[1]
            for self.frees in (0, 1, 2):
                way, far = self.sweep(self.at, x, bow)
                ok = ok and self.go('lift the arm', max(2.0, far / w['lift'] * 1.5), way, self.riding, self.stuck)
                self.toward = None
                if not ok or self.frees == len(FREE) or not self.stuck():
                    break
                way, far = self.sweep(self.at, x0, 0)                                  # the elbow is wedged behind the armrest: all the way back, and out another way
                ok = self.go('lift the arm', max(2.0, far / w['lift'] * 1.5), way, self.riding) and self.go('lift the arm', 2.0, lambda u: x0 + u * FREE[self.frees], self.riding)
            ok = ok and self.go('wait', 0.8, clamp=self.riding)
            if ok and self.stuck():                                                    # no sleeve is drawn over an arm that is not where it should be
                self.why, ok = 'the arm did not come free', False
        if ok and w['draws']:
            ok = self.draw()
        self.held = self.up() if ok else -2.0
        if ok and w['lifts']:
            ok = self.lay_down()
        ok = ok and self.leave()
        self.end = self.loose = self.up() if ok else -2.0
        if ok:                                                                         # last, the clamp lets go of the sleeve too
            self.d.eq_active[self.holds_cloth] = 0
            self.loose = self.up() if self.go('sleeve let go', 1.5) else -2.0
        return self

    def stuck(self):
        """The hand stays far behind where it is led."""
        return norm(self.last - self.slim_at()[0]) > 0.12

    def let_be(self):
        """The slim hand opens and goes back a little."""
        self.R, self.jaws.want = self.tube_at()[1], float(self.d.qpos[self.jaws.wadr])
        self.take(False)
        self.jaws.closing, x = False, self.slim_at()[0]
        return self.go('take the hand', 1.0, lambda u: (x - 0.12 * u * ahead(self.R, self.jaws.want), self.R), self.riding)

    def grasp(self):
        """The slim hand goes to the person's hand, wherever that is now, and closes. If the jaws close on nothing it goes back and tries again a little beside that: 2 cm to
        each side, then 3.5 cm off to the corners."""
        w = self.way
        self.jaws.bend(self.m, w['weak'])
        for self.tries, aside in enumerate(TRIES, 1):
            aside = 0.01 * (aside[0] * self.R[:, 0] + aside[1] * cross(self.R[:, 0], ahead(self.R, self.jaws.want)))
            self.planned = self.jaws.want if self.tries == 1 else self.planned
            near = lambda u: (self.seen()[3] + aside + [0, 0, w['rise']] - 0.12 * (1 - u) * ahead(self.R, self.jaws.want), self.R)     # noqa: E731
            if not self.go('take the hand', 1.2, near, self.riding):
                return False
            self.jaws.closing, self.jaws.hard = True, self.way['first']
            there = lambda u: (self.seen()[3] + aside + [0, 0, w['rise']], self.R)          # noqa: E731    the hand moves when the jaws touch it: they stay with it
            if not self.go('take the hand', 2.0, there, self.riding, until=lambda: self.aim() or self.jaws.locked):
                return False
            if self.jaws.on_hand(self.d) and norm(self.arm()[3] - self.slim_at()[0]) < 0.02:            # the jaws and the palm feel it
                self.jaws.bend(self.m, slim.LOCK)
                return True
            self.jaws.closing = False
            x = self.at.copy()
            if not self.go('take the hand', 1.0, lambda u: (x - 0.12 * u * ahead(self.R, self.jaws.want), self.R), self.riding):
                return False
        self.why = 'hand not caught'
        return False

    def aim(self):
        """While the jaws close, the cup keeps in line with the person's wrist, which may swing."""
        S, E, W, H = self.seen()
        out, T = (W - H) / norm(W - H) + (E - W) / norm(E - W), self.tube_at()[1]
        self.jaws.want = float(clip(np.arctan2(out @ T[:, 2], out @ T[:, 1]), self.planned - self.way['aims'], self.planned + self.way['aims']))

    def draw(self):
        """The sleeve goes from the slim hand over the person's hand, along the forearm and up the upper arm. Where it catches (at a thick or much bent elbow), the clamp goes back
        to the forearm and comes again, a little nearer to the elbow or further round it."""
        w, self.stage, self.felt, self.again, self.past = self.way, 'draw the sleeve', 0.0, 0, self.way['past'] * np.array([1.0, 0.3, 1.7])
        s, best, idle, back, tail = 0.0, 0.0, 0.0, None, 0.11                          # the sleeve's middle is 11 cm behind its shoulder end
        for k in range(int(70 / STEP)):
            if k % 10 == 0:                                          # 50 times a second it looks where the arm is
                P, up = self.line()
                far = self.length(P)
                self.felt += 0.2 * (self.way['times'] * self.tug() - self.felt)
                end = min(far[3] + w['upto'] * (far[4] - far[3]) + tail, far[4] + 0.045)      # not far over the shoulder
            if back is None:
                s = min(end, s + w['draw'] * STEP * self.pace())
                best, idle = (s, 0.0) if s > best + 0.01 else (best, idle + STEP)
            else:
                s = max(back, s - w['draw'] * STEP)
                back, best, idle = (None, s, 0.0) if s <= back else (back, best, idle)
            x, R = self.on_line(s, P, up)
            x = self.clear(x, R)
            self.cx = self.cx + capped(self.clear(self.cx + capped(x - self.cx, 0.02), self.cR, 0.035) - self.cx, 0.3 * STEP)      # and never through the shoulder on the way
            self.cR = self.between(self.cx, self.cR, self.cx, R)(0.01)[1]
            self.put()
            if not self.moved():
                return False
            there = s >= end and norm(x - self.cx) < 0.005
            if back is None and self.again + 1 < len(self.past) and (idle > 2.0 and not there or there and idle > 0.5 and self.felt > 7.0):
                self.again, back = self.again + 1, max(0.0, far[3] - 0.08)             # it has caught
            elif there and (idle > 0.5 or self.felt < 4.0):
                break
        return self.go('wait', 0.5)

    def lap(self):
        """Where the hand is laid: on the cushion, straight ahead of the shoulder, so that the upper arm hangs down beside the trunk."""
        w = self.way
        x, S = self.d.geom_xpos[self.m.geom(PREFIX + 'cushion').id] + self.wrong, self.seen()[0]
        return np.array([min(S[0] + 0.02, x[0] + 0.19), max(S[1] - self.lengths[1] - self.radius['hand'], x[1] - 0.13), x[2] + CUSHION + self.radius['hand'] + w['above']])

    def with_arm(self, x0, R0):
        """The clamp keeps its place on the upper arm while that moves."""
        S, E, W, H = self.seen()
        U = frame(S - E, up=(0, -1, 1))
        return S + U @ x0, U @ R0

    def lay_down(self):
        S, E, *_ = self.seen()
        U = frame(S - E, up=(0, -1, 1))
        x0, R0 = U.T @ (self.cx - S), U.T @ self.cR
        goal, high, self.level = self.lap(), np.array([0, 0, 0.06]), True
        way, far = self.sweep(self.at, goal + high, self.think(goal + high)[1])
        there = lambda: self.at[2] < goal[2] + 0.15 and self.felt_pull[2] < 2.0          # noqa: E731    the lap carries the arm now
        clamp = lambda u: self.with_arm(x0, R0)                                        # noqa: E731
        if not self.go('lay the arm down', max(2.0, far / self.way['lift'] * 1.5), way, clamp):
            return False
        x = self.at.copy()
        return (self.go('lay the arm down', 1.0, None, clamp)
                and self.go('lay the arm down', 1.5, lambda u: x + u * (goal - x), clamp, there))

    def leave(self):
        """The jaws open just above the lap while the slim hand still carries what it carries, and the person's hand drops the last centimetre or two. Then it goes back and up."""
        self.jaws.closing, self.gives = False, False                                   # an arm that hangs from the shoulder pulls there with its own weight: nothing to give way to
        self.at, self.give, self.low = self.slim_at()[0] + self.felt_pull / self.way['spring'] - [0, 0, self.sag], 0.0, 0.0       # where it is now is right
        if not self.go('let go', 3.5, until=lambda: self.jaws.goal > self.jaws.wide - 0.01) or not self.go('let go', 0.3):
            return False
        self.at, self.R, self.jaws.want = self.slim_at()[0], self.tube_at()[1], float(self.d.qpos[self.jaws.wadr])
        self.take(False)
        x, R, back = self.at.copy(), self.R.copy(), self.slim_at()[1][:, 1]
        back[2] = min(back[2], -0.2)                                                    # back, and up from the cushion
        return self.go('leave', 0.5, lambda u: (x + [0, 0, 0.02 * u], R)) and self.go('leave', 1.5, lambda u: (x + [0, 0, 0.02] - 0.30 * u * back, R)) and self.go('rest', 1.0)

    def row(self):
        p = self.peak
        return dict(held=round(self.held, 2), end=round(self.end, 2), loose=round(self.loose, 2), peak=round(p['all'], 1), cloth=round(p['cloth'], 1), robot=round(p['robot'], 1), hold=round(p['hold'], 1), edge=round(p['edge'], 1),
                    after=round(max(self.log.get((k, 'robot'), 0.0) for k in ('let go', 'leave', 'rest', 'sleeve let go')), 1), traction=round(p['traction'] / self.arm_weight, 2), lies=round(self.log.get(('hang', 'traction'), 0.0) / self.arm_weight, 2), raised=round(np.degrees(p['raised'])), time=round(self.d.time, 1), tug=round(self.hardest, 1), why=self.why,
                    more='%s %s %.3f again %d tries %d %d' % (self.first, self.thought, self.room, getattr(self, 'again', 0), getattr(self, 'takes', 0), getattr(self, 'tries', 0)))
