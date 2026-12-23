"""Two ideal hands put the gown on: the script, without a robot (card 359).

What it knows, as in the sleeve cards: where the person's arms are, all wrong by the same 2 cm, and where the gown is.
"""
import mujoco
import numpy as np

from assistive_mujoco.envs.human_creation import body_name
from tools.generalization import variants
from tools.gown.people import person_of
from tools.gown.scene import SIDES, SPEED, Arm, GownEnv, through, up_the_arm

WAY = dict(hold='seam', pose='level', lead='ring', together=0.05, start=0.10, v=0.06, gain=1.0, pull=0.12, clear=0.03, thread=0.17, lift=0.0, reach=0.80, above=0.06, base=0.35, mid=0.03, over=0.03, back=0.09, high2=0.10, vover=0.10,
           calm=4.0, stop=9.0, soft=1, stagger=0.0, tries=6, shift=0.03, neck=0.20, creep=0.15, vback=0.25, snug=0.12, enough=6.5, centre=0.03, give=0.4, stages=3, tie=20.0, limit=60.0, after=10.0, wrong=0.02, blur=0.0, round=0, round_neck=0.0, away=(0.0, 0.05, 0.15), friction='old', caught=0.10, stir=0.02, stir_hz=1.2, stir_to='all', aside=0.06, out=0.30)
ASIDE = ((0, 0), (0, 1), (0, -1), (1, 0), (-1, 0), (0, 0))     # where the next tries go: outward and up, in units of ``shift``
TURN = 1.0                                              # rad/s, the most a hand turns


def scene_of(number, way):
    """The scene with this person's body and arms; models are not kept, every person has their own."""
    left, right, tall, thick = person_of(number, way['pose'])

    def make_human(cls):
        from assistive_mujoco.envs.dressing import LEFT_ARM_JOINTS
        from assistive_mujoco.envs.human_params import RIGHT_ARM_JOINTS
        from tools.gown.scene import both_arms
        return variants._GenderSizedHuman(LEFT_ARM_JOINTS + RIGHT_ARM_JOINTS, both_arms(left, right), tall, thick, {})
    name = 'Gown_%d_%s_%s' % (number, way['pose'], way['hold'])
    return type(name, (GownEnv,), dict(make_human=classmethod(make_human), GOWN=way['hold'], __module__=__name__, __qualname__=name))


def capped(v, most):
    return v * min(1.0, most / max(float(np.linalg.norm(v)), 1e-9))


def turning(a, b):
    """The shortest rotation (matrix) from direction ``a`` to ``b``."""
    v, c = np.cross(a, b), float(a @ b)
    K = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])
    return np.eye(3) + K + K @ K / (1 + c) if c > -0.999 else np.diag([-1.0, -1.0, 1.0])


