"""Two ideal hands put the sleeve on the limp arm: the script, without a robot (card #369).

The first hand is slim and long and goes through the sleeve from the start, as a carer's does. It takes the person's hand where it lies, lifts it and holds it. The second
hand holds the sleeve's shoulder end and draws it along the first one, over the person's hand, along the forearm and up the upper arm. Then the arm goes back to where it
lay, and the slim hand lets go and leaves through the cuff.
"""
import mujoco
import numpy as np

from assistive_mujoco.envs.agents.sleeve import CLOTH_CONTACT_BIT
from assistive_mujoco.envs.human_creation import PREFIX
from tools.limp_arm.scene import STEP, TOOL_BIT, Scene, frame, quat, rotation

WAY = dict(straight=0.88, below=5.0, out=20.0,           # where the hand is held: distance from the shoulder (share of the arm's length), degrees below level, degrees to the side
           lift=0.10, draw=0.08, carry=0.25,             # m/s: lifting the arm, drawing the sleeve over it, moving without load
           high=0.09, over=0.045,                        # m: the clamp above the middle of the limb; and above the skin where that is more
           upto=0.72, tilt=0.5,                          # how far up the upper arm the sleeve's middle is led; how much the clamp turns with the limb
           calm=4.0, stop=9.0,                           # N: the drawing slows down from here to here
           spring=1500.0, damp=60.0,                     # N/m, N s/m: how the slim hand holds on
           most=0.80, feel=1, yields=0.15, back=0.02,    # it gives way when the shoulder is pulled with more than this share of the arm's weight, at most so fast; and returns so fast (m/s)
           strong=1.2,                                   # the slim hand never holds or pulls with more than this times the arm's weight
           lifts=1, draws=1, tube=0.018, long=0.50, wrong=0.0)


BOWS = (0, 15, -15, 30, -30, 45, 60)                        # degrees: how far the hand goes round on the way, to pass the armrest


def capped(v, most):
    return v * min(1.0, most / max(float(np.linalg.norm(v)), 1e-12))


def smooth(u):
    u = min(1.0, max(0.0, u))
    return u * u * (3 - 2 * u)


