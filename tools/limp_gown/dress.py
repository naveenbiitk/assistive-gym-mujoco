"""Three ideal hands put the whole gown on a person with one limp arm (hub card #405).

1. The slim hand, already in the gown's left sleeve, takes the limp hand where it lies, lifts the arm and holds it out (tools/limp_arm/hands.py). The gown rides on its tube meanwhile.
2. The two hoops go up both arms, the limp one ahead, and the tabs close behind the neck (tools/cotton_gown/dress.py). The tools let go and leave.
3. The slim hand lays the arm on the lap cushion, lets go and leaves through the cuff. Then ten seconds in which nobody touches the gown.

What the hands know: the person's joints, all wrong by the same 2 cm (a held hand is felt in the jaws, so there they are right), the arm's weight up to 15 % wrong, how thick the arm is, and how hard cloth
and tools press.
"""
import mujoco
import numpy as np

from assistive_mujoco.envs.human_creation import PREFIX
from assistive_mujoco.envs.human_params import RIGHT_ARM_JOINTS
from tools.cotton_gown.dress import TABS, V as GOWN, Dresser, about_z, unit
from tools.cotton_gown.scene import SIDES, UP, CottonGown, frame_of
from tools.gown.lock import GRAMS
from tools.gown.scene import up_the_arm
from tools.limp_arm import hands, scene as limp, slim
from tools.limp_arm.hands import Hands, Reach, ahead, capped, norm
from tools.limp_gown.scene import Env, add_gown, good_arm, hold_out, size_for, threaded

GOWN = dict(GOWN, lead=0.10, soft=5.0, hard=9.5, front=0.0, relax=0.0, bent_aside=1.3, bent_past=0.09)
# front: how many times as wide as usual the gown's front is, 0: as many as the rest; relax: m, both hoops go back this far before the lock, so that the sleeves no longer drag on
# the arms; lead: m, the limp arm's hoop is this far ahead of the other; bent_aside: rad that the limp side's clamp points outwards until the hoop is ``bent_past`` m past the elbow: pointing ahead it runs into the upper arm of a bent elbow
MINE = dict(step=0.002, dress_step=0.005, late=1, back=0.45, wait=0.10, straight=0.94, below=-10.0, raise_to=1.48, long=0.60)
# s, the physics step while the slim hand takes, lifts or lays down the arm, and while the gown is drawn; late: 1: the gown comes on the slim hand's tube only when the arm is lifted (the taking and
# lifting then goes without a gown in the simulation, forty times as fast); m, how far in front of the hand the slim hand starts; m, how high the good side's tool waits above the hand; see WAY


def physics(step):
    """The limp arm's modules read their step from here."""
    hands.STEP = limp.STEP = step


class Failed(Exception):
    pass


class Bare(limp.Scene):
    """The person alone, to see where the arm falls."""


