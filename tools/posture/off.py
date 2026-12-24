"""Another posture of the robot's arm before it takes a sleeve off, the gripper watched as well as the arm (card 419).

The script is tools/sleeve_off/run.py, unchanged. It says where the hand goes; here the rest of the arm goes along a chain of postures planned before the hand comes near the person.
The robot works the script's whole path out beforehand with its joints alone, the person where it is told (2 cm wrong). Nothing is in its hand yet, so the way to the chain's first posture is free.

A way for the one command and for tools/posture/off_run.py: ``plan|ask=0.04|want=0.05|grip=0.03`` or ``script``.
``ask``: it plans when on the script's path a link would come closer than this (m) or the gripper closer than ``ask_grip``. ``want``: the room it looks for, for the links; ``grip``: for the gripper.
``dare`` (m): it does not begin where in the best it finds a link comes closer than this to where it is told the person is, or the gripper touches.
"""
import mujoco
import numpy as np

from tools.dressing_path import aside
from tools.dressing_path.starts import Ahead
from tools.posture.method import SHARE, copy_on
from tools.posture.plan import Arm, Planner
from tools.sleeve_off import run as off
from tools.sleeve_off.grip import TwoGripSleeve

SCRIPT = "ours|moment=True|side='outer'|around=0.1"                      # cards 354 and 390
WRONG = 0.02
TRUE = dict(line=off.arm_line, rings=off.rings, toward=off.toward, Walk=off.Walk, undress=off.undress)
EMPTY = (0, 3)                                                          # the script's walks with nothing in the hand: to the shoulder end, to the cuff
aside.EXACT = aside.push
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
        stands = [g for g in u.robot_geoms if m.geom_contype[g] and not self._joints(m.geom_bodyid[g])]      # its own pedestal, trunk, base: a link can get stuck on them too
        self.own = self.can_meet(self.links + self.hand + stands)
        self.pairs = np.array(self.own, int).reshape(-1, 2)
        self.reach_o = m.geom_rbound[self.pairs].sum(1)

    def can_meet(self, parts, tries=15):
        """The pairs of the robot's own parts that the simulator lets press each other. Pairs that touch in more than half of some postures by chance are shapes that overlap: left out.
        (Arm._pairs leaves out what touches now; but the arm may rest against its own pedestal now.)"""
        m, weld, rng = self.m, lambda g: self.m.body_weldid[self.m.geom_bodyid[g]], np.random.default_rng(419)       # noqa: E731
        apart, up = {(int(x) >> 16, int(x) & 0xffff) for x in m.exclude_signature}, lambda b: m.body_weldid[m.body_parentid[b]]        # noqa: E731
        out = []
        for i, a in enumerate(parts):
            for b in parts[i + 1:]:
                x, y, p, q = weld(a), weld(b), int(m.geom_bodyid[a]), int(m.geom_bodyid[b])
                if x != y and up(x) != y and up(y) != x and (m.geom_contype[a] & m.geom_conaffinity[b] or m.geom_contype[b] & m.geom_conaffinity[a]) and (p, q) not in apart and (q, p) not in apart:
                    out.append((int(a), int(b)))
        lo, hi, free = np.maximum(self.lo, -np.pi), np.minimum(self.hi, np.pi), np.zeros(len(out))
        for _ in range(tries):
            self.set(rng.uniform(lo, hi))
            free += [mujoco.mj_geomDistance(m, self.d, a, b, 0.01, None) > 0 for a, b in out]
        self.see()
        return [x for x, n in zip(out, free) if n >= tries / 2]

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
            act, at = super().action(), self.at
        finally:
            self.step = step
        if self.t.free and self.miss >= 0.06:                           # in the look ahead the path goes on where this arm cannot follow: another posture may reach it
            self.at = min(at + self.step, self.far[-1])
        return act

    @property
    def done(self):
        return self.at >= self.far[-1] and (self.miss < 0.03 or self.t.free)


