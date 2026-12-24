"""Another posture of the robot's arm before it takes a sleeve off, the gripper watched as well as the arm (card 419).

The script is tools/sleeve_off/run.py, unchanged. It says where the hand goes; here the rest of the arm goes along a chain of postures planned before the hand comes near the person.
The robot works the script's whole path out beforehand with its joints alone, the person where it is told (2 cm wrong). Nothing is in its hand yet, so the way to the chain's first posture is free.

A way for the one command and for tools/posture/off_run.py: ``plan|ask=0.04|want=0.05|grip=0.03`` or ``script``.
``ask``: it plans when on the script's path a link would come closer than this (m) or the gripper closer than ``ask_grip``. ``want``: the room it looks for, for the links; ``grip``: for the gripper.
"""
import mujoco
import numpy as np

from tools.dressing_path.starts import Ahead
from tools.posture.method import SHARE, copy_on
from tools.posture.plan import Arm, Planner
from tools.sleeve_off import run as off
from tools.sleeve_off.grip import TwoGripSleeve

SCRIPT = "ours|moment=True|side='outer'|around=0.1"                      # cards 354 and 390
WRONG = 0.02
TRUE = dict(line=off.arm_line, rings=off.rings, toward=off.toward, Walk=off.Walk, undress=off.undress)
HAND = 0.05                                                             # m: how far the gripper's room is looked at


def error_of(person):
    """The same 2 cm in the same direction as every method gets (card 389)."""
    e = np.random.default_rng([341, person]).normal(size=3)
    return WRONG * e / np.linalg.norm(e)


class QuickArm(Arm):
    """The same rooms, about four times as fast: first how far apart two parts can be at least by the spheres around them, and only then the exact distance of the pairs that matter."""

    def __init__(self, u, wrong):
        super().__init__(u, wrong)
        m, self.all = self.m, np.array(self.links + self.hand)
        self.n = len(self.links)
        self.reach_p = m.geom_rbound[self.all][:, None] + m.geom_rbound[self.person][None]
        self.reach_t = m.geom_rbound[self.all][:, None] + m.geom_rbound[self.things][None] if len(self.things) else None
        self.pairs = np.array(self.own, int).reshape(-1, 2)
        self.reach_o = m.geom_rbound[self.pairs].sum(1)

    def gaps(self, others, reach, shift=0.0):
        d = self.d.geom_xpos[self.all][:, None] - (self.d.geom_xpos[others] + shift)[None]
        return np.sqrt((d * d).sum(2)) - reach

    def least_of(self, G, H, gap, most):
        """The smallest distance of the pairs (at most ``most``), the likeliest first."""
        x = most
        for i in np.argsort(gap):
            if gap[i] >= x:
                break
            x = min(x, mujoco.mj_geomDistance(self.m, self.d, int(G[i]), int(H[i]), x, None))
        return x

    def room(self, most=0.08, hand=HAND, hangs=0.0):
        assert not hangs
        self.count += 1
        X, out = self.d.geom_xpos, np.empty(self.n + 2)
        keep = X[self.person].copy()
        X[self.person] = keep + self.wrong
        gap = self.gaps(self.person, self.reach_p)
        for i in range(self.n):
            k = np.flatnonzero(gap[i] < most)
            out[i] = self.least_of(np.full(len(k), self.all[i]), self.person[k], gap[i][k], most) if len(k) else most
        i, k = np.nonzero(gap[self.n:] < hand)
        out[-2] = self.least_of(self.all[self.n + i], self.person[k], gap[self.n + i, k], hand) if len(i) else hand
        X[self.person] = keep
        c = 0.02
        if self.reach_t is not None:
            gap = self.gaps(self.things, self.reach_t)
            i, k = np.nonzero(gap < c)
            if len(i):
                c = self.least_of(self.all[i], self.things[k], gap[i, k], c)
        if len(self.pairs) and c > 0:
            d = X[self.pairs[:, 0]] - X[self.pairs[:, 1]]
            gap = np.sqrt((d * d).sum(1)) - self.reach_o
            k = np.flatnonzero(gap < c)
            if len(k):
                c = self.least_of(self.pairs[k, 0], self.pairs[k, 1], gap[k], c)
        out[-1] = c
        return out


class Still:
    """The sleeve as the robot sees it now, as if it stayed where it is."""

    def __init__(self, sleeve):
        self.N_AROUND, self.N_ALONG, self.LENGTH, self.vertices, self.P = sleeve.N_AROUND, sleeve.N_ALONG, sleeve.LENGTH, sleeve.vertices, sleeve.positions().copy()
        self.nothing = lambda *a: None
        self.release = self.hold = self.let_go = self.nothing

    def positions(self):
        return self.P

    def points(self, *a, **kw):
        return TwoGripSleeve.points(self, *a, **kw)

    def pull(self):
        return 0.0