class Tools(Dresser):
    """The two hoops with their clamps."""

    def __init__(self, h, **v):
        self.h, self.g, self.m, self.d, self.person = h, h.gown, h.m, h.d, h.who['person']
        self.v = v = dict(GOWN, **v)
        self.env = Env(h, self.g)
        self.wrong, self.arm_r, self.wide = h.wrong, h.radius['upper'], self.g.wide
        radius = lambda part: max(float(self.m.geom_size[g][0]) for g in self.env.human_geoms if self.m.body(self.m.geom_bodyid[g]).name.endswith(part))      # noqa: E731
        self.shoulder_r, self.neck_r = radius('_pecs'), radius('/neck')
        v['tab'] = v['tab'] or v['longer'] + next((t for r, t in TABS if self.shoulder_r <= r), TABS[-1][1])
        for s in SIDES:                                      # the tab of the lock hangs at the corner
            k = self.g.corner(s)
            self.g.mass[k] += GRAMS / 1000
            self.m.body_mass[self.g.vbody[k]] += GRAMS / 1000
        self.t, self.now, self.phase = 0, 0.0, 'hang'
        self.caught = self.gave = False
        self.tips_apart, self.magnet_n, self.pull, self.row = 9.0, 0.0, dict.fromkeys(SIDES, 0.0), {}
        self.p, self.R, self.swing, self.goal, self.gone = {}, {}, {}, {}, False

    def hang(self, p, R):
        """The left hoop is at ``p``, turned by ``R``; the other one beside it."""
        wide = 0.5
        P = threaded(self.g.wide, self.g.front)
        self.g.place(p + (P - [wide / 2, 0, 0]) @ R.T)
        for s in SIDES:
            self.p[s], self.R[s], self.swing[s] = p - (0 if s == 'left' else wide) * R[:, 0], R if s == 'left' else frame_of(s, R[:, 1]), 0.0
            self.goal[s] = (self.p[s], self.R[s], 0.0)
        self.take_hold()

    # ---------------------------------------------------------------- what it knows
    def arm(self, s):
        a = super().arm(s)
        if s == 'left':
            a.shoulder, a.elbow, a.wrist, a.tip = self.h.seen()
            a.along = unit(a.wrist - a.elbow)
        return a

    def path(self, s):
        if s == 'right':
            return super().path(s)
        v, a, (x, X) = self.v, self.arm(s), self.h.tube_at()
        P = np.array([x - self.h.behind() * X[:, 1], a.tip, a.wrist, a.elbow, a.shoulder + (self.shoulder_r + v['gap']) * unit(a.elbow - a.shoulder)]) + np.outer([0, 0, 0, 0.5, 1], [0, 0, v['rise']])
        return P, np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]), a

    def goal_on_arm(self, s, at):
        """For the limp arm: along the slim hand's tube, over both hands, along the forearm, round the elbow and up."""
        if s == 'right':
            return super().goal_on_arm(s, at)
        v = self.v
        P, far, a = self.path(s)
        on, x = float(np.interp(at, far[:3], [0, 0.5, 1])), float(np.interp(at, [far[3] - v['before'], far[3] + v['turn']], [0, 1]))
        look = unit((1 - on) * self.h.tube_at()[1][:, 1] + on * unit((1 - x) * unit(a.elbow - a.wrist) + x * unit(a.shoulder - a.elbow)))
        p, R = np.array([np.interp(at, far, P[:, k]) for k in range(3)]), frame_of(s, look)
        p = p - float(np.interp(at, [far[1], far[3], far[-1]], [0, v['inner'], v['end']])) * R[:, 0]
        c = float(np.interp(at, [far[3], far[-1]], [0, -v['back_turn']]))
        swing = float(np.interp(at, [far[0], far[1], far[2], far[3] + v['bent_past'], far[3] + v['bent_past'] + 0.08, far[-1]], [0, 0, -v['bent_aside'], -v['bent_aside'], 0, v['inwards'] - v['back_turn']]))
        return p, R @ about_z(c), swing, far

    def wait_goal(self):
        """The good side's tool waits in front of the good hand, but no further from the other tool than the gown is wide."""
        p, R, a, _ = self.goal_on_arm('right', 0.0)
        q = self.p['left']
        return q + (p - q) * min(1.0, 0.55 * self.g.front / norm(p - q)), R, a

    # ---------------------------------------------------------------- moving
    def step(self):
        h, most = self.h, 0.0
        h.stage = 'gown: ' + self.phase
        for _ in range(round(0.1 / hands.STEP)):
            if not h.moved():
                raise Failed(h.why)
            most = max(most, h.now['all'])
        self.t += 1
        self.now = most

    def dress(self):
        v, at = self.v, dict.fromkeys(SIDES, 0.0)
        self.at = at
        furthest, since, self.phase = -1.0, self.t, 'up the arms'
        for _ in range(int(10 * v['limit'])):
            if sum(at.values()) > furthest + 0.004:
                furthest, since = sum(at.values()), self.t
            if self.t > since + 10 * v['patience']:
                break
            left = {}
            for s in SIDES:
                p, R, a, far = self.goal_on_arm(s, at[s])
                left[s] = far[-1] - at[s]
                if v['stir'] and far[2] + 0.12 < at[s] < far[3] + 0.12:
                    c = 2 * np.pi * v['stir_hz'] * self.t / 10
                    p = p + v['stir'] * (np.cos(c) * R[:, 0] + np.sin(c) * R[:, 2])
                self.goal[s] = (p, R, a)
            pace, near = self.pace(), dict(left=left['left'] + v['lead'], right=left['right'])
            for s in SIDES:
                other = near['right' if s == 'left' else 'left']
                if self.behind(s) < 0.05 or pace < 0:
                    wait = max(0.0, 1 - max(0.0, other - near[s]) / v['together']) if pace > 0 and other > (v['lead'] if s == 'right' else 0) + 0.003 else 1
                    at[s] = float(np.clip(at[s] + v['speed'] * 0.1 * pace * wait, 0, at[s] + left[s]))
            self.step()
            if max(left.values()) < 0.003 and max(self.behind(s) for s in SIDES) < 0.02:
                break
        self.row.update(held_l=up_the_arm(self.env, 'left', 'armhole'), held_r=up_the_arm(self.env, 'right', 'armhole'), mid_l=up_the_arm(self.env, 'left'), mid_r=up_the_arm(self.env, 'right'))

    def relax(self):
        if self.v['relax']:
            self.phase = 'relax'
            for s in SIDES:
                self.at[s] -= self.v['relax']
                self.goal[s] = self.goal_on_arm(s, self.at[s])[:3]
            for _ in range(10):
                self.step()

    def all(self):
        self.dress()
        if min(self.row['held_l'], self.row['held_r']) < 0.3:
            raise Failed('sleeves not up')
        self.relax()
        self.over()
        self.leave()
        self.gone = True


