"""The robot watches its own arm while it takes a sleeve off (card 426).

Card 419 plans the arm's posture before the sleeve comes off (off.py) and then nobody looks: the three hardest presses of its test came while the arm moved.
Here every movement the robot is about to make, whoever asked for it (script, plan, way through the air), first goes through ``Watch``: the smallest change of the joints' speeds with which no link
and no part of the gripper comes nearer to the person than a margin, and the nearer it is the slower it may come. The hand keeps to its way as far as that leaves it free; the joints that do not
move the hand give way first. Nothing is learned and nothing is looked up from the simulator: the robot's own joints, its shape, and the person where it is told, 2 cm wrong.

Where the hand then does not get on, it plans again from where it is; it closes the hand only where the edge is; and if it cannot get there it goes back the way it came and stops.
Before it plans again it comes a little nearer (``tight``).

A way for tools/posture/off_run.py: ``watch|link=0.035|hand=0.025``: the script, watched; it plans only where it does not get on (``again=0``: never). ``plan=1``: with card 419's plan from the start. ``exact=1``: the watcher is told the exact place (an upper bound, not a method).
"""
import mujoco
import numpy as np

from tools.posture import off as base

SHARE = 0.33                                                            # of the movement that is asked for the servos make about a third in a step
SLOW = 0.003                                                            # m in a step
MOST = 60                                                               # turns of the small solver


class Watch:
    """The smallest change of a movement that keeps every part of the arm away from the person."""

    def __init__(self, u, parts, hand, person, wrong, link=0.035, grip=0.015, soft=0.25, sees=0.12):
        self.u, self.wrong, self.soft, self.sees = u, wrong, soft, sees
        self.parts, self.person = np.array([*parts, *hand]), np.array(person)
        self.margin, self.links = np.array([link] * len(parts) + [grip] * len(hand)), len(parts)
        m = u.sim.model
        self.reach = m.geom_rbound[self.parts][:, None] + m.geom_rbound[self.person][None]
        self.J, self.seg, self.dof = np.zeros((3, m.nv)), np.zeros(6), u.robot_dofadr
        j = m.dof_jntid[self.dof]
        self.adr, has = m.jnt_qposadr[j], m.jnt_limited[j].astype(bool)
        self.lo, self.hi = np.where(has, m.jnt_range[j, 0], -np.inf), np.where(has, m.jnt_range[j, 1], np.inf)
        self.scale = np.broadcast_to(u.ACTION_REPEAT * u.ACTION_SCALE * u.action_scale(), len(self.dof)).astype(float)
        self.least, self.least_hand, self.changed = 1.0, 1.0, 0.0
        self.before = None

    def near(self):
        """For every part of the arm that is close: distance (m), how it changes with the joints, its margin, and which parts they are. One row for each of the (at most two) nearest parts of the person.
        An arm that trembles swings about five times a second and the robot looks ten times: it keeps away from where the person is and from where the person was at the last look."""
        d, P = self.u.sim.data, self.person
        now = d.geom_xpos[P].copy(), d.geom_xmat[P].copy()
        rows = self.close()
        if self.before is not None and np.abs(now[0] - self.before[0]).max() > 0.003:
            d.geom_xpos[P], d.geom_xmat[P] = self.before
            rows += self.close()
            d.geom_xpos[P], d.geom_xmat[P] = now
        self.before = now
        return rows

    def close(self):
        m, d = self.u.sim.model, self.u.sim.data
        X, rows = d.geom_xpos, []
        keep = X[self.person].copy()
        X[self.person] = keep + self.wrong
        gap = np.linalg.norm(X[self.parts][:, None] - X[self.person][None], axis=2) - self.reach
        for i in np.flatnonzero(gap.min(1) < self.sees):
            here = []
            for k in np.flatnonzero(gap[i] < self.sees):
                x = mujoco.mj_geomDistance(m, d, int(self.parts[i]), int(self.person[k]), self.sees, self.seg)
                if x < self.sees:
                    here.append((x, k, self.seg.copy()))
            for x, k, s in sorted(here, key=lambda h: h[0])[:2]:
                n = (s[:3] - s[3:]) * (1 if x > 0 else -1)
                if np.linalg.norm(n) < 1e-9:
                    continue
                n /= np.linalg.norm(n)
                mujoco.mj_jac(m, d, self.J, None, s[:3], m.geom_bodyid[self.parts[i]])
                rows.append((x, n @ self.J[:, self.dof], self.margin[i], i, k))
        X[self.person] = keep
        return rows

    def __call__(self, act):
        """The action, changed as little as needed."""
        u, n = self.u, len(self.dof)
        act = np.clip(np.asarray(act, float), -1, 1)
        rows = self.near()
        links = self.links
        self.now = min([r[0] for r in rows if r[3] < links], default=self.sees), min([r[0] for r in rows if r[3] >= links], default=self.sees)
        if rows:
            x, _, _, i, k = min(rows, key=lambda r: r[0] - r[2])
            name = lambda g: u.sim.model.body(u.sim.model.geom_bodyid[g]).name.split('/')[-1]            # noqa: E731
            self.who = '%s to %s %.1f cm' % (name(self.parts[i]), name(self.person[k]), 100 * x)
        self.least, self.least_hand, self.changed = min(self.least, self.now[0]), min(self.least_hand, self.now[1]), 0.0
        if not rows:
            return act.astype(np.float32)
        want = act * self.scale * SHARE                                 # what the joints would do in this step (rad)
        A = np.array([r[1] for r in rows])
        b = np.array([np.clip(-self.soft * (x - margin), -0.05, 0.012) for x, _, margin, _, _ in rows])      # so much (m) it must at least go away; below 0: so much it may come nearer
        fast = np.abs(np.array([r[1] for r in rows])) @ self.scale * SHARE      # m in a step at most
        b = np.where(fast < SLOW, np.minimum(b, 0.0), np.minimum(b, 0.7 * fast))      # what the joints hardly move, like the mount's first link, they cannot take away: it only must not come nearer
        if (A @ want >= b).all():
            return act.astype(np.float32)
        d = u.sim.data
        mujoco.mj_jacSite(u.sim.model, d, self.J, None, u.ee_site)
        K = self.J[:, self.dof]
        most = self.scale * SHARE
        q = d.qpos[self.adr]
        lo, hi = np.maximum(-most, np.minimum(self.lo - q, 0)), np.minimum(most, np.maximum(self.hi - q, 0))
        x = smallest(want, K.T @ K / 0.01 ** 2 + np.eye(n) / 0.1 ** 2, np.vstack([A, np.eye(n), -np.eye(n)]), np.concatenate([b, lo, -hi]))
        out = np.clip(x / most, -1, 1)
        self.changed = float(np.abs(K @ (x - want)).max())
        return out.astype(np.float32)