class Hold(Scene):
    """Holding the person's hand: like a spring, never with more than ``strong`` times the arm's weight, and giving way towards the shoulder before that is pulled too hard."""

    def __init__(self, who=None, way=None, cloth=True):
        self.way, self.holds, self.felt_pull, self.give, self.hold_force = {**WAY, **(way or {})}, False, np.zeros(3), 0.0, 0.0
        super().__init__(who, cloth)

    def guess_weight(self):
        """What the hands take the arm to weigh (N): up to 15 % wrong."""
        self.guess = self.arm_weight * (1 + 0.15 * float(np.random.default_rng([371, self.who['person'] + 5]).uniform(-1, 1)))

    def control(self):
        d, w = self.d, self.way
        d.qfrc_applied[self.dof] = 0
        if not self.holds:
            return
        S, E, W, H = self.arm()
        v = np.zeros(6)
        mujoco.mj_objectVelocity(self.m, d, mujoco.mjtObj.mjOBJ_GEOM, self.gh, v, 0)
        home = (S - H) / np.linalg.norm(S - H)
        if w['feel']:
            u = (E - S) / np.linalg.norm(E - S)
            self.pulls = float(u @ (self.felt_pull - [0, 0, self.guess]))             # what the shoulder must feel along the upper arm, from the hand's own force and the arm's weight
            over = self.pulls / self.guess - w['most']
            self.give = min(0.2, max(0.0, self.give + STEP * (min(w['yields'], 1.0 * over) if over > 0 else -w['back'] if over < -0.1 else 0.0)))
        f = capped(w['spring'] * (self.at + self.give * home - H), w['strong'] * self.guess) - w['damp'] * v[3:]
        self.felt_pull += STEP / 0.05 * (f - self.felt_pull)
        self.hold_force = float(np.linalg.norm(f))
        q = np.zeros(self.m.nv)
        mujoco.mj_applyFT(self.m, d, f, np.zeros(3), H, self.W, q)
        d.qfrc_applied[self.dof] = q[self.dof]
        self.peak['hold'] = max(self.peak['hold'], self.hold_force)

    def take(self, yes=True):
        self.holds, self.give, self.felt_pull = yes, 0.0, np.zeros(3)

    def seen(self):
        return self.arm()

    def sweep(self, x0, x1, bow):
        """The hand's way from ``x0`` to ``x1`` round the shoulder: distance, height and side change evenly, so the arm is never stretched on the way; ``bow`` (degrees) further
        out in between. Returns it as a function of the share that is done, and its length."""
        S = self.seen()[0]

        def polar(x):
            v = x - S
            return np.array([np.linalg.norm(v), np.arcsin(v[2] / np.linalg.norm(v)), np.arctan2(v[0], -v[1])])
        a, b = polar(x0), polar(x1)

        def f(u):
            r, e, o = a + u * (b - a)
            o = o + np.radians(bow) * np.sin(np.pi * u)
            return S + r * np.array([np.sin(o) * np.cos(e), -np.cos(o) * np.cos(e), np.sin(e)])
        return f, float(sum(np.linalg.norm(f(k / 20 + 0.05) - f(k / 20)) for k in range(20)))

    def carry(self, way, far):
        """Only in thought: the held hand goes along ``way``. How much it goes wrong: the hardest pull on the shoulder (share of the arm's weight), more if the hand stays behind."""
        n, bad = int(max(2.0, far / self.way['lift'] * 1.5) / STEP), 0.0
        for k in range(n + 100):
            self.at = way(smooth(k / n))
            self.control()
            mujoco.mj_step(self.m, self.d)
            if k % 10 == 0:
                bad = max(bad, float(self.d.sensordata[self.sensor + 2]) / self.guess, 1.0 + 10 * (float(np.linalg.norm(self.at - self.d.geom_xpos[self.gh])) - 0.06 - self.give))
            if bad > 3:
                break
        return bad