class Marked(TRUE['Walk']):
    """A walk that knows which one of the script's walks it is; it waits while the arm is far behind its chain."""

    def __init__(self, u, teacher, *a, **kw):
        super().__init__(u, teacher, *a, **kw)
        self.number, teacher.walks, teacher.walk = teacher.walks, teacher.walks + 1, self
        if teacher.begins:
            teacher.begins(self)

    def mark(self):
        return self.number + self.at / max(self.far[-1], 1e-9)

    def action(self):
        step, self.step = self.step, 0.0 if self.t.lag > self.t.wait else self.step
        try:
            return super().action()
        finally:
            self.step = step


class Off:
    """One taking off: the script, or the script with a chain of postures for the arm."""

    def __init__(self, name, u, t, person):
        v = dict(ask=0.04, ask_grip=0.01, want=0.05, least=0.02, grip=0.03, wait=0.35, pull=2.5, seconds=1, fit=1, only=0)
        base, *more = name.split('|')
        v.update((k, float(x)) for k, x in (m.split('=') for m in more))
        self.v, self.u, self.t, self.wrong, self.log, self.chain = v, u, t, error_of(person), {}, None
        self.does = base != 'script'
        self.arm = QuickArm(u, self.wrong)
        self.planner = GripPlanner(self.arm, person, want=v['want'], least=v['least'])
        self.planner.grip = v['grip']
        t.walks, t.walk, t.begins, t.lag, t.wait = 0, None, None, 0.0, v['wait']

    # ---------------------------------------------------------------- what the script would do
    def ahead(self, kw, q=None):
        """The script run on the joints alone from here: the hand's places (where the arm does not follow, those it gets to) and the script's mark at every step, and the arm's postures."""
        u = self.u
        a = Ahead(u, u.sim.data.qpos[u.robot_qadr].copy() if q is None else q)
        a.wrong, a.share, a.sleeve = self.wrong, SHARE, Still(u.sleeve)
        a.now()
        t = copy_on(self.t, a)
        t.begins, t.lag = None, 0.0
        H, M, Q = [a.sim.data.site_xpos[u.ee_site].copy()], [float(t.walks)], [a.sim.data.qpos[u.robot_qadr].copy()]

        def go(act):
            a.go(np.clip(act, -1, 1))
            at = a.sim.data.site_xpos[u.ee_site]
            H.append((t.goal if np.linalg.norm(t.goal - at) < 0.03 else at).copy()), M.append(max(t.walk.mark(), M[-1])), Q.append(a.sim.data.qpos[u.robot_qadr].copy())
        toward, off.toward = off.toward, script_toward
        rings, off.rings = off.rings, lambda u: 9
        try:
            TRUE['undress'](a, t, go, **kw)
        finally:
            off.toward, off.rings = toward, rings
        return np.array(H), np.array(M), np.array(Q)

    def rooms(self, Q):
        out = []
        for q in Q:
            self.arm.set(q)
            out.append(self.arm.room(hand=HAND))
        return np.array(out)

    # ---------------------------------------------------------------- the plan
    def path(self, H, M, Q=None, step=0.05):
        """The same path in even steps; with ``Q`` the postures too."""
        s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(H, axis=0), axis=1))])
        x = np.linspace(0, s[-1], max(2, int(np.ceil(s[-1] / step)) + 1))
        keep = np.concatenate([[True], np.diff(s) > 1e-9])
        at = lambda Y: np.array([np.interp(x, s[keep], y) for y in Y[keep].T]).T                         # noqa: E731
        return (at(H), np.interp(x, s[keep], M[keep])) + (() if Q is None else (at(Q),))

    def plan(self, kw):
        import time
        began, arm, P = time.time(), self.arm, self.planner
        arm.see()
        count, q = arm.count, self.u.sim.data.qpos[self.u.robot_qadr].copy()
        H, M, Q = self.ahead(kw)
        R = self.rooms(Q[::5])
        self.log.update(asked=cm(R[:, :-2].min()), asked_grip=cm(R[:, -2].min()), now=cm(R[0, :-2].min()))
        if not self.does or (R[:, :-2].min() >= self.v['ask'] and R[:, -2].min() >= self.v['ask_grip']):
            return None
        H, M, Q = self.path(H, M, Q)
        k = int(np.argmin(np.abs(M - 1.0)))                             # at the shoulder: the fewest postures have room there
        found = P.both_ways(q, H, k, Q)
        self.log.update(plan_s=round(time.time() - began, 1), looked=arm.count - count, found=int(found is not None))
        if found is None:
            return None
        air, way, rooms = found
        self.log.update(room=cm(rooms[:, :-2].min()), room_grip=cm(rooms[:, -2].min()))
        self.way, self.marks = way, np.maximum.accumulate(M + 1e-9 * np.arange(len(M)))
        return list(air[1:])

    def posture(self, mark):
        return np.array([np.interp(mark, self.marks, self.way[:, k]) for k in range(self.way.shape[1])])

    def fit(self, kw):
        """The same chain once the hand is at the elbow and the robot sees where the cuff is now."""
        u, arm = self.u, self.arm
        arm.see()
        H, M, _ = self.ahead(kw)
        H, M = self.path(H, M)
        Q = []
        for h, m in zip(H, M):
            q = self.posture(m)
            x = arm.to(q, h, turns=6)
            Q.append(q if x is None else x)
        way, rooms = self.planner.relax(np.array(Q), H, u.sim.data.qpos[u.robot_qadr].copy())
        self.way, self.marks = way, np.maximum.accumulate(M + 1e-9 * np.arange(len(M)))
        self.log.update(fit=cm(rooms[:, :-2].min()), fit_grip=cm(rooms[:, -2].min()))

    # ---------------------------------------------------------------- the moves
    def toward(self, u, t, goal):
        """The hand to its goal, the rest of the arm along the chain."""
        t.goal = goal
        d = u.sim.data
        mujoco.mj_jacSite(u.sim.model, d, t.jpos, t.jrot, u.ee_site)
        from tools.rl_teachers import _damped_pos_ik
        J, scale = t.jpos[:, u.robot_dofadr], u.ACTION_REPEAT * u.ACTION_SCALE * u.action_scale()
        act = _damped_pos_ik(J, 2.5 * (goal - d.site_xpos[u.ee_site]), scale)
        free = self.posture(t.walk.mark()) - d.qpos[u.robot_qadr]
        free = free - J.T @ np.linalg.solve(J @ J.T + 1e-4 * np.eye(3), J @ free)
        t.lag = float(np.abs(free).max())
        free = self.v['pull'] * free / scale
        left = np.where(free > 0, 1 - act, 1 + act) / np.maximum(np.abs(free), 1e-9)
        return (act + free * float(np.clip(left.min(), 0, 1))).astype(np.float32)

    def through_the_air(self, W, go):
        u, spent = self.u, 0
        W = list(W)
        while W and spent < 300:
            d = W[0] - u.sim.data.qpos[u.robot_qadr]
            while len(W) > 1 and np.abs(d).max() < 0.12:
                W.pop(0)
                d = W[0] - u.sim.data.qpos[u.robot_qadr]
            if len(W) == 1 and np.abs(d).max() < 0.05:
                break
            act = 2.5 * d / (u.ACTION_REPEAT * u.ACTION_SCALE * u.action_scale())
            go(act / max(1.0, np.abs(act).max()))
            spent += 1
        self.log['air'] = spent

    def undress(self, u, t, go, **kw):
        off.arm_line = lambda u: tuple(x + self.wrong for x in TRUE['line'](u))
        t.phase, t.room, t.gain = 'down', kw.get('room'), 4.0
        air = self.plan(kw)
        if self.log.get('looked') and self.v['seconds']:                # it stands still while it plans: 0.25 ms for a posture
            q = u.sim.data.qpos[u.robot_qadr].copy()
            for _ in range(int(np.ceil(self.log['looked'] * 0.00025 / 0.1))):
                go(np.clip(2.5 * (q - u.sim.data.qpos[u.robot_qadr]) / (u.ACTION_REPEAT * u.ACTION_SCALE * u.action_scale()), -1, 1))
        if air is not None:
            self.through_the_air(air, go)
            off.toward = self.toward
            if self.v['fit']:
                t.begins = lambda walk: walk.number == 3 and self.refit(t, kw)
        else:
            off.toward = script_toward
        return TRUE['undress'](u, t, go, **kw)

    def refit(self, t, kw):
        t.begins = None
        walks, walk = t.walks, t.walk
        t.walks = 3
        self.fit(dict(kw, first_down=False))
        t.walks, t.walk = walks, walk