def smallest(x0, H, A, b, give=1e-7):
    """The x next to ``x0`` (in the measure H) with A x >= b; where that cannot be, as nearly as possible (Hildreth's rule, one line at a time)."""
    G = np.linalg.solve(H, A.T)
    M, r, y = A @ G, b - A @ x0, np.zeros(len(b))
    D = np.diag(M) + give
    for _ in range(MOST):
        old = y.copy()
        for i in range(len(b)):
            y[i] = max(0.0, y[i] + (r[i] - M[i] @ y - give * y[i]) / D[i])
        if np.abs(y - old).max() < 1e-6 * (1 + np.abs(y).max()):
            break
    return x0 + G @ y


class GiveUp(Exception):
    pass


class Watched(base.Off):
    """Card 419's way with ``Watch`` over every movement."""

    def __init__(self, name, u, t, person):
        mine = dict(link=0.035, hand=0.025, soft=0.25, plan=0, exact=0, stuck=25, again=2, late=150, begin=0.005, tight=0.025)
        more = [m.split('=') for m in name.split('|')[1:]]
        mine.update((k, float(x)) for k, x in more if k in mine)
        super().__init__('|'.join(['plan' if mine['plan'] else 'script', *('='.join(m) for m in more if m[0] not in mine)]), u, t, person)
        self.w, a = mine, self.arm
        self.watch = Watch(u, a.links, a.hand, a.person, 0 * self.wrong if mine['exact'] else self.wrong, mine['link'], mine['hand'], mine['soft'])
        self.trail, self.still, self.last, self.busy, self.replans, self.steps, self.other = [], 0, None, False, 0, 0, 0

    # ---------------------------------------------------------------- every step
    def step(self, act):
        u, same = self.u, np.clip(act, -1, 1).astype(np.float32)
        act = self.watch(act)
        self.go(act)
        self.steps, self.other = self.steps + 1, self.other + int(not np.array_equal(act, same))
        self.trail.append(u.sim.data.qpos[u.robot_qadr].copy())
        self.log.update(other=self.other, near=base.cm(self.watch.least), near_hand=base.cm(self.watch.least_hand), held=self.log.get('held', 0) + int(self.watch.changed > 0.001))
        self.stuck()

    def stuck(self):
        """The way does not go on because the arm is held away from the person: it plans again from here, at most ``again`` times."""
        w = self.t.walk
        if self.busy or w is None:
            return
        if self.last is not None and self.last[0] is not w:
            self.watch.margin[:len(self.arm.links)] = self.w['link']
        on = self.last is None or self.last[0] is not w or w.at > self.last[1] + 1e-4 or w.done
        self.last, self.still = (w, w.at), 0 if on else self.still + 1
        if self.still >= self.w['stuck'] and self.watch.now[0] < self.w['link'] + 0.01 and self.watch.margin[0] > self.w['tight']:      # first a little nearer, still more than the 2 cm it is told wrong
            self.watch.margin[:len(self.arm.links)], self.still, self.log['tight'] = self.w['tight'], 0, 1
        elif self.still >= self.w['stuck'] and self.replans < self.w['again'] and w.number in base.EMPTY:
            self.replans, self.still, self.busy = self.replans + 1, 0, True
            try:
                kw = dict(self.kw, first_down=False) if w.number >= 3 else self.kw
                walks, walk, self.t.walks, way, does = self.t.walks, w, 3 if w.number >= 3 else 0, self.way, self.does
                self.way, self.does = None, True
                self.think(self.step, kw, '3', 1.0 + w.number)
                self.does = does
                if self.way is not None:                                # the walk begins again from where the hand is now, as in the plan
                    w.pts[0] = self.u.sim.data.site_xpos[self.u.ee_site]
                    w.far, w.at = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(w.pts, axis=0), axis=1))]), 0.0
                else:
                    self.way = way
                    base.off.toward = base.script_toward if way is None else self.toward
                self.t.walks, self.t.walk = walks, walk
            finally:
                self.busy = False

    def plan(self, kw, name, mark):
        air = super().plan(kw, name, mark)
        if name == '3' and self.way is not None and (self.closest[0] < 0.01 or self.closest[1] < 0):      # nothing better is there: it does not go there
            self.way = None
            return None
        return air

    def closes(self):
        """The hand closes only where the edge is: else it goes on for a while, and if it still is not there it gives up."""
        w = self.t.walk
        for _ in range(int(self.w['late'])):
            if w is None or w.done or (w.at >= w.far[-1] and w.miss < 0.06):
                return
            self.other += 1
            self.step(w.action())
        self.log['late'] = round(100 * w.miss, 1)
        raise GiveUp

    def goes_back(self):
        """The way it came."""
        way, self.busy = self.trail[::-3], True
        self.t.sleeve_off = False
        self.log['back'] = 1
        for q in way[:150]:
            self.stand(self.step, q, 1)

    def undress(self, u, t, go, **kw):
        self.go, self.kw = go, kw
        release = u.sleeve.release

        def closes():
            self.closes()
            release()
        for _ in range(15):                                             # before anything it takes the arm away from the person where that is too near
            act = self.watch(np.zeros(len(self.watch.dof)))
            if self.watch.changed < 0.0005:
                break
            self.step(act)
        if min(self.watch.now) < self.w['begin']:                       # a mount against the person: no movement of the arm helps
            self.log['stays'] = 1
            return 1.0
        u.sleeve.release = closes
        try:
            return super().undress(u, t, self.step, **kw)
        except GiveUp:
            u.sleeve.let_go()
            self.goes_back()
            return 1.0
        finally:
            del u.sleeve.release