class Off:
    """One taking off: the script, or the script with a chain of postures for the arm."""

    def __init__(self, name, u, t, person):
        v = dict(ask=0.04, ask_grip=0.03, want=0.05, least=0.02, grip=0.045, wait=0.25, pull=2.5, effort=20000, dare=0.01)
        base, *more = name.split('|')
        v.update((k, float(x)) for k, x in (m.split('=') for m in more))
        self.v, self.u, self.t, self.wrong, self.log, self.way = v, u, t, error_of(person), {}, None
        self.does = base != 'script'
        self.arm = QuickArm(u, self.wrong)
        self.planner = GripPlanner(self.arm, person, want=v['want'], least=v['least'])
        self.planner.grip = v['grip']
        t.walks, t.walk, t.begins, t.lag, t.wait, t.free = 0, None, None, 0.0, v['wait'], False

    # ---------------------------------------------------------------- what the script would do
    def ahead(self, kw, q=None):
        """The script run on the joints alone from here: the hand's places and the script's mark at every step, and the arm's postures."""
        u = self.u
        a = Ahead(u, u.sim.data.qpos[u.robot_qadr].copy() if q is None else q)
        a.wrong, a.share, a.sleeve = self.wrong, SHARE, Still(u.sleeve)
        a.now()
        t = copy_on(self.t, a)
        t.begins, t.lag, t.free = None, 0.0, True
        H, M, Q = [a.sim.data.site_xpos[u.ee_site].copy()], [float(t.walks)], [a.sim.data.qpos[u.robot_qadr].copy()]

        def go(act):
            a.go(np.clip(act, -1, 1))
            H.append(t.goal.copy()), M.append(max(t.walk.mark(), M[-1])), Q.append(a.sim.data.qpos[u.robot_qadr].copy())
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

    closest, reached = (1.0, 1.0), 9.0                                  # m: the least room of links and gripper; the mark up to which the chain has the hand on the path

    # ---------------------------------------------------------------- the plan
    def path(self, H, M, Q, step=0.05):
        """The same path in even steps."""
        s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(H, axis=0), axis=1))])
        x = np.linspace(0, s[-1], max(2, int(np.ceil(s[-1] / step)) + 1))
        keep = np.concatenate([[True], np.diff(s) > 1e-9])
        at = lambda Y: np.array([np.interp(x, s[keep], y) for y in Y[keep].T]).T                         # noqa: E731
        return at(H), np.interp(x, s[keep], M[keep]), at(Q)

    def plan(self, kw, name, mark):
        """Looks along the rest of the script's path with the postures as they would come now, and looks for a chain of others if one of them comes too close.
        ``mark``: the place on the path from which it searches. Returns the way through the air to the chain's first posture, or None: go on as now."""
        import time
        began, arm, v = time.time(), self.arm, self.v
        arm.see()
        count, q = arm.count, self.u.sim.data.qpos[self.u.robot_qadr].copy()
        H, M, Q = self.path(*self.ahead(kw))
        if self.way is not None:                                        # the chain it has, for the path as it is now
            Q = np.array([self.posture(m) for m in M])
            to = [arm.to(x, h, turns=6) for x, h in zip(Q, H)]
            Q, R = self.planner.relax(np.array([x if y is None else y for x, y in zip(Q, to)]), H, q)
            self.way, self.marks = Q, rising(M)
            short = next((k for k, x in enumerate(to) if x is None), len(M))
            self.reached = self.marks[short - 1] if short else 0.0
        else:
            R, short = self.rooms(Q), len(M)
        log = {'asked' + name: cm(R[:, :-2].min()), 'asked_grip' + name: cm(R[:, -2].min())}
        if self.does and (short < len(M) or R[:, :-2].min() < v['ask'] or R[:, -2].min() < v['ask_grip']):
            found = self.planner.both_ways(q, H, int(np.argmin(np.abs(M - mark))), Q, most=v['effort'])
            log.update({'found' + name: int(found is not None), 'looked' + name: arm.count - count, 'plan_s' + name: round(time.time() - began, 1)})
            self.closest = R[:, :-2].min(), R[:, -2].min()
            better = lambda x: min(x[:, :-2].min(), v['ask']) + min(x[:, -2].min(), v['ask_grip'])       # noqa: E731
            if found is not None and better(found[2]) + 0.05 * (found[3] - short) / len(M) < better(R) + 0.005:      # not worth it: the script's own way is tried many times, this one never
                log.update({'found' + name: 0})
                found = None
            if found is not None:
                air, way, rooms, n = found
                log.update({'room' + name: cm(rooms[:, :-2].min()), 'room_grip' + name: cm(rooms[:, -2].min())})
                self.log.update(log)
                self.closest = rooms[:, :-2].min(), rooms[:, -2].min()
                self.way, self.marks = way, rising(M)
                self.reached = self.marks[n - 1]
                return list(air[1:])
        self.log.update(log)
        return None

    def posture(self, mark):
        return np.array([np.interp(mark, self.marks, self.way[:, k]) for k in range(self.way.shape[1])])

    # ---------------------------------------------------------------- the moves
    def toward(self, u, t, goal):
        """The hand to its goal, the rest of the arm along the chain."""
        t.goal, mark = goal, t.walk.mark()
        d, scale = u.sim.data, u.ACTION_REPEAT * u.ACTION_SCALE * u.action_scale()
        whole = self.posture(mark) - d.qpos[u.robot_qadr]
        w = t.walk
        if w.number in EMPTY and w.far[-1] - w.at > 0.03 and mark <= self.reached:      # the hand is empty and the chain has it on the path (3 mm): the joints just follow. Hand first and the rest beside it can end in another posture with the same hand
            t.lag, act = float(np.abs(whole).max()), self.v['pull'] * whole / scale
            return (act / max(1.0, np.abs(act).max())).astype(np.float32)
        from tools.rl_teachers import _damped_pos_ik
        mujoco.mj_jacSite(u.sim.model, d, t.jpos, t.jrot, u.ee_site)
        J = t.jpos[:, u.robot_dofadr]
        act = _damped_pos_ik(J, 2.5 * (goal - d.site_xpos[u.ee_site]), scale)
        free = whole - J.T @ np.linalg.solve(J @ J.T + 1e-4 * np.eye(3), J @ whole)
        t.lag, free = float(np.abs(free).max()), self.v['pull'] * free / scale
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
        self.log['air'] = self.log.get('air', 0) + spent

    def stand(self, go, q, steps):
        u = self.u
        for _ in range(int(np.ceil(steps))):
            go(np.clip(2.5 * (q - u.sim.data.qpos[u.robot_qadr]) / (u.ACTION_REPEAT * u.ACTION_SCALE * u.action_scale()), -1, 1))

    def think(self, go, kw, name, mark):
        """A plan, the time it takes, and the way to its first posture."""
        air = self.plan(kw, name, mark)
        self.stand(go, self.u.sim.data.qpos[self.u.robot_qadr].copy(), self.log.get('looked' + name, 0) * 0.0004 / 0.1)      # 0.4 ms for every posture it looks at
        if air:
            self.through_the_air(air, go)
        off.toward = script_toward if self.way is None else self.toward

    def undress(self, u, t, go, **kw):
        off.arm_line = lambda u: tuple(x + self.wrong for x in TRUE['line'](u))
        t.phase = 'down'
        self.think(go, kw, '', 1.0)
        if self.closest[0] < self.v['dare'] or self.closest[1] < 0:
            self.log['stays'] = 1
            return 1.0
        if self.does:
            t.begins = lambda walk: walk.number == 3 and self.again(t, go, kw)
        return TRUE['undress'](u, t, go, **kw)

    def again(self, t, go, kw):
        """The hand is empty over the elbow and the robot sees where the cuff is now: it looks again."""
        t.begins, walks, walk, t.walks = None, t.walks, t.walk, 3
        self.think(go, dict(kw, first_down=False), '2', 4.0)
        t.walks, t.walk = walks, walk


