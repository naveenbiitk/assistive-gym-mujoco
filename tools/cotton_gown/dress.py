"""The gown goes on: the script, with ideal hands (hub card #425).

Both hoops go along the arms together, from in front of the finger tips to the shoulder, with the clamps pointing ahead. Then the clamps swing over the shoulders until the two tips of the
lock meet behind the neck. Only when the lock has caught do the grippers open, and the tools leave upwards and to the side. Then ten seconds in which nobody touches the gown.

What it knows: the person's joints, all wrong by the same 2 cm, how thick the arm is (a tape measure), where its own tools are, and how hard cloth and tool press.
"""
import os

import mujoco
import numpy as np

from assistive_mujoco.envs.human_creation import body_name
from tools.cotton_gown.counts import Counts
from tools.cotton_gown.pattern import AROUND, BASE, HALF
from tools.cotton_gown.people import THIN, arm_radius, at_rest, scene_of, size_for
from tools.cotton_gown.scene import APART, OUT, OVER, PITCH, SIDES, UNDER, UP, frame_of, opened
from tools.gown.scene import Arm, up_the_arm
from tools.gown.lock import CATCH, GRAMS, HOLD, TIP

V = dict(pose='level', wrong=0.02, start=0.22, side=0.30, near=0.05, before_feet=0.35, yaw=0.8, into=0.07, speed=0.09, rise=0.03, aside=0.5, inwards=0.1, inner=0.02, end=-0.015, entry=0.045, gap=0.003, back_turn=0.2, before=0.07, turn=0.11, soft=5.0, hard=9.0, together=0.05, lead=0.08, vmax=0.25, wmax=1.0,
         tab=0.0, back=0.075, high=0.115, vlock=0.10, tie=90.0, limit=60.0, patience=3.0, clear=0.012, give=0.4, side_out=0.30, door=0.6, vout=0.06, after=10.0, magnet=HOLD, fabric='cotton', wide=0.0, front=0.0, lock=1.0, hoop=1.0, stir=0.007, stir_hz=1.2, stir_lock=0.0, elbow=0.5,
         turns=0.0, bite=0.06, inch=0.04, slow=0.6, tries=12, freeze=1.0, relax=0.03, loose=0.12, more_back=0.015, follow=0.0, follow_most=0.03, hangs=3.2, fine=2, even=0.002, even_most=0.04, room=0.0, over_shoulder=0.035, above=0.03, lean=0.4, further=0.4, less=1.5, unhoop=0.15, least=0.12, yield_=0.002, notch_after=1.2, draw_back=0.0, lift=0.0, raised=0.1, out=1.3, reflex=0.03, vout_near=0.05, stir_to=0.12, spread=0.0, spread_most=0.45, elastic=2.0, slack=0.5, lead_hands=0.3, stuck=2.0, again=3, undo=0.05, stir_again=0.015, enough=0.5, less_again=1.0, limp=0.25, quick=1.0, wout=0.4, taut=0.8, then_turns=1.0,
         rear=0.0, lining=0.0, by=0.0, haul=0.0, haul_lean=0.35, haul_hard=8.5, haul_s=4.0, haul_feel=2.0, haul_off=0.02, wind_in=0, exit=0, exit_up=0.05, aside_out=0.40, ribbon=0.0, slip=1.5, rest=0.03, shun=0.0, upto=0.0, by_lock=0.0, cuff=0.0, large=0.0, neck_room=0.0, gentle=0.0, neck_least=0.0, come=0.0, neck_push=0.0, rule=0.0)