class Hands(Hold):
    TITLE = 'two ideal hands'

    def __init__(self, who=None, watch=None, **way):
        self.watch = watch
        n = np.random.default_rng([370, (who or {}).get('person', 0) + 5]).normal(size=3)
        self.wrong = {**WAY, **way}['wrong'] * n / np.linalg.norm(n)       # the hands take the arm to be this far off
        super().__init__(who, way)

    # ------------------------------------------------------------- what they are
    def tools(self, spec):
        w = self.way
        r = float(spec.geom(PREFIX + 'left_hand').size[0])
        h = spec.worldbody.add_body(name='slim', mocap=True, pos=[0, -1.5, 1.0])
        self.slim_geoms(h, r, w)
        h.add_site(name='slim', group=4)
        a = spec.body('cloth/anchor')                                # the clamp, drawn only
        a.add_geom(name='clamp', type=mujoco.mjtGeom.mjGEOM_BOX, size=[0.05, 0.012, 0.010], pos=[0, 0, 0.0], contype=0, conaffinity=0, rgba=[0.95, 0.55, 0.15, 1])

    def slim_geoms(self, h, r, w):
        """The slim hand: a tube, and four fingers bent round the person's hand."""
        look = dict(contype=TOOL_BIT | CLOTH_CONTACT_BIT, conaffinity=0, friction=[0.3, 0.005, 0.0001], rgba=[0.20, 0.45, 0.80, 1], mass=0.0)
        h.add_geom(name='tube', type=mujoco.mjtGeom.mjGEOM_CAPSULE, fromto=[0, -(r + 0.03), 0, 0, -(r + 0.03 + w['long']), 0], size=[w['tube'], 0, 0], **look)
        c = r + 0.006
        for k, t in enumerate(np.radians([45, 135, 225, 315])):
            u, v = np.cos(t), np.sin(t)
            p = [np.array([0, -(r + 0.03), 0])] + [np.array([c * np.cos(q) * u, c * np.sin(q), c * np.cos(q) * v]) for q in np.radians([-55, -20, 15])]
            for i, (a, b) in enumerate(zip(p, p[1:])):
                h.add_geom(name='finger%d%d' % (k, i), type=mujoco.mjtGeom.mjGEOM_CAPSULE, fromto=[*a, *b], size=[0.006, 0, 0], **look)

    def bind_tools(self):
        m = self.m
        self.slim = int(m.body_mocapid[m.body('slim').id])
        self.clamp = self.sleeve.anchor_mocap
        self.guess_weight()
        self.settle()
        S, E, W, H = self.seen()
        self.rest = H.copy()                                         # where the hand lies
        self.home = [x.copy() for x in (S, E, W, H)]
        a = self.reach_direction()
        self.at, self.R = H - 0.12 * a, frame(a)
        self.cx, self.cR = self.beside(self.at, self.R, -(self.radius['hand'] + 0.05))
        self.put()
        self.hang()

    def reach_direction(self):
        """The way the slim hand comes to the person's hand: along the forearm, but never from below, and from the front."""
        S, E, W, H = self.seen()
        a = E - H
        a = a / np.linalg.norm(a)
        a[2] = np.clip(a[2], -0.6, -0.15) if a[2] < 0.3 else -0.15   # it points down towards the hand
        a[1] = max(a[1], 0.6)
        return a / np.linalg.norm(a)

    def beside(self, at, R, y):
        """The clamp when the sleeve's shoulder end is ``y`` along the slim hand (0: the middle of the person's hand)."""
        return at + R @ np.array([0, y, self.way['high']]), R

    def hang(self):
        """The sleeve is on the slim hand from the start."""
        d, c = self.d, self.sleeve
        x = self.cx + self.held_at @ self.cR.T
        d.qpos[c.qadr] = x - (c.vertices - c.top + c.REFERENCE)
        d.qvel[c.dofadr] = 0
        mujoco.mj_forward(self.m, d)

    # ------------------------------------------------------------- moving them
    def seen(self):
        return tuple(x + self.wrong for x in self.arm())

    def put(self):
        d = self.d
        d.mocap_pos[self.slim], d.mocap_quat[self.slim] = d.geom_xpos[self.gh] if self.holds else self.at, quat(self.R)
        d.mocap_pos[self.clamp], d.mocap_quat[self.clamp] = self.cx, quat(self.cR)

    def go(self, name, seconds, slim=None, clamp=None):
        """Both hands move for ``seconds``; ``slim`` and ``clamp`` give (place, turn) from the share of the time that has passed."""
        self.stage = name
        n = max(1, int(round(seconds / STEP)))
        for k in range(n):
            u = smooth((k + 1) / n)
            if slim is not None:
                self.at, self.R = slim(u)
            if clamp is not None:
                self.cx, self.cR = clamp(u)
            self.put()
            if not self.step(watch=self.watch):
                return False
        return True

    def think(self, goal):
        """The hands go through several ways to ``goal`` in thought first, in a simulation of their own without the sleeve, in which the arm's angles are up to 3 degrees and its
        weight up to 15 % wrong and spasms are not known, and take the gentlest."""
        mind = Hold({**self.who, 'tone': 0.0}, self.way, cloth=False)
        mind.guess = self.guess
        r = np.random.default_rng([372, self.who['person'] + 5])
        q = np.clip(self.d.qpos[self.adr] + np.radians(3) * r.uniform(-1, 1, len(self.adr)), mind.range[:, 0], mind.range[:, 1])
        best = None
        for bow in BOWS:
            mujoco.mj_resetData(mind.m, mind.d)
            mind.d.qpos[mind.adr] = q
            mujoco.mj_forward(mind.m, mind.d)
            H = mind.arm()[3]
            mind.take()
            mind.at = H
            way, far = mind.sweep(H, goal, bow)
            bad = mind.carry(way, far)
            if best is None or bad < best[0] - 0.02:
                best = bad, bow
        self.thought = best
        return best[1]

    def between(self, x0, R0, x1, R1):
        q0, q1 = quat(R0), quat(R1)
        if q0 @ q1 < 0:
            q1 = -q1

        def f(u):
            q = (1 - u) * q0 + u * q1
            return x0 + u * (x1 - x0), rotation(q / np.linalg.norm(q))
        return f

    # ------------------------------------------------------------- the script
    def hold_place(self):
        """Where the hand is held while the sleeve goes on, and the way the slim hand points there (towards the arm)."""
        w = self.way
        S, *_ = self.seen()
        L = sum(self.lengths) + self.radius['hand']
        out, e = np.radians(w['out']), np.radians(w['below'])
        v = np.array([np.sin(out) * np.cos(e), -np.cos(out) * np.cos(e), -np.sin(e)])
        far = min(w['straight'], self.reach_most())
        return S + far * L * v, frame(-v * [1, 1, 0.3])

    def reach_most(self):
        """An elbow that stays bent leaves the hand nearer to the shoulder."""
        a, b = self.lengths[0], self.lengths[1] + self.radius['hand']
        c = np.pi - (self.who['bent'] + np.radians(12) * (self.who['bent'] > 0))
        return float(np.sqrt(a * a + b * b - 2 * a * b * np.cos(c)) / (a + b))

    def line(self):
        """The line that the sleeve follows: (points from the slim hand's root to the shoulder, height of the clamp above each)."""
        S, E, W, H = self.seen()
        w, r = self.way, self.radius
        root = H - self.R[:, 1] * (r['hand'] + 0.05)
        P = np.array([root, H, W, E, S])
        up = np.array([w['high'], max(w['high'], r['hand'] + w['over']), max(w['high'], r['fore'] + w['over']), max(w['high'], r['upper'] + w['over']), 0.106 * self.who['thickness'] + w['over']])
        return P, up

    def on_line(self, s, P, up):
        """(the clamp's place and turn) when the sleeve's shoulder end is ``s`` metres along the line."""
        far = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
        f = lambda x: np.array([np.interp(x, far, P[:, k]) for k in range(3)])       # noqa: E731
        s = min(s, far[-1] + 0.10)
        beyond = max(0.0, s - far[-1])
        x = f(s) + beyond * (P[-1] - P[-2]) / np.linalg.norm(P[-1] - P[-2])
        a = f(min(s + 0.05, far[-1])) - f(max(0.0, s - 0.08))                         # the limb's direction here, over 13 cm
        a = a / np.linalg.norm(a)
        a = a * [1, 1, self.way['tilt']]
        R = frame(a)
        return x + np.interp(s, far, up) * (0.5 * R[:, 2] + 0.5 * np.array([0, 0, 1.0])), R

    def length(self, P):
        return np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])

    def pace(self):
        c, s = self.way['calm'], self.way['stop']
        return float(np.clip((s - self.felt) / (s - c), 0, 1))

    def run(self):
        w, y0 = self.way, -(self.radius['hand'] + 0.05)
        self.d.time = 0.0
        along = lambda at, R: self.beside(self.arm()[3] if self.holds else at, R, y0)                                   # noqa: E731
        ride = lambda f: (lambda u: along(*f(u)))                                      # noqa: E731
        ok = self.go('hang', 0.8)
        _, _, _, H = self.seen()
        f = self.between(self.at, self.R, H, self.R)
        ok = ok and self.go('take the hand', 1.2, f, ride(f))
        self.take()
        self.is_grip[:-1] = [self.m.geom(g).name.startswith('finger') for g in range(self.m.ngeom)]
        if w['lifts']:
            x, R = self.hold_place()
            way, far = self.sweep(self.at, x, self.think(x))
            self.first = self.thought
            turn = self.between(self.at, self.R, x, R)
            f = lambda u: (way(u), turn(u)[1])                                         # noqa: E731
            ok = ok and self.go('lift the arm', max(2.0, far / w['lift'] * 1.5), f, ride(f))
            ok = ok and self.go('wait', 0.5)
        if ok and w['draws']:
            ok = self.draw()
        self.held = self.up() if ok else -2.0
        if ok and w['lifts']:
            ok = self.lay_down()
        if ok:
            ok = self.leave()
        self.end = self.up() if ok else -2.0
        return self

    def draw(self):
        """The sleeve goes from the slim hand over the person's hand, along the forearm and up the upper arm."""
        w, self.stage, self.felt = self.way, 'draw the sleeve', 0.0
        P, up = self.line()
        s, k, tail = 0.0, 0, 0.11                                    # the sleeve's middle is 11 cm behind its shoulder end
        for k in range(int(40 / STEP)):
            if k % 10 == 0:                                          # 50 times a second it looks where the arm is
                P, up = self.line()
                far = self.length(P)
                end = far[3] + w['upto'] * (far[4] - far[3]) + tail
            self.felt += 0.02 * (self.now['all'] - self.felt)
            s = min(end, s + w['draw'] * STEP * self.pace())
            x, R = self.on_line(s, P, up)
            self.cx = self.cx + capped(x - self.cx, 0.3 * STEP)
            f = self.between(self.cx, self.cR, self.cx, R)
            self.cR = f(0.01)[1]
            self.put()
            if not self.step(watch=self.watch):
                return False
            if s >= end and np.linalg.norm(x - self.cx) < 0.005:
                break
        self.s_end, self.time_drawn = end - far[4], k * STEP
        return self.go('wait', 0.5)

    def with_arm(self, S0, x0, R0):
        """The clamp keeps its place on the upper arm while that moves."""
        S, E, W, H = self.seen()
        U = frame(S - E, up=(0, -1, 1))
        return S + U @ x0, U @ R0

    def lap(self):
        """Where the hand is laid: on the thigh."""
        g = self.m.geom(PREFIX + 'left_thigh').id
        x, along, r = self.d.geom_xpos[g], self.d.geom_xmat[g].reshape(3, 3)[:, 2], self.m.geom_size[g][0]
        return x + 0.02 * along * np.sign(-along[1]) + [-0.02, 0, r + self.radius['hand'] + 0.01] + self.wrong

    def lay_down(self):
        S, E, *_ = self.seen()
        U = frame(S - E, up=(0, -1, 1))
        x0, R0 = U.T @ (self.cx - S), U.T @ self.cR
        goal = self.lap()
        way, far = self.sweep(self.at, goal, self.think(goal))
        a = self.R[:, 1].copy()
        turn = self.between(self.at, self.R, goal, frame(a * [1, 1, 0] + [0, 0, -0.35]))
        f = lambda u: (way(u), turn(u)[1])                                             # noqa: E731
        return self.go('lay the arm down', max(2.0, far / self.way['lift'] * 1.5), f, lambda u: self.with_arm(S, x0, R0))

    def leave(self):
        self.at = self.arm()[3]
        self.take(False)
        ok = self.go('let go', 0.5)
        x, R = self.at.copy(), self.R.copy()
        return ok and self.go('leave', 1.5, lambda u: (x - 0.30 * u * R[:, 1], R)) and self.go('rest', 1.0)

    def row(self):
        p = self.peak
        return dict(held=round(self.held, 2), end=round(self.end, 2), peak=round(p['all'], 1), cloth=round(p['cloth'], 1), robot=round(p['robot'], 1), hold=round(p['hold'], 1),
                    traction=round(p['traction'] / self.arm_weight, 2), more='%s %s' % (getattr(self, 'first', ''), getattr(self, 'thought', '')), raised=round(np.degrees(p['raised'])), time=round(self.d.time, 1), why=self.why)