def rising(M):
    return np.maximum.accumulate(M + 1e-9 * np.arange(len(M)))


def told_push(wrong):
    """The script's links go aside for the person where the robot is told (card 426). Until then they were told the exact place, though the path was not."""
    def push(u, room, gain=4.0):
        if hasattr(u, 'person'):                                        # the look ahead has the person there already
            return aside.EXACT(u, room, gain)
        X, H = u.sim.data.geom_xpos, list(u.human_geoms)
        keep = X[H].copy()
        X[H] = keep + wrong
        try:
            return aside.EXACT(u, room, gain)
        finally:
            X[H] = keep
    return push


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
                     + 4 * (max(0.0, self.grip - b) / self.grip) ** 2 + 2 * max(0.0, (0.01 - b) / 0.01) + 20 * (b <= 0) + 3 * max(0.0, (0.015 - c) / 0.015) + 20 * (c <= 0))

    def both_ways(self, q, H, k, own, enough=(0.04, 0.035), most=20000):
        """A chain found from place ``k`` of the path, where the fewest postures have room, on to its end and back to its start, that the arm can get to; rather one close to the arm's posture ``q``.
        First it tries whether the script's own postures ``own`` get enough room by small changes; then no way through the air is needed.
        The first with ``enough`` room for links and gripper, else the best after ``most`` postures. (way through the air, postures, rooms, how many places it reaches) or None."""
        begun, best, least, good = self.arm.count, None, np.inf, lambda R: R[:, :-2].min() >= enough[0] and R[:, -2].min() >= enough[1] and R[:, -1].min() > 0        # noqa: E731
        own = [self.arm.to(x, h, turns=8) for x, h in zip(own, H)]
        n = next((k for k, x in enumerate(own) if x is None), len(own))      # so far the arm reaches along the path
        if n > max(k, len(H) / 2):
            way, rooms = self.relax(np.array(own[:n]), H[:n], q)
            best, least = (np.array([q]), stretched(way, len(H)), rooms, n), self.sum(rooms, len(H) - n)
            if n == len(H) and good(rooms):
                return best
        for keep, many in ((10, 8), (30, 16)):                          # quick first, then with more care
            T, self.keep = self.anywhere(H[k]), keep
            if not len(T):
                continue
            C = np.array([self.price(None, (self.arm.set(x), self.arm.room())[1]) for x in T]) + 0.05 * np.linalg.norm(T - q, axis=1)
            for i in self.thin(T, C, many, apart=0.8):
                if self.arm.count - begun > most:
                    return best
                way, back = (self.search(q, x, among=T[i][None])[0][2] for x in (H[k:], H[k::-1]))
                n = k + len(way)
                if len(back) < k + 1 or n <= len(H) / 2:
                    continue
                way, rooms = self.relax(np.concatenate([back[:0:-1], way]), H[:n])
                cost = self.sum(rooms, len(H) - n)
                if cost >= least:
                    continue
                air = self.connect(q, way[0], 0.8, tries=3000, clear=0.05)
                if air is None:
                    continue
                best, least = (air, stretched(way, len(H)), rooms, n), cost
                if n == len(H) and good(rooms):
                    return best
            if best is not None and best[3] == len(H) and best[2][:, :-2].min() >= 0.03 and best[2][:, -2].min() >= 0.025:
                return best
        return best

    def sum(self, rooms, missing):
        """What a chain costs; every place at the end of the path that it does not reach counts 1."""
        return float(np.sum([self.price(None, r) for r in rooms])) + 1.0 * missing