# from ``rear`` on: card #457, all off by default, so that cards #425 and #453 can be repeated. rear: times the usual width of the back halves, 0: as wide; cuff: the cuff's radius (m), 0: 7.5 cm times ``wide``; lining: friction of the sleeves' inside on skin, 0: as the gown. The others are card #442's: by: what the tools slow down and stop for, 0: all presses on the person added up, which no sensor on a robot can feel, else what force sensors in the robots' wrists feel of it (counts.py), times this;
# haul: once the lock has caught, the clamps, which still hold the shoulder seams, draw the gown up onto the shoulders until their ends are this near (m) to the lock; haul_lean: rad that the hoops lean further for that; haul_hard, haul_s: N at which it stops, s that it goes on without getting further; haul_feel: N with which a tool may press through the gown before it goes back; haul_off: m that the clamps' ends move back and aside meanwhile, away from the back of the head;
# wind_in: how many of the ten pieces of each hoop, from its lower end up, wind back into the box on the stem once the armhole is free; exit: 1: the tools leave off the shoulder and up (exit_up, m), away from neck and chin, then ``aside_out`` m aside, for a hoop whose lower half is wound in; ribbon: N with which small reels wind the lock's tabs in once it has caught, down to ``rest`` m, and give out again above ``slip`` N, in place of the elastic; shun: N with which a tool itself may touch the person: on the way up the hoop goes back 1 cm, moves away from where it touches, and its way ends there; while the lock closes both tips go back, and the place where they meet moves away (card #457), 0: it only slows down as for any press; upto: share of the upper arm at which the way up ends, 0: at the shoulder; closing the lock draws the gown further up; by_lock: as ``by``, while the lock closes: a gown drawn tight squeezes a thick upper arm with more than the robots feel; 0: as ``by``; neck_room: m kept free between each clamp, where it really is, and the neck, where it was told that it is: nearer than that, the hoop's end moves away and the tips go at a third of their speed (card #457); neck_push: m, at most so far, 0: 8 cm; neck_least: m, notches with which a clamp would come nearer than this to the neck's skin are not tried; come: share of a tip's miss, each 0.1 s, by which the place where both tips meet comes to where that tip can get, at most 6 cm: a robot that has to keep clear of the person cannot always reach it (card #457); gentle: how many times earlier the tools slow down and stop while a hand passes through its sleeve, 0: as elsewhere: a hand in the folds is pressed with more than the robots feel (card #442); large: 1: the gentler way (GENTLE), and the larger gown for thick arms (people.LARGE); 2: the gentler way with card #425's gowns
# turns: 1: the two hoops take turns, ``bite`` m at a time, and step back by ``inch`` m, so that a sleeve no longer drags on its arm while the other one goes (card #405); slow, tries: s without getting on, and bites in vain, after which a hoop gives up; freeze: 1: between two looks (0.1 s) the tools stand still as soon as the press is over ``hard``;
# relax: m that both hoops go back before the lock is closed; loose: share of the way to the lock that the tips go back when the gown presses too hard, so that the cloth can slide; more_back: m that the hoops go back too when that happens early on; follow: m per N and 0.1 s that a hoop moves across its arm the way its sleeve pulls it,
# so that the arm comes to its middle whatever was told, at most follow_most; hangs: N that the gown weighs on each tool; fine: 2: physics steps half as long;
# even: m per N and 0.1 s that the place where the tips meet moves the way the gown pulls both tools together, so that neither shoulder carries more than the other, at most even_most; room: m kept free over the shoulder under each clamp, by what the tool knows (card #405); over_shoulder: m, the clamps' height above a thick shoulder at the end of the way;
# yield_: m per N and 0.1 s that a tool moves away from where it touches the person while the lock is closed, its tip staying on its way (card #405); elbow: rad that the clamps point outwards on the way over the elbow and up; stir_lock: m, the hoops go round in small circles while the lock is closed, too; least: share of the upper arm that both armholes must have reached before the lock is closed, which takes them further up; unhoop: share of the way to the lock at which the hoop's rods open, so that the armhole can follow the clamp over the shoulder; lean: rad that the hoop's top leans over the shoulder while the lock is closed, its lower end staying in the armpit; further: rad that it leans once its rods are open; less: N that both limits are lower while the hoops go up the arms, where the press changes fastest; above: m that the right tab stays above the left one until two notches lie over each other; notch_after: s without getting nearer after which the next looser notch is tried, as it is each time the gown presses too hard; draw_back, lift, raised, out: leaving, the clamps rise (m; raised: rad, by their own motor: the hoop's lower end is just under the arm, so the whole tool cannot rise), go back along themselves and swing outwards (rad), away from the head (card #405); then_turns: 1: when both hoops together go no further, they go on in turns; taut: the hoops start this far apart, as a share of the gown's front, so that it hangs between them; vout, vout_near, wout: m/s and rad/s, the second while the hoop swings out from under the arm; reflex: m/s per N that a leaving tool goes back at once from where it touches the person (card #405); stir_to: m past the elbow up to which the hoops go round in small circles; spread: m that the left hoop has to be past the finger tips before the right one leaves its place; until then the right one stays so far out that the gown's front is stretched out between them, or it hangs in the left hand's way; spread_most: m, at most so far out; elastic: N that the tabs draw with, as the clamps hold them stretched, 0: tabs that don't stretch; slack: their length without a pull, as a share of that; lead_hands: m, the same as lead until the right hand is through, too; stuck, again, undo, stir_again: after so many s without getting on both hoops go back by ``undo`` m and come again, going round in circles of this size (m), at most so many times in a row, and not once both armholes are ``enough`` of the upper arm up; less_again: N that the limits are lower still from then on; limp: how stiff a robot's joints are while the tools leave, as a share of what they are before; quick: 1: conjugate gradients in place of Newton's method, to the same tolerance
# yaw: rad that the hoop looks outwards until the hand is in it, so that the back half of the gown is not in the hand's way, and straight again ``into`` m further
# aside: rad that the clamps point outwards until the hand is through, so that the gown's back hangs beside the arm and not across it; inwards: and inwards at the end of the arm, as the front's neck is no wider than that; inwards: rad that they point inwards at the end of the way; inner: m, the hoop's middle this much towards the person's middle, as its other half is open; entry, end: the same while the hand goes in and at the shoulder, where the hoop's lower end must clear the chest
# before_feet: m from the finger tips to where the gown hangs at first; start: m in front of the finger tips; side: m that the hoops are too far out there: the hands come from the gown's middle, past its open back, and only ``near`` m before the hoop's plane into the hoop; speed: m/s along the arm; rise: m, the hoop's middle above the arm's line at the shoulder; gap: m, the hoop ends this far in front of the shoulder, whose thickness a tape measure gives; back_turn: rad that it is turned then, its outer side to the back, so that its open ends stay clear of the chest; before, turn: it turns from this far before the
# elbow to this far after it; soft, hard: N, slower from here on, standing still there; together: m that one side may be ahead; lead: m that the left hoop goes ahead of the right one, so that the two hands and the two elbows do not press at the same time; tab: m, length of each tab of the lock up to the pair of magnets that is used, 0: the tightest of ``NOTCHES`` that closes gently; back, high: where the tips meet, behind the neck's skin and above its joint; clear: m between
# clamp and person; door: rad that the hoop swings out from under the arm; side_out: m that the tools go aside when they leave; wide, front: times the usual armhole and front, 0: by the arm's thickness; lock: 0: nothing closes behind the neck; hoop: 0: only the clamp along the shoulder holds the gown, as in card #407

# rule: 1: the way goes by the arm (card #492): card #425's way and gown up to 31 cm around, from there on the gentler way without the lining
GENTLE = dict(by=1.3, by_lock=1.8, lining=0.2, wind_in=4, exit=1, ribbon=1.0, shun=1.0, enough=0.33, upto=0.35, yield_=0.004, room=0.02, neck_room=0.035, come=0.1, neck_push=0.03)      # card #457: from card #442's limp-arm gown, and a way up that ends before the hoop meets the chest


NOTCHES = np.arange(0.06, 0.2701, 0.015)                     # m from the gown's corner: magnets in each tab. The two tabs lie over each other, and the first pair that comes together decides how tight the neck is


def pattern_r(wide):
    return wide * BASE


def unit(v):
    return v / max(float(np.linalg.norm(v)), 1e-9)


def about_z(c):
    """The tool turned outwards by ``c`` rad about its upright axis."""
    return np.array([[np.cos(c), np.sin(c), 0], [-np.sin(c), np.cos(c), 0], [0, 0, 1]])


def capped(v, most):
    return v * min(1.0, most / max(float(np.linalg.norm(v)), 1e-9))


def rotvec(R):
    q, v = np.zeros(4), np.zeros(3)
    mujoco.mju_mat2Quat(q, np.ascontiguousarray(R).ravel())
    mujoco.mju_quat2Vel(v, q, 1.0)
    return v


def turned(R, r):
    """``R`` after the turn ``r`` (rad, world axes)."""
    q, M = np.zeros(4), np.zeros(9)
    a = float(np.linalg.norm(r))
    mujoco.mju_axisAngle2Quat(q, r / max(a, 1e-9), a)
    mujoco.mju_quat2Mat(M, q)
    return M.reshape(3, 3) @ R