def script_toward(u, t, goal):
    t.goal = goal
    return TRUE['toward'](u, t, goal)


def cm(x):
    return round(100 * float(x), 1)


class GripPlanner(Planner):
    grip = 0.03

    def price(self, q, room=None):
        room = self.arm.room(hand=HAND) if room is None else room
        a, b, c = room[:-2], room[-2], room[-1]
        return float((np.maximum(0.0, self.want - a) ** 2).sum() / self.want ** 2 + 4 * np.maximum(0.0, (self.least - a) / 0.01).sum() + 40 * (a <= 0).sum()
                     + (max(0.0, self.grip - b) / self.grip) ** 2 + 2 * max(0.0, (0.01 - b) / 0.01) + 20 * (b <= 0) + 3 * max(0.0, (0.015 - c) / 0.015) + 20 * (c <= 0))

    def both_ways(self, q, H, k, own=None, enough=(0.04, 0.02)):
        """A chain found from place ``k`` of the path, where the fewest postures have room, on to its end and back to its start, that the arm can get to; rather one close to the arm's posture ``q``.
        First it tries whether the script's own postures ``own`` get enough room by small changes; then no way through the air is needed.
        The first with ``enough`` room for links and gripper, else the best of all. (way through the air, postures, rooms) or None."""
        best, most, good = None, np.inf, lambda R: R[:, :-2].min() >= enough[0] and R[:, -2].min() >= enough[1] and R[:, -1].min() > 0        # noqa: E731
        if own is not None:
            way = [self.arm.to(x, h, turns=8) for x, h in zip(own, H)]
            if all(x is not None for x in way):
                way, rooms = self.relax(np.array(way), H, q)
                best, most = (np.array([q]), way, rooms), float(np.sum([self.price(None, r) for r in rooms]))
                if good(rooms):
                    return best
        for keep, many in ((10, 8), (30, 16)):                          # quick first, then with more care
            T, self.keep = self.anywhere(H[k]), keep
            if not len(T):
                continue
            C = np.array([self.price(None, (self.arm.set(x), self.arm.room())[1]) for x in T]) + 0.05 * np.linalg.norm(T - q, axis=1)
            for i in self.thin(T, C, many, apart=0.8):
                way, back = (self.chain(q, x, T[i]) for x in (H[k:], H[k::-1]))
                if way is None or back is None:
                    continue
                way, rooms = self.relax(np.concatenate([back[:0:-1], way]), H)
                cost = float(np.sum([self.price(None, r) for r in rooms]))
                if cost >= most:
                    continue
                air = self.connect(q, way[0], 0.8, tries=3000, clear=0.05)
                if air is None:
                    continue
                best, most = (air, way, rooms), cost
                if good(rooms):
                    return best
            if best is not None and best[2][:, :-2].min() >= 0.03 and best[2][:, -2].min() >= 0.015:
                return best
        return best

    def chain(self, q, H, start):
        """The best chain along ``H`` from this posture, or None if the arm does not reach the end."""
        found = self.search(q, H, among=start[None])
        return found[0][2] if len(found[0][2]) == len(H) else None


