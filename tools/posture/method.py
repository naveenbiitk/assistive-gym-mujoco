"""The method of card 413: the robot plans another posture of its arm for the whole pull instead of stopping where its arm would press.

Name in the one command: ``posture=plan|least=0.02|ask=0.03`` (all but ``plan`` may be left out).
At the start the robot follows the script's path with its joints alone. If a link would come closer to the person than ``ask`` (m), it looks for a chain of postures along the path that keeps
away (plan.py), and then lets its hand go along the script's path while the rest of the arm goes along the chain. Every half second it looks one second ahead, as the small controller of
card 391. If a link would come closer than ``least``, it plans anew from where it is; if that does not help, it does what the small controller does: goes a little aside, or waits.
``settle``: after a way through the air it waits at most so many steps until the sleeve hangs still. ``think`` (steps of 0.1 s): the robot stands still this long for every plan, because planning takes time. ``plans``: at most so many plans.
``grip`` (m, card 419): it watches the gripper too. Where a sleeve goes on well, the gripper stays 6 cm and more away. If on the path or in the next second it would
come closer than this, the robot plans, goes aside or waits. 0: as in card 413.
"""
import numpy as np

from tools.dressing_path.teacher import _damped_pos_ik
from tools.foresee.method import by_joints
from tools.foresee.moves import EVERY, MOVES, STEPS, Mover, mover, told
from tools.posture.plan import Arm, Planner


SHARE = 0.33                                                             # of the movement that is asked for, the servos make about a third in a step (4 per second); without this the look ahead swings


class Follower(Mover):
    """The script whose arm goes along a chain of postures ``way`` (n x joints); ``marks`` says how far the script is on its path at each of them. Without a chain it is the script."""
    way, marks, lag, pull = None, None, 0.0, 2.5

    def _move(self, err, d):
        if self.way is None:
            return super()._move(err, d)
        import mujoco
        self.last_err = err
        if not self.thread and self.beside.any():
            _, side, up = self.axes()
            err = err + self.beside[0] * side + self.beside[1] * up
        b = self.env
        mujoco.mj_jacSite(b.sim.model, d, self.jpos, self.jrot, b.ee_site)
        scale = b.ACTION_REPEAT * b.ACTION_SCALE * b.action_scale()
        J = self.jpos[:, b.robot_dofadr]
        act = _damped_pos_ik(J, 2.5 * err, scale)
        free = self.posture() - d.qpos[b.robot_qadr]
        free = free - J.T @ np.linalg.solve(J @ J.T + 1e-4 * np.eye(3), J @ free)      # the hand comes first
        self.lag = float(np.abs(free).max())
        free = self.pull * free / scale
        left = np.where(free > 0, 1 - act, 1 + act) / np.maximum(np.abs(free), 1e-9)
        return (act + free * float(np.clip(left.min(), 0, 1))).astype(np.float32)

    def mark(self):
        """How far the script is: -1 to 0 while it brings the opening over the hand, then its clock (steps), then how far it pulls past the end of the path."""
        if self.thread:
            return -1.0 if self.way_in is None else self.at_in / max(self.far_in[-1], 1e-6) - 1.0
        return max(0.0, min(self.env.iteration - self.late - self.held, 200.0)) + 250 * self.extra

    def posture(self, mark=None):
        """The chain's posture for this place on the path."""
        x = self.mark() if mark is None else mark
        return np.array([np.interp(x, self.marks, self.way[:, k]) for k in range(self.way.shape[1])])


def copy_on(t, a, **kw):
    """The same teacher in another scene."""
    c = type(t).__new__(type(t))
    c.__dict__.update({k: (v.copy() if isinstance(v, np.ndarray) else v) for k, v in t.__dict__.items()}, env=a, ring=False, **kw)
    return c


def joints_only(u, t):
    from tools.dressing_path.starts import Ahead
    a = Ahead(u, u.sim.data.qpos[u.robot_qadr].copy())
    a.wrong, a.iteration, a.share = np.broadcast_to(t.wrong, (3, 3))[0], u.iteration, SHARE
    a.now()
    return a


def path_ahead(u, t, arm, every=5, most=240, step=0.03):
    """The hand's places on the rest of the script's path in even steps, from the script itself run on the joints alone; how much each counts (what is past the end of the path, little);
    the script's own mark at each of them; and the rooms on the way as the arm would go now."""
    a = joints_only(u, t)
    c = copy_on(t, a, move=0, beside=np.zeros(2), sway=0.0)
    here = lambda: (arm.set(a.sim.data.qpos[u.robot_qadr]), arm.room())[1]                               # noqa: E731
    H, G, P, rooms, goal, move = [a.sim.data.site_xpos[u.ee_site].copy()], [1.0], [c.mark()], [here()], [], c._move

    def watch(err, d):
        goal.append(d.site_xpos[u.ee_site] + err)
        return move(err, d)
    c._move = watch
    for k in range(most):
        c.held += int(c.way is not None and c.lag > 0.35 and c.thread is None)
        a.go(c.action())
        if k % every == every - 1:
            if c.thread is None and c.phase() >= 2.0 and np.linalg.norm(goal[-1] - H[-1]) < 1e-4:
                break
            H.append(goal[-1].copy()), G.append(0.1 if c.extra > 0 else 1.0), P.append(max(c.mark(), P[-1] + 1e-6))
            if c.extra == 0:
                rooms.append(here())
    H, G, P = np.array(H), np.array(G), np.array(P)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(H, axis=0), axis=1))])
    x = np.linspace(0, s[-1], max(2, int(np.ceil(s[-1] / step)) + 1))
    return np.array([np.interp(x, s, H[:, k]) for k in range(3)]).T, np.interp(x, s, G), np.interp(x, s, P), np.array(rooms)