class ThreeHands(Hands):
    TITLE, MORE, INTEGRATOR = 'three ideal hands', tuple(RIGHT_ARM_JOINTS), mujoco.mjtIntegrator.mjINT_DISCRETE

    def __init__(self, who=None, watch=None, **way):
        mine = {k: way.pop(k, v) for k, v in MINE.items()}
        self.gownway = {k[2:]: way.pop(k) for k in list(way) if k.startswith('g_')}
        self.mine, self.asked, self.ready, self.holds = mine, dict(way, **mine), False, False
        physics(mine['step'])
        super().__init__(who, watch, **dict(dict(wrong=0.02, **{k: mine[k] for k in ('straight', 'below', 'raise_to', 'long')}), **way))
        self.cloth = True

    def build(self):
        self.cloth = False                                   # card #369's own sleeve is not here
        super().build()

    def pace_to(self, step):
        physics(step)
        self.m.opt.timestep = self.t.env.sim.timestep = step

    # ------------------------------------------------------------- the model
    def tools(self, spec):
        self.cup = slim.cup(float(spec.geom(PREFIX + 'left_hand').size[0]))
        self.add_slim(spec)
        self.gown = CottonGown('cotton', self.gownway.get('wide') or size_for(float(spec.geom(PREFIX + 'left_upperarm').size[0])), self.gownway.get('front'))
        self.add_carriers(spec)
        add_gown(spec, self.gown)
        self.good = good_arm(self.who['person'])
        hold_out(spec, self.good)

    def add_carriers(self, spec):
        self.gown.add_hands(spec)

    def bind_tools(self):
        m, d = self.m, self.d
        names = [m.geom(k).name for k in range(m.ngeom)]
        self.slim, self.cup_body, self.jaws = m.body(self.SLIM).id, m.body('slim_cup').id, slim.Jaws(m, self.cup)
        self.is_tool[:-1] = [n.startswith(('slim_', CottonGown.prefix)) and bool(m.geom_contype[k]) for k, n in enumerate(names)]
        self.is_grip[:-1] = [n.startswith('slim_') for n in names]
        self.rides = True
        self.guess_weight()
        self.high = 0.0
        for j, a in self.good.items():
            d.qpos[m.joint(PREFIX + j).qposadr[0]] = a
        still = Bare(self.who, cloth=False)
        still.settle()
        d.qpos[self.adr] = still.d.qpos[still.adr]
        mujoco.mj_forward(m, d)
        self.home = self.arm()[3]
        self.R, self.jaws.want, self.room = Reach({**self.who, 'tube': self.way['tube'], 'long': self.way['long']}, cloth=False).best(d.qpos[self.adr])
        self.near = self.seen()[3] - 0.12 * ahead(self.R, self.jaws.want)
        self.at = self.near - self.mine['back'] * self.R[:, 1]
        self.last, self.smooth = self.at.copy(), np.zeros(3)
        self.bind_gown()

    def bind_gown(self):
        self.gown.bind(self.world(self.m, self.d))
        self.holds_cloth = list(self.gown.hold['left'].values())
        if self.mine['late']:
            self.lifted_before()
        self.cx, self.cR = self.beside(self.root(self.at, self.R, self.jaws.want), self.R) if not self.holds else self.riding()
        if not self.holds:
            self.start()
        self.t = Tools(self, **self.gownway)
        self.t.hang(self.cx, self.cR)

    def lifted_before(self):
        """The arm is taken and lifted in a simulation without the gown; this one goes on from there."""
        a = self.light = Light(self.who, self.watch and self.watch.light, **{**self.asked, 'late': 0})
        a.run()
        self.why, self.ready = a.why, a.ready
        if not a.ready:
            return
        for j in range(a.m.njnt):
            i, n = self.m.joint(a.m.joint(j).name), {0: (7, 6), 1: (4, 3)}.get(int(a.m.jnt_type[j]), (1, 1))
            self.d.qpos[i.qposadr[0]:i.qposadr[0] + n[0]] = a.d.qpos[a.m.jnt_qposadr[j]:a.m.jnt_qposadr[j] + n[0]]
        for u in range(a.m.nu):
            self.d.ctrl[self.m.actuator(a.m.actuator(u).name).id] = a.d.ctrl[u]
        for k in ('want', 'bent', 'goal', 'closing', 'locked', 'felt', 'mark', 'hard'):
            setattr(self.jaws, k, getattr(a.jaws, k))
        self.jaws.bend(self.m, slim.LOCK)
        for k in ('at', 'R', 'holds', 'give', 'felt_pull', 'turned', 'level', 'still', 'toward', 'sag', 'low', 'gives', 'last', 'smooth', 'hold_force', 'takes', 'tries', 'first', 'thought', 'frees', 'planned'):
            if hasattr(a, k):
                setattr(self, k, getattr(a, k))
        self.peak, self.log = a.peak, a.log
        mujoco.mj_forward(self.m, self.d)

    @staticmethod
    def world(m, d):
        from types import SimpleNamespace
        return SimpleNamespace(model=m, data=d)

    # ------------------------------------------------------------- moving
    def beside(self, at, R):
        """The left hoop while the gown rides on the slim hand: its middle on the tube, behind the wrist joint."""
        F = frame_of('left', R[:, 1])
        return at - self.behind() * R[:, 1], F

    def put(self):
        if self.rides:
            self.t.goal['left'] = (self.cx, self.cR, 0.0)
            if self.steps % 25 == 0:
                self.t.goal['right'] = self.t.wait_goal()

    def control(self):
        super().control()
        if not self.t.gone:
            self.t.move()

    def drag(self):
        return np.array([0, 0, max(self.gown.pull(s) for s in SIDES)])

    def with_arm(self, x0, R0):
        return self.cx, self.cR

    def up(self, k=4):
        return up_the_arm(self.t.env, 'left')

    def read(self):
        out, s = super().read(), self.gown.strap_on_neck()
        out['cloth'] += s
        out['all'] += s
        self.t.magnets()
        return out

    # ------------------------------------------------------------- the script
    def grasp(self):
        if self.at is not None and self.rides and self.takes == 1:
            x0 = self.at.copy()
            if not self.go('come', max(1.5, self.mine['back'] / 0.15), lambda u: (x0 + u * (self.near - x0), self.R), self.riding):
                return False
        return super().grasp()

    def draw(self):
        self.rides = False
        self.pace_to(self.mine['dress_step'])
        try:
            self.t.all()
        except Failed as e:
            self.why = str(e)
            return False
        finally:
            self.pace_to(self.mine['step'])
        return True

    def run(self):
        if not self.mine['late']:
            super().run()
        elif self.ready:
            self.held = self.end = self.loose = -2.0
            self.steps, self.hardest, self.d.time = 0, 0.0, self.light.d.time
            ok = self.go('wait', 1.0, clamp=self.riding) and self.draw()
            ok = ok and self.lay_down() and self.leave()
            self.end = self.loose = self.up() if ok else -2.0
        else:
            self.held, self.end, self.loose, self.steps, self.hardest = -2.0, -2.0, -2.0, 0, 0.0
        t, self.low = self.t, dict.fromkeys(SIDES, 9.0)
        if t.gone and not self.why:
            self.pace_to(self.mine['dress_step'])
            for _ in range(20):
                if not self.go('alone', 0.5):
                    break
                self.low = {s: min(self.low[s], up_the_arm(t.env, s)) for s in SIDES}
        self.after = {s: up_the_arm(t.env, s) for s in SIDES}
        return self

    def row(self):
        r, t = super().row(), self.t
        r.update({k: round(float(v), 3) for k, v in t.row.items()}, locked=int(t.caught and not t.gave), tips_mm=round(1000 * t.tips_apart, 1), low_l=round(self.low['left'], 3), low_r=round(self.low['right'], 3),
                 after_l=round(self.after['left'], 3), after_r=round(self.after['right'], 3), magnet=round(t.magnet_n, 2), wide=t.wide, arm_r=round(100 * t.arm_r, 1))
        s = {}
        for (k, what), v in self.log.items():
            if what == 'all':
                s[k] = round(v, 1)
        r['stages'] = ' '.join('%s:%s' % (k.replace(' ', '_'), v) for k, v in s.items())
        return r


class Light(ThreeHands):
    """The same person and the same slim hand without a gown, up to the lifted arm."""

    def add_carriers(self, spec):
        pass

    def tools(self, spec):
        self.cup = slim.cup(float(spec.geom(PREFIX + 'left_hand').size[0]))
        self.add_slim(spec)
        self.good = good_arm(self.who['person'])
        hold_out(spec, self.good)

    def bind_gown(self):
        self.holds_cloth, self.cx, self.cR = [0], *self.beside(self.root(self.at, self.R, self.jaws.want), self.R)
        self.start()

    def put(self):
        pass

    def control(self):
        Hands.control(self)

    def drag(self):
        return np.zeros(3)

    def read(self):
        return Hands.read(self)

    def draw(self):
        self.ready = True
        return False

    def up(self, k=4):
        return -2.0

    def run(self):
        return Hands.run(self)