class Dresser:
    ARMS = None

    def __init__(self, person, kind='usual', watch=None, **v):
        assert not set(v) - set(V), v
        from tools.hoop_off.people import gender
        self.asked = dict(v)
        if v.get('rule') and arm_radius(person, kind, gender(person)) > THIN:
            v = {**dict(large=1, lining=0.0), **v}
        self.v = v = {**V, **(GENTLE if v.get('large') else {}), **v}
        self.person, self.kind, self.watch = person, kind, watch
        from gymnasium.utils import seeding
        self.gender = gender(person)
        self.arm_r = arm_radius(person, kind, self.gender)
        self.wide = v['wide'] or size_for(self.arm_r, v['large'] == 1)
        self.front = v['front'] or self.wide
        from assistive_mujoco.envs.env import _MODEL_CACHE
        _MODEL_CACHE.clear()
        rest = at_rest(person, kind, v['pose'])
        _MODEL_CACHE.clear()
        make = scene_of(person, kind, v['pose'], self.wide, v['fabric'], self.ARMS, self.front, v['rear'] or None, v['lining'], v['cuff'] or None)
        make.TIME_STEP, make.N_SUBSTEPS = make.TIME_STEP / v['fine'], round(make.N_SUBSTEPS * v['fine'])
        self.env = e = make()
        e.reset(seed=person)
        assert e.gender == self.gender, 'sex drawn otherwise'
        del seeding
        self.g, self.m, self.d = e.gown, e.sim.model, e.sim.data
        if v['quick']:                                       # the same equations to the same tolerance, solved another way: with this many points a step takes two thirds of the time
            self.m.opt.solver, self.m.opt.iterations = mujoco.mjtSolver.mjSOL_CG, 1000
        for name, q in rest.items():
            a = int(self.m.joint(name).qposadr[0])
            self.d.qpos[a:a + len(q)] = q
        mujoco.mj_kinematics(self.m, self.d)
        radius = lambda part: max(float(self.m.geom_size[g][0]) for g in e.human_geoms if self.m.body(self.m.geom_bodyid[g]).name.endswith(part))      # noqa: E731
        self.shoulder_r, self.neck_r = radius('_pecs'), radius('/neck')
        self.notches = [v['tab']] if v['tab'] else [float(t) for t in NOTCHES]
        v['tab'] = self.notches[0]
        v['rise'] = max(v['rise'], self.shoulder_r - pattern_r(self.wide) + v['over_shoulder'])
        self.lifted = v['above']
        n = np.random.default_rng([341, person]).normal(size=3)
        self.wrong = v['wrong'] * n / np.linalg.norm(n)
        self.on = {s: [g for g in self.g.geoms[s]] for s in SIDES}
        self.side_of = np.zeros(self.m.ngeom, int)
        self.side_of[list(e.human_geoms)] = 4
        for i, s in enumerate(SIDES):
            self.side_of[self.on[s]] = 1 + i
        for s in SIDES:                                      # the tab of the lock hangs at the corner
            b = self.g.vbody[self.g.corner(s)]
            self.m.body_mass[b] += GRAMS / 1000
            self.m.body_invweight0[b, 0] = 1 / self.m.body_mass[b]
            self.m.dof_invweight0[self.m.body_dofadr[b]:self.m.body_dofadr[b] + 3] = 1 / self.m.body_mass[b]
            self.g.mass[self.g.corner(s)] += GRAMS / 1000
        if not v['hoop']:
            self.g.without_hoop()
        self.t, self.now, self.latest, self.phase = 0, 0.0, 0.0, 'hang'
        self.leaning = self.tilt = self.far_out = 0.0
        self.ends, self.aside = dict.fromkeys(SIDES, 9.0), {s: np.zeros(3) for s in SIDES}
        self.waiting, self.tried, self.slipped = v['spread'] > 0, 0, 0.0
        self.come = np.zeros(3)
        self.meet, self.unhooped, self.shy = np.zeros(3), False, {s: np.zeros(3) for s in SIDES}
        self.backing, self.shift = False, {s: np.zeros(3) for s in SIDES}
        self.peak, self.peaks, self.most, self.by = 0.0, {}, dict(cloth=0.0, tool=0.0, arm=0.0), (0.0, '')
        self.caught = self.gave = self.over_done = False
        self.closed_tab, self.at_hand = 0.0, False
        self.tips_apart, self.magnet_n, self.what, self.pull = 9.0, 0.0, '', dict.fromkeys(SIDES, 0.0)
        self.row, self.counts = {}, Counts(self)
        self.hang()

    # ---------------------------------------------------------------- what it knows
    def arm(self, s):
        a = Arm(self.env, s)
        for k in ('shoulder', 'elbow', 'wrist', 'tip'):
            setattr(a, k, getattr(a, k) + self.wrong)
        return a

    def neck_at(self):
        return self.d.xpos[self.m.body(body_name('neck')).id] + self.wrong

    def path(self, s):
        """Places of the hoop's middle along the arm (the fourth is the elbow), how far each is, and the arm."""
        v, a = self.v, self.arm(s)
        out = min(v['side'], max(0.0, v['taut'] * HALF * self.front - abs(a.tip[0])))      # no further apart than the gown's front is wide
        if v['spread'] and s == 'right':
            if self.phase in ('to the hands', 'up the arms') and self.waiting:
                self.far_out = float(np.clip(1.9 * HALF * self.front - self.p['left'][0] - abs(a.tip[0]), out, v['spread_most']))
            out = max(out, self.far_out)
        aside = out * frame_of(s, a.along)[:, 0]
        P = np.array([a.tip + v['start'] * a.along + aside, a.tip + v['near'] * a.along + aside, a.tip + v['near'] * a.along, a.elbow, a.shoulder + (self.shoulder_r + v['gap']) * unit(a.elbow - a.shoulder)]) + np.outer([0, 0, 0, 0.5, 1], [0, 0, v['rise']])
        return P, np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]), a

    def goal_on_arm(self, s, at):
        P, far, a = self.path(s)
        x = float(np.interp(at, [far[3] - self.v['before'], far[3] + self.v['turn']], [0, 1]))
        look = unit((1 - x) * unit(a.elbow - a.wrist) + x * unit(a.shoulder - a.elbow))
        p = np.array([np.interp(at, far, P[:, k]) for k in range(3)])
        R = frame_of(s, look)
        p = p - float(np.interp(at, [far[2] + self.v['near'] + self.v['into'], far[3], far[-1]], [self.v['entry'], self.v['inner'], self.v['end']])) * R[:, 0]
        c = float(np.interp(at, [far[2], far[2] + self.v['near'] + self.v['into'], far[3], far[-1]], [self.v['yaw'], 0, 0, -self.v['back_turn']]))
        swing = float(np.interp(at, [far[2], far[2] + self.v['near'] + self.v['into'], far[3], 0.7 * far[3] + 0.3 * far[-1], far[-1]], [0, -self.v['aside'], -self.v['elbow'], -self.v['elbow'], self.v['inwards'] - self.v['back_turn']]))
        return p + self.shift[s] + self.aside[s], R @ about_z(c), swing, far

    def pointing(self, s, R, a):
        """Which way the clamp points when it is swung by ``a``."""
        return np.cos(self.tilt) * (np.cos(a) * R[:, 1] - np.sin(a) * R[:, 0]) + UP[s] * np.sin(self.tilt) * R[:, 2]

    def clamp_goal(self, s, tip, base, lean=0.0):
        """Tool pose and swing with the tip of the tab on ``tip`` and the hoop's top as near to ``base`` as the clamp's length allows; the hoop tilts as little as it can."""
        L = self.g.long + self.v['tab']
        u = unit(tip - base)
        top = tip - L * u
        a = self.arm(s)
        R0 = frame_of(s, unit(a.shoulder - a.elbow)) @ about_z(-self.v['back_turn'])
        z = UP[s] * (np.cos(lean) * R0[:, 2] * UP[s] + np.sin(lean) * R0[:, 1])
        z = unit(np.cos(self.tilt) * unit(z - (z @ u) * u) + UP[s] * np.sin(self.tilt) * u)
        x = unit(R0[:, 0] - (R0[:, 0] @ z) * z)
        R = np.array([x, np.cross(z, x), z]).T
        return top - UP[s] * self.g.r * z, R, float(np.arctan2(-u @ x, u @ R[:, 1])), top, u

    def lock_goal(self, s, at, share, first, off):
        """The tool's place, axes and swing with the tip ``share`` of the way from ``first`` to where the tips meet."""
        meet = self.neck_at() + [0, self.neck_r + self.v['back'], self.v['high']]
        want = first + share * (meet + self.meet + self.come + [UP[s] * TIP, 0, self.lifted * (s == 'right')] - first) + [0, 0, 0.02 * np.sin(np.pi * share)]
        base, lean = self.goal_on_arm(s, at)[0] + [0, 0, self.g.r], self.v['lean'] * min(1.0, 2 * share) + self.leaning
        self.tilt = PITCH * min(1.0, 2 * share)
        a = self.arm(s)
        base = base + 2 * self.g.r * np.sin(lean) * unit(a.shoulder - a.elbow) + self.shy[s]
        if self.unhooped and self.v['stir_lock']:
            c = 2 * np.pi * self.v['stir_hz'] * self.t / 10
            base = base + self.v['stir_lock'] * np.array([UP[s] * np.cos(c), 0, np.sin(c)])
        if self.v['room']:                                   # up until the line from the hoop's top to the end of the clamp passes over the shoulder
            x = self.arm(s).shoulder
            for _ in range(3):
                u = unit(want + off - base)
                low = self.shoulder_r + self.v['room'] - float(np.linalg.norm(base + float(np.clip((x - base) @ u, 0, self.g.long)) * u - x))
                base = base + [0, 0, max(0.0, low)]
        p, R, a, _, _ = self.clamp_goal(s, want + off, base, lean)
        return p, R, a, want

    def neck_clear(self, s, tab, first):
        """How far the clamp stays from the neck's skin (m) when the tips meet with this notch, by what the tool knows."""
        keep, self.v['tab'] = (self.v['tab'], self.tilt), tab
        p, R, a, _ = self.lock_goal(s, self.at[s], 1.0, first, np.zeros(3))
        b, u = (p + UP[s] * self.g.r * R[:, 2])[:2], self.pointing(s, R, a)[:2]
        self.v['tab'], self.tilt = keep
        n = self.neck_at()[:2]
        return float(np.linalg.norm(b + float(np.clip((n - b) @ u / max(float(u @ u), 1e-9), 0, self.g.long)) * u - n)) - self.neck_r

    def tip_of(self, s, p, R, a):
        """Where the tip is when the tool stands there."""
        return p + UP[s] * self.g.r * R[:, 2] + (self.g.long + self.v['tab']) * self.pointing(s, R, a)

    def reached(self, s):
        """How far the hoop is up the upper arm, 0 at the elbow and 1 at the shoulder, by what the robot knows: where its hoop is, and where it was told that the arm is."""
        a = self.arm(s)
        return float((self.g.pose(s)[0] - a.elbow) @ (a.shoulder - a.elbow) / ((a.shoulder - a.elbow) @ (a.shoulder - a.elbow)))

    def tip(self, s):
        p, u = self.g.clamp_line(s)
        return p + (self.g.long + self.v['tab']) * u

    # ---------------------------------------------------------------- force
    def tools_on_person(self):
        d, f, total, by = self.d, np.zeros(6), 0.0, (0.0, '')
        for i in range(d.ncon):
            a, b = d.contact[i].geom
            if a < 0 or b < 0 or {4} == {self.side_of[a], self.side_of[b]} or 4 not in (self.side_of[a], self.side_of[b]) or 0 in (self.side_of[a], self.side_of[b]):
                continue
            mujoco.mj_contactForce(self.m, d, i, f)
            n = float(np.linalg.norm(f[:3]))
            total += n
            if n > by[0]:
                by = n, '%s on %s' % tuple(self.m.body(self.m.geom_bodyid[g]).name.split('/')[-1] for g in ((a, b) if self.side_of[b] == 4 else (b, a)))
        self.by = by
        return total

    def press(self):
        """All that presses on the person now (N), read at every physics step; the magnets are looked at here too."""
        self.magnets()
        band = 2 * self.on_magnets()
        tool = self.tools_on_person()
        cloth = self.counts.step(tool, band)
        self.most['cloth'], self.most['tool'] = max(self.most['cloth'], cloth), max(self.most['tool'], tool)
        if cloth + tool > self.peak:
            self.peak, self.what = cloth + tool, '%s: %s' % (self.phase, self.by[1] if tool > cloth else 'cloth')
        for s in SIDES:
            self.pull[s] = max(self.pull[s], self.g.pull(s))
        self.peaks[self.phase] = max(self.peaks.get(self.phase, 0.0), cloth + tool)
        by = self.v['by_lock'] if self.v['by_lock'] and self.phase in ('lock', 'haul') else self.v['by']
        self.latest = (by * self.v['gentle'] if self.at_hand and self.v['gentle'] else by) * self.counts.push if self.v['by'] else cloth + tool
        self.wind()
        return self.latest

    def magnets(self):
        """As in tools/gown/lock.py."""
        if self.phase == 'lock' and not self.caught:
            self.tips_apart = min(self.tips_apart, float(np.linalg.norm(self.tip('left') - self.tip('right'))) - 2 * TIP)
            if self.tips_apart < CATCH and self.v['lock']:
                chain, self.around = 2 * self.v['tab'] + 2 * TIP + CATCH, float(self.d.ten_length[self.g.neck])
                self.m.tendon_range[self.g.neck], self.m.tendon_rgba[self.g.neck, 3], self.m.tendon_group[self.g.neck] = [0, max(chain, self.around)], 1, 0
                self.longest = max(chain, self.around)
                self.caught, self.closed_tab = True, self.v['tab']
        elif self.caught and not self.gave:
            pull = self.on_magnets()
            self.magnet_n = max(self.magnet_n, pull)
            if pull > self.v['magnet']:
                self.m.tendon_range[self.g.neck] = [0, 9.0]
                self.m.tendon_stiffness[self.g.neck] = 0.0
                self.gave = True

    def on_magnets(self):
        """The tension of the closed band round the neck (N); it presses on the neck with twice as much at most."""
        n = self.g.neck
        return self.g.strap_on_neck() / 2 + float(self.m.tendon_stiffness[n].flat[0]) * max(0.0, float(self.d.ten_length[n] - self.m.tendon_lengthspring[n, 1]))

    def draw_in(self):
        """The clamps let the stretched tabs slip out within a second: from then on their elastic draws the gown's corners together behind the neck."""
        n, long = self.g.neck, float(self.m.tendon_range[self.g.neck, 1])
        if self.v['elastic'] and not self.v['ribbon'] and self.caught and not self.gave and self.slipped < 1:
            self.slipped = min(1.0, self.slipped + 0.1)
            self.m.tendon_lengthspring[n] = [0, self.v['slack'] * long]
            self.m.tendon_stiffness[n] = self.slipped * self.v['elastic'] / ((1 - self.v['slack']) * long)
            self.m.tendon_damping[n] = 0.05 * self.m.tendon_stiffness[n]

    def wind(self):
        """Each tab is a ribbon on a small reel, like a seat belt's: once the lock has caught, it winds itself in with no more than ``ribbon`` N, and gives some out again above ``slip`` N (card #442)."""
        v, k = self.v, self.g.neck
        if not v['ribbon'] or not self.caught or self.gave or self.phase == 'lock':
            return
        least, now, dt = 2 * v['rest'] + 2 * TIP + CATCH, float(self.m.tendon_range[k, 1]), self.env.sim.timestep
        pull = self.g.strap_on_neck() / 2
        if now > least and pull < v['ribbon'] and self.latest < v['hard'] - 1:
            self.m.tendon_range[k, 1] = max(least, now - 0.08 * (1 - pull / v['ribbon']) * dt)
        elif pull > v['slip']:
            self.m.tendon_range[k, 1] = min(now + 0.40 * dt, self.longest)

    # ---------------------------------------------------------------- the hands
    def hang(self):
        """The gown hangs from the opened tools in front of the feet while the person comes to rest; then the tools go in front of the finger tips."""
        P, g, v = opened(self.g), self.g, self.v
        a = {s: self.arm(s) for s in SIDES}
        front = np.array([0, min(a[s].tip[1] for s in SIDES) - v['before_feet'], np.mean([a[s].tip[2] for s in SIDES]) + 0.05])
        g.place(P + front)
        self.p, self.R, self.swing = {}, {}, {}
        for s in SIDES:
            self.p[s], self.R[s], self.swing[s] = front + [UP[s] * APART / 2, 0, 0], frame_of(s, np.array([0, 1.0, 0])), 0.0
        self.goal = {s: (self.p[s], self.R[s], 0.0) for s in SIDES}
        self.take_hold()
        self.env.sim.substep_hooks[:] = [self.move]
        self.env.sim.forward()
        for _ in range(12):
            self.step()

    def take_hold(self):
        for s in SIDES:
            self.g.put_hand(s, self.p[s], self.R[s], jump=True)

    def move(self):
        """Every physics step: each tool goes towards its goal, no faster than it may."""
        dt = self.env.sim.timestep
        w = self.v['wout' if self.phase == 'let go' else 'wmax'] * dt
        if self.v['freeze'] and self.phase in ('up the arms', 'relax', 'lock', 'haul') and not self.backing and self.latest > self.v['hard'] - self.easier():
            return self.drive()
        felt = self.pushed() if self.v['reflex'] and self.phase == 'let go' and self.by[0] > 1 else dict.fromkeys(SIDES, np.zeros(3))
        for s in SIDES:
            p, R, a = self.goal[s]
            if self.phase == 'let go':                       # leaving, a tool is never asked to be more than 1 cm from where it is: a robot that is held up would push harder and harder
                at = self.g.pose(s)[0]
                if float(np.linalg.norm(felt[s])) > 1:       # it touches the person: back from there, whatever its goal is
                    self.p[s] = at + capped(self.v['reflex'] * felt[s], 0.2) * dt + capped(self.p[s] - at, 0.002)
                    continue
                self.p[s] = at + capped(self.p[s] - at, 0.01)
            self.p[s] = self.p[s] + capped(p - self.p[s], self.v['vmax'] * dt)
            self.R[s] = turned(self.R[s], capped(rotvec(R @ self.R[s].T), w))
            self.swing[s] += float(np.clip(a - self.swing[s], -w, w))
            self.d.ctrl[self.g.motor[s]] = self.swing[s]
            self.d.ctrl[self.g.raiser[s]] += np.clip(self.tilt - self.d.ctrl[self.g.raiser[s]], -w, w)
        self.drive()

    def stay(self, s):
        """The tool is asked to be where it is. While it held the gown, the gown pulled it aside; or it would spring back when the gripper opens."""
        self.p[s], self.R[s] = self.g.pose(s)

    def drive(self):
        for s in SIDES:
            self.g.put_hand(s, self.p[s], self.R[s])

    def step(self):
        e = self.env
        if self.phase in ('let go', 'alone'):
            self.draw_in()
        if self.v['gentle']:
            self.at_hand = self.phase == 'up the arms' and any(-0.02 < self.atnow[s] - self.path(s)[1][2] < 0.20 for s in SIDES)
        e.update_human_targets()
        most = [0.0]
        e.sim.on_substep = lambda: most.append(self.press())
        e.sim.step()
        self.t += 1
        if self.t > 4000:
            raise RuntimeError('longer than 400 s')
        self.now = max(most)
        self.counts.tick(*(up_the_arm(self.env, s, w) for w in ('armhole', 'ring') for s in SIDES))
        if self.v['follow'] and self.phase in ('up the arms', 'relax'):
            for s in SIDES:
                if self.atnow[s] > self.path(s)[1][2]:       # the hand is in the sleeve
                    y, f = self.goal[s][1][:, 1], self.drawn(s) + [0, 0, self.v['hangs']]
                    self.shift[s] = capped(0.96 * self.shift[s] + capped(self.v['follow'] * (f - (f @ y) * y), 0.004), self.v['follow_most'])
        if self.watch:
            self.watch(self)

    def pushed(self):
        """How the person pushes back on each tool (N, world axes): the same force sensors."""
        d, f, out = self.d, np.zeros(6), {s: np.zeros(3) for s in SIDES}
        for i in range(d.ncon):
            a, b = (int(g) for g in d.contact[i].geom)
            for tool, other, sign in ((a, b, -1.0), (b, a, 1.0)):
                if tool >= 0 and other >= 0 and self.side_of[tool] in (1, 2) and self.side_of[other] == 4:
                    mujoco.mj_contactForce(self.m, d, i, f)
                    out[SIDES[self.side_of[tool] - 1]] += sign * d.contact[i].frame.reshape(3, 3).T @ f[:3]
        return out

    def drawn(self, s):
        """The force of the gown on this tool (N, world axes): a force sensor in the hand."""
        d = self.d
        k = (d.efc_type == int(mujoco.mjtConstraint.mjCNSTR_EQUALITY)) & np.isin(d.efc_id, self.g.grips[s])
        return -d.efc_force[k].reshape(-1, 3).sum(axis=0) if k.any() else np.zeros(3)

    def easier(self):
        """How much lower the limits are now (N): on the way up the arms, and more so once a sleeve has stuck there, as it comes free with a jerk."""
        return (self.v['less'] + self.v['less_again'] * (self.tried > 0)) * (self.phase == 'up the arms')

    def pace(self):
        v = self.v
        less = self.easier()
        return float(np.clip((v['hard'] - less - self.now) / (v['hard'] - v['soft']), -0.3, 1))

    def behind(self, s):
        p, R, a = self.goal[s]
        q, Q = self.g.pose(s)
        return float(np.linalg.norm(p - q)) + 0.1 * float(np.linalg.norm(rotvec(R @ Q.T))) + 0.1 * abs(a - self.d.qpos[self.g.swing[s]])

    # ---------------------------------------------------------------- the script
    def dress(self):
        v, at = self.v, {s: 0.0 for s in SIDES}
        self.atnow = at
        self.phase = 'to the hands'
        for k in range(60):
            for s in SIDES:
                self.goal[s] = self.goal_on_arm(s, 0.0)[:3]
            self.step()
            if max(self.behind(s) for s in SIDES) < (0.02 if k < 20 else 0.045):
                break
        self.phase = 'up the arms'
        if v['turns']:
            self.in_turns(at)
        else:
            self.together(at)
            if v['then_turns'] and all(at[s] > self.path(s)[1][2] + v['near'] + v['into'] for s in SIDES) and min(self.reached(s) for s in SIDES) < v['enough'] - 0.05:
                self.tried = 0                               # the hands are in, and both together they go no further: one after the other, so that never both drag at once
                self.in_turns(at)
        self.at = at
        self.up = min(self.reached(s) for s in SIDES)
        self.row.update(held_l=up_the_arm(self.env, 'left', 'armhole'), held_r=up_the_arm(self.env, 'right', 'armhole'), mid_l=up_the_arm(self.env, 'left'), mid_r=up_the_arm(self.env, 'right'), dress_s=self.t / 10)

    def ask(self, s, at):
        """The tool of this side goes to ``at`` metres along its arm; how far that is from the end of its way."""
        v = self.v
        p, R, a, far = self.goal_on_arm(s, at)
        low = far[2] < at < far[3] + v['stir_to']             # further up the circles would press on the chest
        r = v['stir_again'] if self.tried and low else v['stir'] if self.tried and at >= far[2] or low and far[2] + 0.12 < at else 0.0
        if r:
            c = 2 * np.pi * v['stir_hz'] * self.t / 10
            p = p + r * (np.cos(c) * R[:, 0] + np.sin(c) * R[:, 2])
        self.goal[s] = (p, R, a)
        if v['upto']:
            arm = self.arm(s)
            far[-1] = min(far[-1], far[3] + v['upto'] * float(np.linalg.norm(arm.shoulder - arm.elbow)))
        return min(far[-1], self.ends[s]) - at

    def mind(self, at):
        """A hoop that touches the person itself goes back a little and away from there; when its hand is through, that is the end of its way."""
        felt = self.pushed()
        for s in SIDES:
            f = float(np.linalg.norm(felt[s]))
            if f > self.v['shun']:
                self.aside[s] = capped(self.aside[s] + capped(self.v['yield_'] * felt[s], 0.01), 0.04)
                if self.reached(s) > 0.25:
                    at[s] -= 0.01
                    self.ends[s] = min(self.ends[s], at[s])

    def in_turns(self, at):
        """As in card #405: one hoop goes ``bite`` further, or as far as the force allows, then a little back, and then it is the other one's turn. Up to the hands they go together."""
        v, start = self.v, self.t
        hands = {s: self.path(s)[1][2] + v['near'] + v['into'] for s in SIDES}
        most, idle, last = dict.fromkeys(SIDES, 0.0), dict.fromkeys(SIDES, 0), None
        while self.t < start + 10 * v['limit'] and min(at[s] - hands[s] for s in SIDES) < 0:
            pace = self.pace()
            for s in SIDES:
                if self.behind(s) < 0.05 or pace < 0:
                    at[s] = float(np.clip(at[s] + v['speed'] * 0.1 * pace, 0, hands[s] + 0.001))
                self.ask(s, at[s])
            self.step()
        while self.t < start + 10 * v['limit']:
            left = {k: self.ask(k, at[k]) for k in SIDES}
            able = [k for k in SIDES if idle[k] < v['tries'] and self.reached(k) < v['enough'] + 0.05]      # not on into the chest
            if not able or min(self.reached(k) for k in SIDES) >= v['enough'] - 0.05:
                break
            s = min(able, key=lambda k: (k == last and idle[k] > 0, -left[k]))       # who is behind goes, but not twice in vain
            first, slow, last, stop = at[s], 0, s, False
            while at[s] < first + v['bite'] and slow < 10 * v['slow'] and left[s] > 0.003 and not stop:
                pace = self.pace()
                self.backing = pace < 0
                if self.behind(s) < 0.05 or pace < 0:
                    at[s] = float(np.clip(at[s] + v['speed'] * 0.1 * pace, 0, at[s] + left[s]))
                slow = slow + 1 if pace < 0.2 or self.behind(s) >= 0.05 else 0      # a hoop that is held up does not wait for ever
                left = {k: self.ask(k, at[k]) for k in SIDES}
                self.step()
                stop = float(np.linalg.norm(self.pushed()[s])) > 1      # the hoop itself touches the person: here its way ends
            idle[s] = v['tries'] if left[s] <= 0.003 or stop else 0 if at[s] > most[s] + 0.01 else idle[s] + 1
            most[s] = max(most[s], at[s])
            top, self.backing = at[s], True
            while at[s] > top - v['inch'] + 1e-6:
                at[s] -= 0.01
                for k in SIDES:
                    self.ask(k, at[k])
                self.step()
            self.backing = False

    def together(self, at):
        v, furthest, since, best, back = self.v, -1.0, self.t, 0.0, 0.0
        for _ in range(int(10 * v['limit'])):
            if sum(at.values()) > furthest + 0.004:
                furthest, since = sum(at.values()), self.t
                if furthest > best + 0.02:
                    best, self.tried = furthest, 0
            if self.t > since + 10 * v['patience'] or self.t > since + 20 and min(self.reached(s) for s in SIDES) >= v['enough']:      # it goes no further: enough for the shoulders?
                break
            if self.t > since + 10 * v['stuck'] and self.tried < v['again'] and not self.waiting:
                back, self.tried, furthest, since = v['undo'], self.tried + 1, sum(at.values()) - 2 * v['undo'], self.t
            if v['shun']:
                self.mind(at)
            left = {}
            for s in SIDES:
                left[s] = self.ask(s, at[s])
            pace = self.pace()
            self.backing = pace < 0
            if back > 0:
                self.backing, back = True, back - 0.05 * v['speed']
                for s in SIDES:
                    at[s] = max(0.0, at[s] - 0.05 * v['speed'])
                self.step()
                continue
            lead = float(np.interp(left['right'], [0.12, 0.25, 0.42, 0.50], [0, v['lead'], v['lead'], max(v['lead'], v['lead_hands'])]))      # side by side again above the elbow
            self.waiting = self.waiting and at['left'] < self.path('left')[1][2] + v['spread']
            for s in SIDES:
                other = left['right' if s == 'left' else 'left']
                if self.waiting:
                    if s == 'right':
                        continue
                    other = -9.0                             # and the left one waits for nobody
                if self.behind(s) < 0.05 or pace < 0:
                    at[s] = float(np.clip(at[s] + v['speed'] * 0.1 * pace * (max(0.0, 1 - max(0.0, other - left[s] + lead * (1 if s == 'right' else -1)) / v['together']) if pace > 0 else 1), 0, at[s] + left[s]))
            self.step()
            if max(left.values()) < 0.003 and max(self.behind(s) for s in SIDES) < 0.02:
                break

    def loosen(self):
        """Both hoops go back a little, so that the sleeves no longer drag on the arms while the lock is closed (card #405)."""
        self.phase = 'relax'
        for k in range(15):
            for s in SIDES if k < 10 else ():
                self.at[s] -= self.v['relax'] / 10
                self.goal[s] = self.goal_on_arm(s, self.at[s])[:3]
            self.step()

    def over(self):
        """The tips go from where they are, over the shoulders, to one place behind the neck."""
        v, self.phase = self.v, 'lock'
        first = {s: self.tip(s) for s in SIDES}
        while v['neck_least'] and len(self.notches) > 1 and min(self.neck_clear(s, self.notches[0], first[s]) for s in SIDES) < v['neck_least']:
            self.notches.pop(0)                              # so tight the clamps would lie against the neck
            v['tab'] = self.notches[0]
        share, last, best, off = 0.0, self.t, 9.0, {s: np.zeros(3) for s in SIDES}
        slow, back, most = 0, 0.0, dict(self.at)
        for _ in range(int(10 * v['tie'])):
            for s in SIDES:
                *self.goal[s], want = self.lock_goal(s, self.at[s], share, first[s], off[s])
                if share >= 1:
                    off[s] = np.clip(0.98 * off[s] + 0.3 * np.clip(want - self.tip(s), -0.01, 0.01), -0.025, 0.025)
                    if v['come']:
                        self.come = capped(self.come + v['come'] * np.clip(self.tip(s) - want, -0.03, 0.03) * [1, 0, 1], 0.06)      # not forwards: there is the neck
            self.step()
            if v['unhoop'] < 9 and not self.unhooped and (share >= v['unhoop'] or slow >= 5):
                self.unhooped = True
                for s in SIDES:
                    self.g.open_rods(s, 1.0)
                while self.g.free_hoop('left') + self.g.free_hoop('right'):      # one after the other, from the armpit up
                    self.step()
                for k in range(int(v['wind_in'])):
                    for s in SIDES:
                        self.g.wind_in(s, k)
                    self.step()
                slow, last = 0, self.t
            if self.caught:
                break
            if self.unhooped:
                self.leaning = float(np.clip(self.leaning + 0.02 * max(0.0, self.pace()), 0, max(0.0, v['further'] - v['lean'])))
            touched, beside = False, False
            if v['yield_']:
                felt = self.pushed()
                for s in SIDES:
                    self.shy[s] = capped(0.99 * self.shy[s] + capped(v['yield_'] * felt[s], 0.01), 0.08)
                    if v['shun'] and float(np.linalg.norm(felt[s])) > v['shun']:      # a clamp on the neck or the shoulder: the place where the tips meet moves away from there too, and the tips go back
                        touched, self.meet = True, self.meet + capped(v['yield_'] * felt[s], 0.01)
            if v['neck_room']:
                n = self.neck_at()[:2]
                for s in SIDES:
                    p, u = self.g.clamp_line(s)
                    away = p[:2] + float(np.clip((n - p[:2]) @ u[:2] / max(float(u[:2] @ u[:2]), 1e-9), 0, self.g.long)) * u[:2] - n
                    low = self.neck_r + v['neck_room'] - float(np.linalg.norm(away))
                    if low > 0:
                        beside = True
                        self.shy[s] = capped(self.shy[s] + capped(0.5 * low * np.append(unit(away), 0), 0.01), max(v['neck_push'] or 0.08, float(np.linalg.norm(self.shy[s]))))
            if v['even']:
                net = sum(self.drawn(s) for s in SIDES) + [0, 0, 2 * v['hangs']]
                self.meet = capped(0.99 * self.meet + capped(v['even'] * net, 0.004), v['even_most'])
            pace = -1.0 if touched else min(self.pace(), 0.3) if beside else self.pace()
            self.backing = back > 0 or pace < 0
            if back > 0:                                     # going back
                share, back = max(0.0, share - v['vlock'] * 0.4), back - v['vlock'] * 0.4
                continue
            if max(self.behind(s) for s in SIDES) < 0.05 or pace < 0:
                share = float(np.clip(share + v['vlock'] * 0.4 * pace, 0, 1))
            slow = slow + 1 if pace < 0.15 else 0
            if v['loose'] and slow >= 10:
                back, slow, last = v['loose'], 0, last if share >= 0.4 else self.t
                if self.unhooped and len(self.notches) > 1:      # this tight it doesn't go: the next looser notch
                    self.notches.pop(0)
                    v['tab'], best, last = self.notches[0], 9.0, self.t
                if share < 0.4 and not self.unhooped:                              # the sleeves still press, not the closing: both hoops go back a little more
                    for s in SIDES:
                        self.at[s] = max(self.at[s] - v['more_back'], most[s] - 0.06)
            gap = self.tip('left') - self.tip('right')
            near = float(np.linalg.norm(gap[:2]))
            if near < 2 * TIP + 0.01:                        # the two notches lie over each other: the tabs are pressed together
                self.lifted = max(0.0, self.lifted - 0.005)
            else:
                self.lifted = min(v['above'], self.lifted + 0.005)
            if near < best - 0.01:
                best, last = near, self.t
            if share > 0.3 and self.t > last + 10 * v['notch_after'] and len(self.notches) > 1:
                self.notches.pop(0)
                v['tab'], best, last, back = self.notches[0], 9.0, self.t, 0.0
            if (share >= 1 or v['loose']) and self.t > last + (100 if v['loose'] else 40):
                break
        if not self.caught and share > 0.3:                  # in vain: the clamps go back over the shoulders before they open
            self.backing = True
            for x in np.arange(share, 0.3, -0.5 * v['vlock'] * 0.4):
                for s in SIDES:
                    *self.goal[s], _ = self.lock_goal(s, self.at[s], x, first[s], off[s])
                self.step()
            self.backing = False
        if self.caught and v['haul']:
            self.haul(share, first, off)
        self.row.update(lock_s=self.t / 10, lock_l=up_the_arm(self.env, 'left'), lock_r=up_the_arm(self.env, 'right'), corners=self.g.neck_gap())
        for _ in range(5):
            self.step()

    def squeezed(self):
        """How the person pushes back on each tool, also through the gown (N, world axes)."""
        out, on = self.pushed(), self.counts.cloth_on_tools
        return {s: out[s] + on[s] for s in SIDES}

    def haul(self, share, first, off):
        """The clamps draw the gown up onto the shoulders (card #442): their ends come nearer to the lock, while the hoops lean over the shoulders."""
        v, self.phase = self.v, 'haul'
        tab, x, y, last, best, most_x, most_y, begun, keep = v['tab'], 0.0, 0.0, self.t, 0.0, 1.0, 1.0, self.leaning, (v['soft'], v['hard'])
        v['soft'], v['hard'] = v['haul_hard'] - 2.0, v['haul_hard']
        while x < 1 and self.t < last + 10 * v['haul_s']:
            felt, pace = self.squeezed(), self.pace()
            for s in SIDES:
                self.shy[s] = capped(0.995 * self.shy[s] + capped(v['yield_'] * felt[s], 0.01), 0.08)
            hard = max(float(np.linalg.norm(f)) for f in felt.values()) > v['haul_feel']
            if hard:                                         # not as far again
                most_x, most_y = max(0.0, x - 0.08), most_y if x > 0.08 else max(0.0, y - 0.08)
            y = min(most_y, y + 0.06)                        # the hoop's lower end swings away from the trunk first
            x = float(np.clip(x + 0.03 * pace * (y >= most_y), 0, most_x))
            if x >= most_x and most_x < 1 and not hard:
                break
            best, last = (x, self.t) if x > best + 0.02 else (best, last)
            v['tab'], self.leaning = tab + x * min(0.0, v['haul'] - tab), begun + y * max(0.0, v['haul_lean'] - begun)
            for s in SIDES:
                *self.goal[s], _ = self.lock_goal(s, self.at[s], share, first[s], off[s] + y * v['haul_off'] * np.array([UP[s], 1.0, 0.0]))
            self.step()
        v['soft'], v['hard'] = keep
        self.row.update(hauled=x)
        for _ in range(30 if v['ribbon'] else 0):            # the tools hold the gown while the ribbons wind themselves in
            self.step()

    def up_and_out(self, s, p, R, a):
        """How a tool leaves whose hoop has only its upper part left (card #442): off the shoulder and up, away from the neck and the chin, then aside."""
        v, away, x = self.v, -self.v['out'], unit(R[:, 0] * [1, 1, 0])
        back = unit(self.pointing(s, R, a) * [1, 1, 0])
        up = lambda k: p + k * (np.array([0, 0, v['exit_up']]) - 0.08 * back)                             # noqa: E731
        q = up(1.0)
        return [(up(0.4), R, a), (q, R, a), (q, R, 0.5 * away), (q + 0.20 * x, R, away), (q + (0.20 + v['aside_out']) * x, R, away)]

    def way_out(self, s, p, R, a):
        """How the tool leaves, for a hoop that is open only towards the person's middle: the clamp swings back over the shoulder, the hoop swings out from under the arm about its own top like a
        door, and then the arm goes out through its opening."""
        if self.v['exit']:
            return self.up_and_out(s, p, R, a)
        ends = [2 * np.pi * k / AROUND for k in (-OVER, AROUND // 2 + UNDER)]
        A, B = ((self.g.r + OUT) * np.array([np.sin(e), np.cos(e)]) for e in ends)      # the hoop's two ends: outwards, up
        out = np.array([B[1] - A[1], A[0] - B[0]]) / np.linalg.norm(A - B)              # the way that the arm goes through the opening, as seen from the hoop
        out = out if out[0] < 0 else -out
        door = UP[s] * self.v['door']
        top, R1 = p + UP[s] * self.g.r * R[:, 2] + [0, 0, 0.01], R @ np.array([[np.cos(door), 0, -np.sin(door)], [0, 1, 0], [np.sin(door), 0, np.cos(door)]])
        p1 = top - UP[s] * self.g.r * R1[:, 2]
        arm = self.arm(s)
        q, d = R1.T @ (arm.elbow - p1), R1.T @ (arm.shoulder - arm.elbow)
        now = (q - q[1] / d[1] * d)[[0, 2]] * [1, UP[s]]
        axes = lambda v: R1 @ np.array([v[0], 0, UP[s] * v[1]])                                          # noqa: E731
        first = axes(now - 0.5 * (A + B) + 0.6 * self.g.r * out)
        first[2] = max(first[2], 0.0)                        # never down on the person
        v = self.v
        u, up, c = self.pointing(s, R, a), np.array([0, 0, v['lift']]), -v['out']
        back = [(p + up, R, a), (p + up - v['draw_back'] * u, R, a), (p + up - v['draw_back'] * u, R, c)] if v['draw_back'] else [(p + up, R, c)]
        return back + [(p1, R1, c), (p1 + first, R1, c), (p1 + first - axes(v['side_out'] * out), R1, c)]

    def leave(self):
        v, self.phase = self.v, 'let go'
        for s in SIDES:
            self.stay(s)
            self.g.let_go(s)
        for k in range(3):
            for s in SIDES:
                if not self.unhooped:                        # otherwise they are open already
                    self.g.open_rods(s, (k + 1) / 3)
                self.goal[s] = self.p[s], self.R[s], self.swing[s]      # from where the tool is now, not from where it was going
            self.step()
        way, fast = {s: self.way_out(s, *self.goal[s]) for s in SIDES}, v['vmax']
        self.tilt += v['raised']
        for k in range(len(way['left'])):
            self.k = k
            v['vmax'] = v['vout_near'] if k < 2 else v['vout']
            for s in SIDES:
                self.goal[s] = way[s][k]
            for _ in range(100):
                self.step()
                if max(self.behind(s) for s in SIDES) < 0.03:
                    break
        v['vmax'] = fast
        self.row.update(out_l=up_the_arm(self.env, 'left'), out_r=up_the_arm(self.env, 'right'))

    def rest(self):
        self.phase, low = 'alone', [9.0, 9.0]
        for k in range(round(10 * self.v['after'])):
            self.step()
            low = [min(a, up_the_arm(self.env, s)) for a, s in zip(low, SIDES)]
        self.row.update(low_l=low[0], low_r=low[1], after_l=up_the_arm(self.env, 'left'), after_r=up_the_arm(self.env, 'right'), hem_l=up_the_arm(self.env, 'left', 'armhole'), hem_r=up_the_arm(self.env, 'right', 'armhole'))
        if os.environ.get('ENDS'):
            self.keep(os.environ['ENDS'])

    def keep(self, folder):
        """Where person and gown are now, for the movements that follow (moves.py, card #492)."""
        m, d, v, k = self.m, self.d, self.v, self.g.neck
        j = [i for i in range(m.njnt) if m.joint(i).name.startswith('human/')]
        b = [i for i in range(m.nbody) if m.body(i).name.startswith('human/')]
        name = '%d_%s_%s.npz' % (self.person, self.kind, '_'.join('%s%s' % x for x in sorted(self.asked.items())) or 'as_it_stands')
        np.savez_compressed(os.path.join(folder, name), person=self.person, kind=self.kind, gender=self.gender, pose=v['pose'], wide=self.wide, front=self.front, rear=v['rear'], lining=v['lining'], cuff=v['cuff'], fabric=v['fabric'], fine=v['fine'],
                            joints=[m.joint(i).name for i in j], q=[d.qpos[m.jnt_qposadr[i]] for i in j], bodies=[m.body(i).name for i in b], pos=d.xpos[b], quat=d.xquat[b], cloth=d.qpos[self.g.qadr], cloth_v=d.qvel[self.g.dofadr], caught=self.caught, gave=self.gave,
                            neck_range=m.tendon_range[k], neck_spring=m.tendon_lengthspring[k], neck_stiffness=m.tendon_stiffness[k].flat[0], neck_damping=m.tendon_damping[k].flat[0], longest=getattr(self, 'longest', 0.0), magnet=v['magnet'], ribbon=v['ribbon'], slip=v['slip'], least=v['rest'],
                            solver=int(m.opt.solver), iterations=m.opt.iterations, tremor=np.asarray(self.env.human.tremors), live=list(self.env.human.live_joints), impairment=self.env.impairment, arm_r=self.arm_r)

    def run(self):
        self.dress()
        if self.up > self.v['least']:
            if self.v['relax']:
                self.loosen()
            self.over()
            self.leave()
            self.rest()
        p, v = self.peaks, self.v
        self.row.update(gender=self.env.gender, impairment=self.env.impairment, round_cm=200 * np.pi * self.arm_r, wide=self.wide, tab=self.closed_tab, rear=self.g.back, front=self.front, peak=self.peak, what=self.what, cloth_n=self.most['cloth'], tool_n=self.most['tool'], arm_n=self.most['arm'],
                        n_arms=p.get('up the arms', 0), n_lock=p.get('lock', 0), n_out=p.get('let go', 0), n_alone=p.get('alone', 0), locked=int(self.caught and not self.gave), tips_mm=1000 * self.tips_apart, magnet_n=self.magnet_n, pull_n=max(self.pull.values()), seconds=self.t / 10, **self.counts.row())
        return self.row