def u_at(u):
    return int(u.iteration)


class Posture:
    def __init__(self, name, u, way, person):
        v = dict(least=0.02, ask=0.04, think=20, plans=4, wait=0.35, want=0.05, stop=0.02, keep=60, end=1, enough=1.0, settle=30, back=100, fit=10, grip=0.0)
        v.update((k, float(x)) for k, x in (m.split('=') for m in name.split('|')[1:]))
        self.v, self.u, self.t = v, u, mover(u, way, person)
        self.t.__class__ = Follower
        self.arm = Arm(u, self.t.wrong)
        self.planner = Planner(self.arm, person, want=v['want'], least=v['least'], keep=int(v['keep']))
        self.planner.near = v['grip'] or self.planner.near
        self.still, self.before, self.n, self.plans, self.first, self.act = 0, [], 0, 0, True, None
        self.log = dict(plans=0, asked=None, room=None, waits=0, asides=0)

    air = False

    def plan(self, air=False):
        """A new chain from the posture the arm is in. True if it costs less than going on as now."""
        import time
        u, t, began = self.u, self.t, time.time()
        self.plans += 1
        self.still = int(self.v['think'])
        self.arm.see()
        H, G, P, now = path_ahead(u, t, self.arm)
        out = self.planner.search(u.sim.data.qpos[u.robot_qadr].copy(), H, G)
        _, before, way, rooms = out[0]
        way, rooms = self.planner.relax(way, H)
        price = lambda R: float(np.mean([self.planner.price(None, r) for r in R]))                        # noqa: E731
        full = G > 0.5
        old, new, last = price(now), price(rooms[full[:len(rooms)]]), len(way)
        if self.v['end'] and min(old, new) * full.sum() > self.v['enough']:
            self.planner.keep, q = int(self.v['back']), u.sim.data.qpos[u.robot_qadr].copy()
            _, e, w = told(u, t.wrong)
            other = self.planner.from_the_end(q, H[full], w - e) if air else self.planner.from_the_end_held(q, H[full])
            self.planner.keep = int(self.v['keep'])
            if other and price(other[3]) < 0.7 * min(old, new):
                _, before, way, rooms = other
                new, last, self.air = price(rooms), len(way), air
        self.log['plan_s'] = round(max(time.time() - began, self.log.get('plan_s', 0)), 1)
        self.log.update(plans=self.plans, room=round(100 * float(rooms[full[:len(rooms)]][:, :-2].min()), 1), air=int(self.air), before=len(before))
        if new > 0.9 * old:
            return False
        t.way, t.marks = way, P[:last]
        self.before = list(before[1:])
        return True

    def fit(self):
        """The same chain for the path as it is now: the person moved, or the sleeve hangs otherwise than when the chain was made."""
        u, t, arm = self.u, self.t, self.arm
        arm.see()
        H, _, P, _ = path_ahead(u, t, arm)
        Q = []
        for h, p in zip(H, P):
            q = t.posture(p)
            x = arm.to(q, h, turns=6)
            Q.append(q if x is None else x)
        t.way, rooms = self.planner.relax(np.array(Q), H, u.sim.data.qpos[u.robot_qadr].copy())
        self.log['fit'] = round(100 * float(rooms[:, :-2].min()), 1)
        t.marks = P

    def straight(self):
        """Whether the script takes its path for a straight arm, which starts later than the one for a bent arm."""
        from tools.dressing_path.teacher import bend, raised
        s, e, w = told(self.u, self.t.wrong)
        return bend(s, e, w) <= self.t.ramp[0] and raised(s, e) >= self.t.low[1]

    def at_rest(self):
        """Whether the sleeve's opening hangs still after the way through the air: less than 1.5 mm in a step, five times in a row."""
        now = self.u.sleeve.positions()[:self.u.sleeve.N_AROUND].mean(axis=0)
        self.calm = self.calm + 1 if self.opening is not None and np.linalg.norm(now - self.opening) < 0.0015 else 0
        self.opening = now
        return self.calm >= 5

    def through_the_air(self):
        """Along the way in the air, every joint at its share of the speed; the sleeve hangs freely."""
        u = self.u
        d = self.before[0] - u.sim.data.qpos[u.robot_qadr]
        while len(self.before) > 1 and np.abs(d).max() < 0.12:
            self.before.pop(0)
            d = self.before[0] - u.sim.data.qpos[u.robot_qadr]
        rest, act = float(np.abs(d).max()), 2.5 * d / (u.ACTION_REPEAT * u.ACTION_SCALE * u.action_scale())
        return (act / max(1.0, np.abs(act).max())).astype(np.float32), rest

    def towards(self, q):
        """The arm changes its posture with the hand held still."""
        u, t, d = self.u, self.t, self.u.sim.data
        import mujoco
        if self.stay is None:
            self.stay = d.site_xpos[u.ee_site].copy()
        mujoco.mj_jacSite(u.sim.model, d, t.jpos, t.jrot, u.ee_site)
        scale, J = u.ACTION_REPEAT * u.ACTION_SCALE * u.action_scale(), t.jpos[:, u.robot_dofadr]
        act = _damped_pos_ik(J, 2.5 * (self.stay - d.site_xpos[u.ee_site]), scale)
        free = q - d.qpos[u.robot_qadr]
        free = free - J.T @ np.linalg.solve(J @ J.T + 1e-4 * np.eye(3), J @ free)
        rest, free = float(np.abs(free).max()), 2.5 * free / scale
        left = np.where(free > 0, 1 - act, 1 + act) / np.maximum(np.abs(free), 1e-9)
        return (act + free * float(np.clip(left.min(), 0, 1))).astype(np.float32), rest

    stay, spent, opening, calm, hand_only = None, 0, None, 0, False

    def room(self, moves):
        """For every move, how far (m) it stays from the limit in the next second: over 0 where no link comes closer than ``least``, or, if one is closer already, no closer than now, or 3 mm closer than at the very start."""
        u, t, arm = self.u, self.t, self.arm
        arm.see()
        arm.set(u.sim.data.qpos[u.robot_qadr])
        limit = np.minimum(np.minimum(self.v['stop'], self.at_first - 0.003), arm.room()[:-2] - 0.001)
        gripper = min(self.v['grip'] - 0.001, arm.room()[-2] - 0.001) if self.v['grip'] else -np.inf
        out = np.full((len(MOVES), 2), np.nan)
        for m in moves:
            a = joints_only(u, t)
            c, r = copy_on(t, a, move=m), []
            for k in range(STEPS):
                c.held += self.waits(c)
                a.go(c.action())
                if k % 3 == 0:
                    arm.set(a.sim.data.qpos[u.robot_qadr])
                    x = arm.room()
                    r.append(min(float((x[:-2] - limit).min()), float(x[-2] - gripper)))
                    self.hand_only = self.hand_only and (x[:-2] >= limit).all()
            out[m] = min(r), r[-1]
        return out

    def waits(self, t):
        """Whether the arm is so far behind its chain that the hand waits for it."""
        return int(t.way is not None and t.lag > self.v['wait'] and t.move in (0, 7) and t.thread is None)

    def action(self):
        t, v = self.t, self.v
        if self.first:
            self.first = False
            self.arm.see()
            self.arm.set(self.u.sim.data.qpos[self.u.robot_qadr])
            self.at_first = self.arm.room()[:-2]
            ahead = path_ahead(self.u, t, self.arm)[3]
            now, hand = ahead[:, :-2].min(), ahead[:, -2].min()
            t.offset = None
            self.log['asked'] = round(100 * float(now), 1)
            if now < v['ask'] or hand < v['grip']:
                self.plan(air=True)
        if self.still > 0 or self.before:                               # thinks, or changes its posture: the hand stays, the script's clock stands
            q = self.u.sim.data.qpos[self.u.robot_qadr]
            if self.still > 0:
                self.still -= 1
                if 'there' in self.log and t.offset is None and self.at_rest():
                    self.still = 0
                self.act, _ = self.towards(q.copy())
            else:
                self.act, rest = self.through_the_air() if self.air else self.towards(self.before[0])
                self.spent += 1
                if rest < (0.25 if len(self.before) > 1 else 0.06) or self.spent > (120 if self.air else 25):
                    self.before.pop(0)
                    self.spent = 0
                    if self.air and not self.before:                    # there: the sleeve comes to rest
                        self.air, self.still = False, int(v['settle'])
                        self.log['there'] = u_at(self.u)
            t.held += t.thread is None
            if not self.still and not self.before:
                self.stay = None
            return self.act
        if t.thread is None and self.n == 0 and 'there' in self.log and self.straight():      # the script would now wait 2.5 s before it pulls; the time went into the new posture
            t.held -= int(t.steps[1]) - 35
        if t.thread is None and self.n % EVERY == 0 and not (self.u.iteration > 60 and not np.any(self.act)):
            if t.way is not None and self.n % v['fit'] == 0:
                self.fit()
            self.hand_only = True
            q = self.room([0])
            if q[0, 0] < 0 and not self.hand_only and self.plans < v['plans'] and self.plan():
                return self.action()
            if q[0, 0] < 0:
                t.move = by_joints(self.room(range(len(MOVES))), 0.0)
                self.log['waits'] += t.move == 5
                self.log['asides'] += t.move not in (0, 5)
            else:
                t.move = 0
        self.n += t.thread is None
        t.held += self.waits(t)
        self.act = t.action()
        return self.act