class Dresser:
    TITLE = 'Hospital gown, two ideal hands'

    def __init__(self, number, take=None, **way):
        self.way = w = dict(WAY, **way)
        from assistive_mujoco.envs.env import _MODEL_CACHE
        _MODEL_CACHE.clear()
        e = self.env = self.make(number, w)
        e.reset(seed=number)
        if w['friction'] == 'true':                                                          # cloth grips as much as it is told to, also when pressed and slow (card 381); 'old' is MuJoCo's usual contact
            e.sim.model.opt.cone, e.sim.model.opt.impratio = mujoco.mjtCone.mjCONE_ELLIPTIC, 100.0
        self.g, self.d, self.take = e.gown, e.sim.data, take
        n = np.random.default_rng([341, number]).normal(size=3)
        self.wrong = w['wrong'] * n / np.linalg.norm(n)
        n = np.random.default_rng([342, number]).normal(size=(2, 3))
        self.blur = {s: w['blur'] * v / np.linalg.norm(v) for s, v in zip(SIDES, n)}         # how wrong each sleeve is seen (m)
        self.t, self.now, self.felt, self.peak, self.phase = 0, 0.0, 0.0, 0.0, 'hang'
        self.peaks, self.closed, self.failed = {}, False, False
        self.hand, self.goal, self.width, self.look = {}, {}, {}, {}
        self.hang()

    def make(self, number, way):
        return scene_of(number, way)()

    # ---------------------------------------------------------------- what it sees
    def arm(self, s):
        a = Arm(self.env, s)
        for k in ('shoulder', 'elbow', 'wrist', 'tip'):
            setattr(a, k, getattr(a, k) + self.wrong)
        return a

    def opening(self, s):
        return self.g.ring(s, self.way['lead']).mean(axis=0) + self.blur[s]

    # ---------------------------------------------------------------- the hands
    def hang(self):
        """The gown hangs from both hands in front of the finger tips, not touching the person, for 1.5 s."""
        g, w = self.g, self.way
        arms = {s: self.arm(s) for s in SIDES}
        front = np.mean([arms[s].tip + w['start'] * arms[s].along for s in SIDES], axis=0)
        front[1] = min([arms[s].tip[1] for s in SIDES] + [-0.72]) - w['start']           # and in front of the feet
        off = front - np.mean([g.ring(s, 'armhole', g.vertices).mean(axis=0) for s in SIDES], axis=0)
        g.place(g.vertices + off)
        for s in SIDES:
            self.hand[s] = g.hold[s][1] + off
            self.goal[s] = self.hand[s].copy()
            self.width[s] = self.look[s] = g.hold[s][2].copy()                 # the direction of the clamp's width, now and wanted
        self.long = {s: float((g.vertices[g.corner(s)] - g.hold[s][1]) @ g.hold[s][2]) for s in SIDES}       # m from the hand to the corner it carries
        self.put()
        self.env.sim.substep_hooks[:] = [self.move]
        self.env.sim.forward()
        for _ in range(15):
            self.step()
        self.rest = {s: self.hand[s] - self.opening(s) for s in SIDES}

    def put(self):
        for s in SIDES:
            i = self.g.mocap[s]
            self.d.mocap_pos[i] = self.hand[s]
            mujoco.mju_mat2Quat(self.d.mocap_quat[i], turning(self.g.hold[s][2], self.width[s]).ravel())

    def move(self):
        for s in SIDES:
            self.hand[s] = self.hand[s] + capped(self.goal[s] - self.hand[s], SPEED * self.env.sim.timestep)
            w = self.width[s] + capped(self.look[s] - self.width[s], TURN * self.env.sim.timestep)
            self.width[s] = w / np.linalg.norm(w)
            if self.way['round'] and self.phase != 'let go':
                self.hand[s] = self.keep_clear(self.hand[s], self.width[s], self.long[s])
        self.put()

    def step(self):
        e, self.caps = self.env, self.capsules()
        e.update_human_targets()
        most = [0.0]
        e.sim.on_substep = lambda: most.append(self.press())                      # read at every physics step, a hundred times a second
        e.sim.step()
        self.t += 1
        self.now = self.press()
        self.felt = self.feel()
        most = max(most + [self.now])
        self.peak = max(self.peak, most)
        self.peaks[self.phase] = max(self.peaks.get(self.phase, 0.0), most)
        if self.take is not None and self.t % 2 == 0:
            self.film()

    def film(self):
        focus = [[x, y, z] for x in (-0.45, 0.45) for y, z in ((0.25, 1.45), (-0.75, 0.45))]
        self.take.add(self.env.sim.model, self.d, focus, self.TITLE, 'plain', '%.0f s   %.1f N   %s' % (self.t / 10, self.now, self.phase))

    def press(self):
        """All that presses on the person now (N): cloth, strap and hands."""
        e = self.env
        return float(sum(np.linalg.norm(c[2]) for c in e.sim.flex_contacts(self.g.flex_id, e.human_geoms))) + self.g.strap_on_neck() + self.hands_on_person()

    def hands_on_person(self):
        """What the hands themselves press on the person (N); ideal hands have no body."""
        return 0.0

    def stuck(self):
        """Can the hands not get where the script wants them? Ideal hands always can."""
        return False

    def feel(self):
        """The press on the person that the script goes by (N): here the true one, as a sensing sleeve on the person would give it."""
        return self.now

    def pace(self):
        """1 while the cloth presses less than ``calm`` (N), down to 0 at ``stop``."""
        c, s = self.way['calm'], self.way['stop']
        return float(np.clip((s - self.felt) / max(s - c, 1e-9), 0, 1)) if s < 1e8 else 1.0

    def capsules(self):
        """The parts of the person the hands keep away from: (one end, other end, radius), as the hands take them to be."""
        m, out = self.env.sim.model, []
        for g in self.env.human_geoms:
            part = m.body(m.geom_bodyid[g]).name.split('/')[-1]
            if m.geom_type[g] == mujoco.mjtGeom.mjGEOM_CAPSULE and part.endswith(('upperarm', 'forearm', 'pecs', 'neck', 'chest')):
                x, along = self.d.geom_xpos[g] + self.wrong, self.d.geom_xmat[g].reshape(3, 3)[:, 2] * m.geom_size[g][1]
                out.append((x - along, x + along, m.geom_size[g][0]))
            elif part.endswith('_hand') and m.geom_type[g] == mujoco.mjtGeom.mjGEOM_SPHERE:
                x = self.d.geom_xpos[g] + self.wrong
                out.append((x, x, m.geom_size[g][0]))
            elif part == 'head' and m.geom_type[g] != mujoco.mjtGeom.mjGEOM_CAPSULE:
                x = self.d.geom_xpos[g] + self.wrong
                out.append((x, x, float(np.linalg.norm(m.geom_size[g][:2]))))
        return out

    def keep_clear(self, goal, width, long):
        """``goal`` moved so far that no part of the clamp comes closer to the person than ``clear`` (m)."""
        for _ in range(3):
            push = np.zeros(3)
            for a, b, r in self.caps:
                for x in (0.0, 0.5, 1.0):
                    p, ab = goal + x * long * width, b - a
                    q = a + np.clip((p - a) @ ab / max(ab @ ab, 1e-12), 0, 1) * ab
                    d = float(np.linalg.norm(p - q))
                    if d < r + self.way['clear'] and (r + self.way['clear'] - d) > np.linalg.norm(push):
                        push = (r + self.way['clear'] - d) * (p - q) / max(d, 1e-9)
            if not push.any():
                break
            goal = goal + push
        return goal

    # ---------------------------------------------------------------- the script
    def dress(self):
        """The openings go in front of the finger tips, over the hands, along the forearms and up the upper arms, both sides together."""
        w, at, done = self.way, {s: 0.0 for s in SIDES}, {}
        self.phase, self.say = 'opening to the hands', {}
        ready, left_over = {s: False for s in SIDES}, {s: 0.0 for s in SIDES}
        self.tries, since, beside = {s: 1 for s in SIDES}, {s: self.t for s in SIDES}, {s: 0 for s in SIDES}
        back, free, waited = {s: False for s in SIDES}, {s: 0 for s in SIDES}, {s: 0 for s in SIDES}
        for _ in range(int(w['limit'] * 10)):
            for s in SIDES:
                a = self.arm(s)
                way = np.array([a.tip + w['thread'] * a.along, a.tip, a.elbow, a.elbow + w['reach'] * (a.shoulder - a.elbow)])
                way[2:, 2] += w['lift']
                far = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(way, axis=0), axis=1))])
                past = float((a.tip - self.opening(s)) @ a.along)                       # how far the sleeve's middle is past the finger tips
                missed = not self.in_sleeve(s) and (past > 0.04 or at[s] - w['thread'] - past > 0.12)
                missed = missed or past > w['caught'] and not self.out_of_cuff(s)       # the finger tips hang in the limp cuff
                beside[s] = beside[s] + 1 if missed else 0
                if at[s] > w['thread'] + 0.08 and at[s] < far[2] and beside[s] > 5:
                    if self.tries[s] == w['tries']:                                  # that was the last one
                        self.failed = True
                        break
                    back[s], ready[s], free[s], waited[s] = True, False, 0, 0                                 # the arm is beside the sleeve: back the way it came, and once more a little aside
                    self.tries[s] += 1
                if back[s]:
                    clear = at[s] <= 0 and self.hangs_free(s, a)
                    since[s], beside[s], free[s] = self.t, 0, free[s] + 1 if clear else 0
                    if not clear:                                                   # until the sleeve is off the fingers and hangs free again
                        at[s] = max(-w['out'], at[s] - w['vback'] * 0.1)
                        waited[s] = waited[s] + 1 if at[s] == -w['out'] else 0
                    back[s] = free[s] < 5 and waited[s] < 20
                target = np.array([np.interp(at[s], far, way[:, k]) for k in range(3)]) + max(0.0, -at[s]) * a.along
                target += w['shift'] * np.array([ASIDE[self.tries[s] - 1][0] * (1 if s == 'left' else -1), 0, ASIDE[self.tries[s] - 1][1]]) * float(np.clip(1.5 - at[s] / far[1], 0, 1))
                if w['centre'] and at[s] < far[1] + 0.14:
                    target = target - self.aside(s, a)                              # the finger tips to the middle of the sleeve just ahead of them
                if w['stir'] and (back[s] or w['thread'] - 0.06 < at[s] < (far[1] + 0.14 if w['stir_to'] == 'cuff' else far[-1] + 1)):      # small circles across the arm: they open the limp cuff and let the cloth slide
                    u = np.cross(a.along, [0, 0, 1.0])
                    turn = 2 * np.pi * w['stir_hz'] * self.t / 10
                    target = target + w['stir'] * (np.cos(turn) * u / np.linalg.norm(u) + np.sin(turn) * np.cross(u / np.linalg.norm(u), a.along))
                miss = target - self.opening(s)
                if not ready[s] and not back[s]:
                    ready[s] = np.linalg.norm(miss) < 0.03 or self.t > since[s] + 40
                if not all(ready.values()):
                    left_over[s] = far[-1] + (w['stagger'] if s == 'right' else 0.0)
                else:
                    self.phase = 'up the arms'
                    lag = min(1.0, max(w['creep'], 1.5 - np.linalg.norm(miss) / 0.08))
                    other = left_over['right' if s == 'left' else 'left']
                    mine = left_over[s]
                    lead = max(0.0, other - mine) / w['together']                       # how far this side is ahead of the other
                    at[s] = min(at[s] + w['v'] * 0.1 * self.pace() * lag * max(0.0, 1.0 - lead), far[-1])
                    left_over[s] = far[-1] - at[s] + (w['stagger'] if s == 'right' and at[s] < far[-1] else 0.0)
                    if at[s] >= far[-1]:
                        done.setdefault(s, self.t)
                self.goal[s] = target + self.rest[s] + w['gain'] * (self.pace() if w['soft'] else 1.0) * capped((self.hand[s] - self.opening(s)) - self.rest[s], w['pull'])
                wanted = self.goal[s]
                self.goal[s] = self.keep_clear(wanted, self.look[s], self.long[s])
                self.say[s] = (at[s], far[-1], miss, self.goal[s] - wanted, self.hand[s] - self.opening(s) - self.rest[s])
            self.failed = self.failed or self.stuck()
            if self.failed:
                break
            self.step()
            if len(done) == 2 and self.t > max(done.values()) + 8:
                break
        else:                                                                       # out of time: over the shoulders only if both sleeves are nearly up
            self.failed = any(at[s] < far[-1] - 0.15 or not self.in_sleeve(s) for s in SIDES)
        self.held = [up_the_arm(self.env, s) for s in SIDES]
        if self.failed:                                                             # give up gently: open the clamps, and away upwards
            for s in SIDES:
                self.g.let_go(s)
                self.goal[s] = self.hand[s] + [0, 0, 0.15]
            for _ in range(20):
                self.step()

    def in_sleeve(self, s):
        """Does the arm go through the sleeve's middle or its cuff? Seen, not felt."""
        line = Arm(self.env, s).line
        return through(self.g.ring(s), line)[0] != 0 or through(self.g.cuff(s), line)[0] != 0

    def out_of_cuff(self, s):
        """Has the hand come out of the sleeve's end? Seen."""
        return through(self.g.cuff(s), Arm(self.env, s).line)[0] != 0

    def hangs_free(self, s, a):
        """Is the opening in front of the finger tips and the sleeve stretched out ahead of it, not crumpled on them? Seen."""
        opening, end = (float((x.mean(axis=0) - a.tip) @ a.along) for x in (self.g.ring(s, 'armhole'), self.g.cuff(s)))
        return opening > 0.06 and end - opening > 0.06

    def aside(self, s, a):
        """How far the sleeve's middle line, just ahead of the finger tips, lies beside its ring (m, across the arm). Seen."""
        c = np.array([self.g.ring(s, 'armhole').mean(axis=0), self.g.ring(s).mean(axis=0), self.g.cuff(s).mean(axis=0)])
        x = (c - a.tip) @ a.along
        i = np.argsort(x)
        p = np.array([np.interp(self.way['centre'], x[i], c[i, k]) for k in range(3)]) - c[1]
        return capped(p - (p @ a.along) * a.along, self.way['aside'])

    def neck_at(self):
        return self.d.xpos[self.env.sim.model.body(body_name('neck')).id] + self.wrong

    def behind_neck(self):
        p, n = self.g.positions(), self.neck_at()
        return all(p[self.g.corner(s)][1] > n[1] + 0.05 for s in SIDES)

    def shoulder_radius(self):
        m = self.env.sim.model
        return float(max(m.geom_size[g][0] for g in self.env.human_geoms if m.body(m.geom_bodyid[g]).name.endswith('_pecs')))

    def over_place(self, s, at, give, hand0, tip0):
        """The hand's place and the clamp's direction ``at`` (0 to 1) of the way over the shoulder, from the hand and the clamp's tip at its start; and the way's length."""
        w, a, n, out = self.way, self.arm(s), self.neck_at(), 1 if s == 'left' else -1
        top = a.shoulder + (w['base'] + give) * (a.elbow - a.shoulder) * [1, 1, 0] + [0, 0, w['above']]
        hand = [hand0, top + [0, 0, 0.02], top, top]
        tip = [tip0, a.shoulder + [-0.03 * out, w['mid'], self.shoulder_radius() + 0.12], n + [out * w['round_neck'], w['back'], w['high2'] + 0.02], n + [out * w['over'], w['back'], w['high2']]]
        if not w['round_neck']:
            del hand[2], tip[2]
        b, c = (np.array([np.interp(at, np.linspace(0, 1, len(x)), np.array(x)[:, k]) for k in range(3)]) for x in (hand, tip))
        look = (c - b) / np.linalg.norm(c - b)
        return c - self.long[s] * look, look, float(np.linalg.norm(np.diff(tip, axis=0), axis=1).sum())

    def over(self):
        """The hands go up over the shoulders and to the back of the neck; there the gown's two corners snap together, if it has a closure."""
        w, self.phase = self.way, 'over the shoulders'
        long, at, give = self.long, 0.0, 0.0
        begin = {s: (self.hand[s].copy(), self.hand[s] + long[s] * self.width[s]) for s in SIDES}
        best, last = 1.0, self.t
        for _ in range(int(w['tie'] * 10)):
            for s in SIDES:
                goal, self.look[s], far = self.over_place(s, at, give, *begin[s])
                self.goal[s] = self.keep_clear(goal, self.look[s], long[s])
            self.step()
            give = float(np.clip(give + (0.02 if self.felt > 0.5 * (w['calm'] + w['stop']) else -0.005), 0, w['give']))     # a tight gown: back down the arm
            behind = max(np.linalg.norm(self.goal[s] - self.hand[s]) + long[s] * np.linalg.norm(self.look[s] - self.width[s]) for s in SIDES)
            if behind < 0.04:
                at = min(1.0, at + w['vover'] * 0.1 / far * self.pace())
            gap = self.g.neck_gap()
            if gap < best - 0.005:
                best, last = gap, self.t
            ends = at >= 1 and behind < 0.01 or self.t > last + 20 and self.behind_neck()             # there, or no nearer for 2 s
            if w['neck'] and self.behind_neck() and (gap <= w['snug'] or self.felt > w['enough'] or ends) and self.g.close_neck(w['neck']):
                self.closed = True
            if self.closed or ends and gap <= w['neck'] or self.stuck():
                break
        self.gap = self.g.neck_gap()
        if self.closed:
            for _ in range(5):
                self.step()

    def let_go(self):
        self.phase, w = 'let go', self.way
        for s in SIDES:
            self.g.let_go(s)
            self.goal[s] = self.hand[s] + np.array(w['away']) * [1 if s == 'left' else -1, 1, 1]
        self.lowest = [1.0, 1.0]
        for _ in range(int(self.way['after'] * 10)):
            self.step()
            self.after = [up_the_arm(self.env, s) for s in SIDES]
            self.lowest = [min(a, b) for a, b in zip(self.lowest, self.after)]

    def run(self):
        self.dress()
        self.over_up, self.after, self.lowest = self.held, [0.0, 0.0], [0.0, 0.0]
        if self.way['stages'] < 2 or self.failed:
            return self
        self.over()
        self.over_up = [up_the_arm(self.env, s) for s in SIDES]
        self.let_go()
        return self