def stretched(way, n):
    """The last posture again for the places the arm does not reach."""
    return np.concatenate([way, np.repeat(way[-1:], n - len(way), axis=0)])


def episode(robot, arm, name, person, watch=None):
    """The task's own episode; what is counted goes by the real arm. Beside the task's row: the largest force of the gripper and of the other links, and what the plan was."""
    made, first, most = [], [0.0], dict(grip=0.0, link=0.0, at='')
    TwoGripSleeve.TIED_AT_THE_POINT = 'old ties' not in name
    exact = 'exact aside' in name                                       # as in cards 339 to 419
    name = name.replace('|old ties', '').replace('|exact aside', '')
    aside.push = aside.EXACT if exact else told_push(error_of(person))

    def undress(u, t, go, **kw):
        if name.startswith('watch'):                                    # card 426
            from tools.posture.watch import Watched
        m = (Watched if name.startswith('watch') else Off)(name, u, t, person)
        close = u.sleeve.hold

        def hold(points, gripper):
            m.log['far%d' % (1 + ('far1' in m.log))] = cm(np.linalg.norm(u.sleeve.positions()[points[len(points) // 2]] - gripper))
            close(points, gripper)
        u.sleeve.hold = hold
        made.append(m)
        off.Walk = Marked
        off.rings = true_rings
        try:
            return m.undress(u, t, go, **kw)
        finally:
            del u.sleeve.hold

    def true_rings(u):
        told, off.arm_line = off.arm_line, TRUE['line']
        try:
            return TRUE['rings'](u)
        finally:
            off.arm_line = told

    def see(u):
        if not made:
            first.append(u.robot_force_newtons)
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
        aside.push = aside.EXACT
        off.undress, off.arm_line, off.rings, off.toward, off.Walk = TRUE['undress'], TRUE['line'], TRUE['rings'], TRUE['toward'], TRUE['Walk']
        TwoGripSleeve.TIED_AT_THE_POINT = False
    r.update(way=name, mount_n=round(max(first[-20:]), 2), grip_n=round(most['grip'], 2), link_n=round(most['link'], 2), touch=most['at'], **(made[0].log if made else {}))
    return r