class SleeveOn:
    """The same watcher over the script that puts a sleeve on. Name in the one command: ``watch=script|link=0.035|hand=0.025``. The script's clock stands while the hand is held back more than 6 cm from its path."""

    def __init__(self, name, u, way, person):
        from tools.foresee.moves import mover
        v = dict(link=0.035, hand=0.025, soft=0.25)
        v.update((k, float(x)) for k, x in (m.split('=') for m in name.split('|')[1:]))
        self.u, self.t, self.log = u, mover(u, way, person), {}
        wrong = np.broadcast_to(self.t.wrong, (3, 3))[0]
        a = base.QuickArm(u, wrong)
        self.watch, self.push = Watch(u, a.links, a.hand, a.person, wrong, v['link'], v['hand'], v['soft']), base.told_push(wrong)

    def action(self):
        from tools.dressing_path import aside
        t, aside.push = self.t, self.push                               # the links go aside for the person where the robot is told, too
        try:
            act = t.action()
        finally:
            aside.push = aside.EXACT
        act, w = self.watch(act), self.watch
        if t.thread is None and w.changed > 0.001 and np.linalg.norm(t.last_err) > 0.06:
            t.held += 1
            self.log['waits'] = self.log.get('waits', 0) + 1
        self.log.update(near=base.cm(w.least), near_hand=base.cm(w.least_hand), held=self.log.get('held', 0) + int(w.changed > 0.001))
        return act