def episode(robot, arm, name, person, watch=None):
    """The task's own episode; what is counted goes by the real arm. Beside the task's row: the largest force of the gripper and of the other links, and what the plan was."""
    made, most = [], dict(grip=0.0, link=0.0, at='')
    TwoGripSleeve.TIED_AT_THE_POINT = 'old ties' not in name
    name = name.replace('|old ties', '')

    def undress(u, t, go, **kw):
        m = Off(name, u, t, person)
        made.append(m)
        off.Walk = Marked
        off.rings = true_rings
        return m.undress(u, t, go, **kw)

    def true_rings(u):
        told, off.arm_line = off.arm_line, TRUE['line']
        try:
            return TRUE['rings'](u)
        finally:
            off.arm_line = told

    def see(u):
        if made:
            if u.robot_force_newtons > 0:
                hand, m = set(made[0].arm.hand), u.sim.model
                F = [(g, h, f) for g, h, _, f in u.sim.contacts(u.robot_geoms, u.human_geoms)]
                grip, link = sum(f for g, _, f in F if g in hand), sum(f for g, _, f in F if g not in hand)
                if grip + link > most['grip'] + most['link'] or not most['at']:
                    g, h, _ = max(F, key=lambda x: x[2])
                    t = made[0].t
                    most['at'] = '%s on %s in walk %.2f' % (m.body(m.geom_bodyid[g]).name.split('/')[-1], m.body(m.geom_bodyid[h]).name.split('/')[-1], t.walk.mark() if t.walk else -1)
                most['grip'], most['link'] = max(most['grip'], grip), max(most['link'], link)
        if watch:
            watch(u)
    off.undress = undress
    try:
        r = off.episode((robot, 'nominal', arm, SCRIPT, person), see)
    finally:
        off.undress, off.arm_line, off.rings, off.toward, off.Walk = TRUE['undress'], TRUE['line'], TRUE['rings'], TRUE['toward'], TRUE['Walk']
        TwoGripSleeve.TIED_AT_THE_POINT = False
    r.update(way=name, grip_n=round(most['grip'], 2), link_n=round(most['link'], 2), touch=most['at'], **(made[0].log if made else {}))
    return r
