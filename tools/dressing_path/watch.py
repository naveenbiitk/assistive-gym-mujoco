"""The robot watches its own arm at every step of a cloth task and lets no part of it come near the person (card 426).

``damper.py`` (card 428) slows a part of the robot that comes close to the person, inside the script's own step to its next goal. ``Watch`` stands over every movement, whoever asked for it, and adds:
- **an arm that trembles** swings about five times a second and the robot looks ten times: it keeps away from where the person is and from where the person was at the last look
- **a margin of its own for links and gripper,** both wider than the 2 cm by which the robot is told the person wrong
- **what no joint can take away** (a mount, a link that hardly moves) does not hold the rest of the arm fast
On 585 new people it was no better than ``slow=0.03`` alone (WATCH_RESULTS.md), so no method uses it.
Nothing is learned and nothing is looked up from the simulator: the robot's own joints and shape, and the person where it is told (``u.told_wrong``).

``Watched`` is the script that takes a sleeve off with ``Watch`` over it, in the one command ``script|watch=1`` or ``script|watch={'link':0.035,'hand':0.025}``. In sleeve on: ``watch=script`` (``SleeveOn``). Beyond the watching:
- it does not begin where the robot already stands against the person (``begin``), which no movement of the arm repairs
- where the arm is held back and the hand does not get on, the links may come a little nearer (``tight``), still more than the 2 cm
- the hand closes only when it is where it wanted to go, however long that takes (``late`` steps at most); if it cannot get there it goes back the way it came and stops
"""
import mujoco
import numpy as np

SHARE = 0.33                                                            # of the movement that is asked for the servos make about a third in a step
SLOW = 0.003                                                            # m in a step
MOST = 60                                                               # turns of the small solver
NUMBERS = dict(link=0.035, hand=0.025, soft=0.25, tight=0.025, stuck=25, late=150, begin=0.005, swing=1)


def parts_of(u):
    """The shapes of the robot that its arm's joints move: (links, those that go with the hand)."""
    m = u.sim.model
    mine, hand = set(m.dof_jntid[u.robot_dofadr]), m.body_weldid[m.site_bodyid[u.ee_site]]

    def moved(b):
        while b:
            if any(j in mine for j in range(m.body_jntadr[b], m.body_jntadr[b] + m.body_jntnum[b])):
                return True
            b = m.body_parentid[b]
        return False
    G = [g for g in u.robot_geoms if m.geom_contype[g] and moved(m.geom_bodyid[g])]
    own = lambda g: m.body_weldid[m.geom_bodyid[g]] == hand                                              # noqa: E731
    return [g for g in G if not own(g)], [g for g in G if own(g)]


class Watch:
    """The smallest change of a movement that keeps every part of the arm away from the person."""

    def __init__(self, u, link=0.035, hand=0.025, soft=0.25, sees=0.12, swing=1):
        self.u, self.soft, self.sees, self.swing = u, soft, sees, swing
        m, (links, grip) = u.sim.model, parts_of(u)
        self.parts, self.links = np.array([*links, *grip]), len(links)
        self.person = np.array([g for g in u.human_geoms if m.geom_contype[g] or m.geom_conaffinity[g]])
        self.margin = np.array([link] * len(links) + [hand] * len(grip))
        self.reach = m.geom_rbound[self.parts][:, None] + m.geom_rbound[self.person][None]
        self.J, self.seg, self.dof = np.zeros((3, m.nv)), np.zeros(6), u.robot_dofadr
        j = m.dof_jntid[self.dof]
        self.adr, has = m.jnt_qposadr[j], m.jnt_limited[j].astype(bool)
        self.lo, self.hi = np.where(has, m.jnt_range[j, 0], -np.inf), np.where(has, m.jnt_range[j, 1], np.inf)
        self.scale = np.broadcast_to(u.ACTION_REPEAT * u.ACTION_SCALE * u.action_scale(), len(self.dof)).astype(float)
        self.least, self.least_hand, self.changed, self.now, self.before = 1.0, 1.0, 0.0, (sees, sees), None

    def near(self):
        """For every part of the arm that is close: distance (m), how it changes with the joints, its margin, and which parts they are. One row for each of the (at most two) nearest parts of the person."""
        d, P = self.u.sim.data, self.person
        now = d.geom_xpos[P].copy(), d.geom_xmat[P].copy()
        rows = self.close()
        if self.swing and self.before is not None and np.abs(now[0] - self.before[0]).max() > 0.003:
            d.geom_xpos[P], d.geom_xmat[P] = self.before
            rows += self.close()
            d.geom_xpos[P], d.geom_xmat[P] = now
        self.before = now
        return rows

    def close(self):
        m, d = self.u.sim.model, self.u.sim.data
        X, rows, wrong = d.geom_xpos, [], self.u.__dict__.get('told_wrong')
        keep = X[self.person].copy()
        X[self.person] = keep + (0 if wrong is None else wrong)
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
                mujoco.mj_jac(m, d, self.J, None, s[:3], m.geom_bodyid[self.parts[i]])
                rows.append((x, n / np.linalg.norm(n) @ self.J[:, self.dof], self.margin[i], i, k))
        X[self.person] = keep
        return rows

    def __call__(self, act):
        """The action, changed as little as needed."""
        u, n = self.u, len(self.dof)
        act, rows = np.clip(np.asarray(act, float), -1, 1), self.near()
        self.now = min([r[0] for r in rows if r[3] < self.links], default=self.sees), min([r[0] for r in rows if r[3] >= self.links], default=self.sees)
        self.least, self.least_hand, self.changed = min(self.least, self.now[0]), min(self.least_hand, self.now[1]), 0.0
        if not rows:
            return act.astype(np.float32)
        most = self.scale * SHARE
        want = act * most                                               # what the joints would do in this step (rad)
        A = np.array([r[1] for r in rows])
        b = np.array([np.clip(-self.soft * (x - margin), -0.05, 0.012) for x, _, margin, _, _ in rows])      # so much (m) it must at least go away; below 0: so much it may come nearer
        fast = np.abs(A) @ most                                         # m in a step at most
        b = np.where(fast < SLOW, np.minimum(b, 0.0), np.minimum(b, 0.7 * fast))      # what the joints hardly move they cannot take away: it only must not come nearer
        if (A @ want >= b).all():
            return act.astype(np.float32)
        d = u.sim.data
        mujoco.mj_jacSite(u.sim.model, d, self.J, None, u.ee_site)
        K, q = self.J[:, self.dof], d.qpos[self.adr]
        lo, hi = np.maximum(-most, np.minimum(self.lo - q, 0)), np.minimum(most, np.maximum(self.hi - q, 0))
        x = smallest(want, K.T @ K / 0.01 ** 2 + np.eye(n) / 0.1 ** 2, np.vstack([A, np.eye(n), -np.eye(n)]), np.concatenate([b, lo, -hi]))      # 1 cm of the hand counts like 0.1 rad of a joint: the hand keeps to its way first
        self.changed = float(np.abs(K @ (x - want)).max())
        return np.clip(x / most, -1, 1).astype(np.float32)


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


class SleeveOn:
    """``Watch`` over the script that puts a sleeve on: ``watch=script|on=0|sway=0|link=0.035``. The script's clock stands while the hand is held back more than 6 cm from its path."""

    def __init__(self, u, way, person, numbers):
        from tools.foresee.moves import mover
        self.t, self.watch = mover(u, way, person), Watch(u, **numbers)

    def action(self):
        t, act = self.t, self.watch(self.t.action())
        t.held += t.thread is None and self.watch.changed > 0.001 and np.linalg.norm(t.last_err) > 0.06
        return act


class GiveUp(Exception):
    pass


class Watched:
    """Taking a sleeve off with ``Watch`` over the script."""

    def __init__(self, u, t, go, numbers, row):
        self.v = dict(NUMBERS, **(numbers if isinstance(numbers, dict) else {}))
        v = self.v
        self.u, self.t, self.go, self.log, self.trail = u, t, go, row, []
        self.watch, self.last, self.still, self.busy = Watch(u, v['link'], v['hand'], v['soft'], swing=v['swing']), None, 0, False
        t.walk = None

    def step(self, act):
        u, w = self.u, self.watch
        self.go(w(act))
        self.trail.append(u.sim.data.qpos[u.robot_qadr].copy())
        self.log.update(near_cm=round(100 * w.least, 1), near_hand_cm=round(100 * w.least_hand, 1), held=self.log.get('held', 0) + int(w.changed > 0.001))
        self.stuck()

    def stuck(self):
        """The hand does not get on because the arm is held away from the person: the links may come a little nearer until this walk is over."""
        w, links = self.t.walk, slice(self.watch.links)
        if self.busy or w is None:
            return
        if self.last is None or self.last[0] is not w:
            self.watch.margin[links] = self.v['link']
        on = self.last is None or self.last[0] is not w or w.at > self.last[1] + 1e-4 or w.done
        self.last, self.still = (w, w.at), 0 if on else self.still + 1
        if self.still >= self.v['stuck'] and self.watch.now[0] < self.v['link'] + 0.01:
            self.watch.margin[links], self.still, self.log['tight'] = self.v['tight'], 0, 1

    def closes(self):
        """The hand closes only where it wanted to go."""
        w = self.t.walk
        for _ in range(int(self.v['late'])):
            if w is None or w.done or w.at >= w.far[-1] and w.miss < 0.06 or min(self.watch.now) > self.v['link'] + 0.03:      # there; or nobody is near, so it is not the watching that keeps the hand away: as the script does
                return
            self.step(w.action())
        self.log['gave_up'] = 1
        raise GiveUp

    def goes_back(self):
        """The way it came."""
        u, self.busy = self.u, True
        for q in self.trail[::-3][:150]:
            self.step(np.clip(2.5 * (q - u.sim.data.qpos[u.robot_qadr]) / self.watch.scale, -1, 1))

    def __call__(self, undress, **kw):
        u, release = self.u, self.u.sleeve.release

        def closes():
            self.closes()
            release()
        for _ in range(15):                                             # before anything it takes the arm away from the person where that is too near
            act = self.watch(np.zeros(len(self.watch.dof)))
            if self.watch.changed < 0.0005:
                break
            self.step(act)
        if min(self.watch.now) < self.v['begin']:
            self.log['not_begun'] = 1
            for _ in range(10):                                         # it stands still, and what it presses meanwhile counts like in every other run
                self.go(np.zeros(len(self.watch.dof), np.float32))
            return 1.0
        u.sleeve.release = closes
        try:
            return undress(u, self.t, self.step, **kw)
        except GiveUp:
            u.sleeve.let_go()
            self.goes_back()
            return 1.0
        finally:
            del u.sleeve.release
