"""A feeding arm that keeps clear of the person and the wheelchair in every step, not only when it plans (card 410).

Two changes to card 399's arm (``PullingArm``, both repairs on):

* **The whole way is planned.** The old plan ended 3 cm in front of the lips, but the arm draws the spoon out straight for 16 cm. Those last 8 cm nobody had looked at, and there the arm's second
  link came down on the hand on the armrest. Now the way out is in the plan, and the arm follows the planned postures along the way instead of being drawn towards one of two.
* **It watches.** Before every step the change of the joints is altered as little as needed so that no link and no finger comes nearer than a margin to the person or the wheelchair, and the nearer
  it is the slower it may come. The joints that leave the spoon where it is give way first.

By sight the person is what the robot's own depth camera measured before the bite, and the head where the camera finds it now. The robot is told nothing else.
"""
import mujoco
import numpy as np
from scipy.spatial import cKDTree

from tools.hard_bite.bite import Bite
from tools.hard_bite.robot import HeldSpoon, PullingArm

SETTINGS = dict(whole=1, watch=1, link=0.04, finger=0.012, chair=0.015, soft=0.3, live=1, draw=0.3, enough=0.025, pull=0, push=0, across=0, ring=0, give=4.0, wrist=0.03, settle=0.5, fault=0)


def smallest(x0, H, A, b, give=1e-7, turns=60):
    """The x next to ``x0`` (in the measure H) with A x >= b; where that cannot be, as nearly as possible (Hildreth's rule; from card 426)."""
    G = np.linalg.solve(H, A.T)
    M, r, y = A @ G, b - A @ x0, np.zeros(len(b))
    D = np.diag(M) + give
    for _ in range(turns):
        old = y.copy()
        for i in range(len(b)):
            y[i] = max(0.0, y[i] + (r[i] - M[i] @ y - give * y[i]) / D[i])
        if np.abs(y - old).max() < 1e-6 * (1 + np.abs(y).max()):
            break
    return x0 + G @ y


class GivingSpoon(HeldSpoon):
    """Going in, the hand gives way like it does going out: card 399's hand went on to its full depth also when the teeth had closed in front of the spoon, and pressed the spoon into its holder's
    spring with up to 10 N. The same spring says how hard the spoon is pressed; above ``give`` newton the hand stays back so far that it is ``give`` newton again."""

    def go(self, state, now):
        """The spoon stands still in front of the lips for ``settle`` s before it goes in. An arm that comes late found the mouth open and went in while it was still 1 cm too low."""
        if not (state == 'in' and self.state == 'waits' and now - self.since < self.arm.set['settle']):
            super().go(state, now)

    def _goal(self, now):
        give, pressed = self.arm.set['give'], self.arm.pressed()
        if give and self.w.along * pressed > give:
            if self.state == 'in':
                self.go('rests', now)
            if self.state == 'rests':
                R, place = self.places(self.seen(now))
                deep = self.w.deep - float((self.spoon()[0] - place(self.w.deep, self.w.lift)) @ R[:, 2])          # where the hand is now
                self.line = min(self.w.deep if self.line is None else self.line, deep - (pressed - give / self.w.along))
        return super()._goal(now)


class ClearArm(PullingArm):
    AWAY = 0.16                                                   # m that the bite draws the spoon out (tools/feed_faces/bite.py)
    SPOON = GivingSpoon
    STANDS, LASTS = 0.5, 5.0                                      # s
    holder, draws_back = None, False
    MARGIN_SEES = 0.05                                            # m beyond its margin from where a part is watched

    def __init__(self, env):
        super().__init__(env)
        self.set = {**SETTINGS, **env.CARD.set}
        m = env.sim.model
        name = [m.body(m.geom_bodyid[g]).name for g in self.own]
        self.is_finger, self.is_wrist = np.array(['finger' in n for n in name]), np.array([n.endswith('link_7') for n in name])
        self.furniture = np.array(sorted(env.furniture_geoms), dtype=int)
        self.people = np.array([g for g in env.human_geoms if m.geom_contype[g]], dtype=int)
        self.chains, self.least, self.held_off, self.J1 = None, 1.0, 0, np.zeros((3, m.nv))

    # ------------------------------------------------------------------ the plan
    def start(self, face):
        """As before, backwards from the mouth, but with the whole way out: [deep, 3 cm in front, ..., 16 cm out] and [3 cm in front, ..., start]."""
        if not self.set['whole']:
            return super().start(face)
        env, m = self.env, self.env.sim.model
        bite = Bite(env.BITE, None, None, env.tool_class)
        d = mujoco.MjData(m)
        d.qpos[:], d.mocap_pos[:], d.mocap_quat[:] = env.sim.data.qpos, env.sim.data.mocap_pos, env.sim.data.mocap_quat
        q0, at0 = env.robot_joint_angles().copy(), self.spoon()[0]
        rng, best = np.random.default_rng(0), None
        for yaw in self.YAWS:
            bite.yaw = yaw
            R, place = bite.places(face)
            w = bite.w
            out = [place(deep, w.lift) for deep in (w.deep, -w.stand, w.deep - 0.11, w.deep - self.AWAY)]
            to = [out[1] + t * (at0 - out[1]) for t in (0.25, 0.5, 0.75, 1.0)]
            for k in range(self.SEEDS):
                q = q0 + (rng.uniform(-1, 1, len(q0)) * (0.8 if k < 12 else 2.0) if k else 0.0)
                q = np.where(self.free, q, np.clip(q, self.lower + 0.05, self.upper - 0.05))
                least, good, chains = self.CLEAR, True, [[], []]
                for n, way in enumerate((out, to)):
                    for i, p in enumerate(way):
                        if n and not i:
                            q = chains[0][1]                       # from 3 cm in front of the lips to the start
                        new = self.solve(d, q, p, R, steps=25 if n or i else 60)
                        if new is None or (n or i) and np.abs(new - q).max() > 0.8:
                            good = False
                            break
                        q = new
                        least = min(least, self.clearance(d))
                        if least < (0.0 if best is None else best[1]):
                            good = False
                            break
                        chains[n].append(q)
                    if not good:
                        break
                if not good:
                    continue
                turns = 2 * np.pi * np.round((chains[1][-1] - q0) / (2 * np.pi)) * self.free                  # whole turns do not matter
                chains = [[p - turns for p in c] for c in chains]
                if any((p < self.lower + 0.03).any() or (p > self.upper - 0.03).any() for c in chains for p in c):
                    continue
                score = least - 0.0004 * abs(yaw)
                if best is None or score > best[0]:
                    best = (score, least, [chains[0][0], chains[0][1], chains[1][-1]], yaw, chains, (out, to))
                if least >= self.set['enough'] and k >= 4:
                    break
            if best is not None and best[1] >= self.set['enough']:
                break
        self.plan = best
        if best is not None:
            out, to = best[5]
            self.chains = ((np.array(out), np.array(best[4][0])), (np.array([out[1], *to]), np.array([best[4][0][1], *best[4][1]])))
            env.sim.data.qpos[env.robot_qadr] = best[2][-1]
            env.hold_initial_pose()

    def wanted(self):
        """The planned posture for where the spoon is now."""
        P, Q = self.chains[1 if self.bite.state in ('comes', 'waits') else 0]
        at, best = self.spoon()[0], None
        for a, b, qa, qb in zip(P[:-1], P[1:], Q[:-1], Q[1:]):
            t = float(np.clip((at - a) @ (b - a) / max((b - a) @ (b - a), 1e-9), 0, 1))
            far = np.linalg.norm(a + t * (b - a) - at)
            if best is None or far < best[0]:
                best = far, qa + t * (qb - qa)
        return best[1]

    def drawn(self, q):
        """What pulls the arm to the planned posture; the joints() of card 374 uses it where the spoon does not mind."""
        return np.clip(self.set['draw'] * (self.wanted() - q), -0.03, 0.03)

    def joints(self, e, J):
        if self.chains is None:
            return super().joints(e, J)
        plan, self.plan = self.plan, None                          # the way itself, without the old pull
        try:
            dq = super().joints(e, J)
        finally:
            self.plan = plan
        q = self.env.robot_joint_angles()
        A = J @ J.T + 1e-4 * np.eye(6)
        side = (np.eye(len(q)) - J.T @ np.linalg.solve(A, J)) @ self.drawn(q)
        ends = ~self.free & ((q + dq + side < self.lower + self.EDGE) & (side < 0) | (q + dq + side > self.upper - self.EDGE) & (side > 0))
        if ends.any():
            return dq
        room = (self.per_action - np.abs(dq).clip(max=self.per_action)) / np.maximum(np.abs(side), 1e-9)          # only with the speed that the way of the spoon leaves over
        room = np.where(np.sign(dq) * np.sign(side) < 0, np.inf, room)
        return dq + side * min(1.0, float(room.min()))

    # ------------------------------------------------------------------ the watcher
    def person_points(self):
        """By sight: the body as it was measured before the bite, and with ``live`` the head where the camera finds it now and what it sees now."""
        tree, cloud, planes = self.points
        eyes = getattr(self, 'look', None)
        if eyes is None or not self.set['live'] or eyes.last is None:
            return tree, cloud
        if getattr(self, 'live_at', None) != eyes.last:
            self.live_at = eyes.last
            f = eyes.eyes.finder
            head = f.v[f.model.skin] @ f.R.T + f.t
            if not hasattr(self, 'body_cloud'):
                self.body_cloud = cloud[cKDTree(head).query(cloud)[0] > 0.03]
            now = eyes.eyes.points
            p = np.vstack([self.body_cloud, head[::3], now[::4]])
            self.now = cKDTree(p), p
        return self.now

    def rows(self):
        """For every part of the arm that is close to something: (distance m, how it changes with the joints, its margin, what it is)."""
        env, m, d, s = self.env, self.env.sim.model, self.env.sim.data, self.set
        out, dofs = [], env.robot_dofadr
        margin = np.where(self.is_finger, s['finger'], np.where(self.is_wrist, s['wrist'], s['link']))

        def row(x, n, p, g, margin, what):
            mujoco.mj_jac(m, d, self.J1, None, p, m.geom_bodyid[g])
            out.append((x, n @ self.J1[:, dofs], margin, what))
        sets = [(self.furniture, np.full(len(self.own), s['chair']), 'chair')]
        if self.points is None:
            sets.append((self.people, margin, 'person'))
        for geoms, least, what in sets:
            gap = np.linalg.norm(d.geom_xpos[self.own][:, None] - d.geom_xpos[geoms][None], axis=2) - m.geom_rbound[self.own][:, None] - m.geom_rbound[geoms][None]
            for i in range(len(self.own)):
                far = least[i] + self.MARGIN_SEES
                for j in np.flatnonzero(gap[i] < far):
                    x = mujoco.mj_geomDistance(m, d, int(self.own[i]), int(geoms[j]), far, self.segment)
                    if x < far:
                        n = (self.segment[:3] - self.segment[3:]) * (1 if x > 0 else -1)
                        if np.linalg.norm(n) > 1e-9:
                            row(x, n / np.linalg.norm(n), self.segment[:3].copy(), self.own[i], least[i], what)
        if self.points is not None:
            tree, cloud = self.person_points()
            for i, (g, side) in enumerate(zip(self.own, self.points[2])):
                far = margin[i] + self.MARGIN_SEES
                near = tree.query_ball_point(d.geom_xpos[g], m.geom_rbound[g] + far + self.SKIN)
                if not near:
                    continue
                G = d.geom_xmat[g].reshape(3, 3)
                x = (cloud[near] - d.geom_xpos[g]) @ G
                h = x @ side[:, :3].T + side[:, 3]
                which = h.argmax(1)
                h = h[np.arange(len(h)), which] - self.SKIN
                k = int(h.argmin())
                if h[k] < far:
                    row(float(h[k]), -G @ side[which[k], :3], cloud[near[k]], g, margin[i], 'person')
        return out

    def watch(self, dq):
        rows = self.rows()
        self.closest = min((r[0] for r in rows if r[3] == 'person'), default=1.0)
        self.least = min(self.least, self.closest)
        if not rows:
            return dq
        A = np.array([r[1] for r in rows])
        b = np.array([np.clip(-self.set['soft'] * (r[0] - r[2]), -0.05, 0.006) for r in rows])          # m in this step that it must go away; below 0: that it may come nearer
        fast = np.abs(A) @ self.per_action
        b = np.minimum(b, 0.7 * fast)
        if (A @ dq >= b - 1e-6).all():
            return dq
        self.held_off += 1
        env, n = self.env, len(dq)
        now, R = self.spoon()
        mujoco.mj_jac(env.sim.model, env.sim.data, self.jp, self.jr, now, self.hand)
        K = np.vstack([self.jp[:, env.robot_dofadr], 0.12 * self.jr[:, env.robot_dofadr]])
        q = env.robot_joint_angles()
        lo, hi = np.maximum(-self.per_action, np.minimum(np.where(self.free, -9, self.lower + self.EDGE) - q, 0)), np.minimum(self.per_action, np.maximum(np.where(self.free, 9, self.upper - self.EDGE) - q, 0))
        return smallest(dq, K.T @ K / 0.01 ** 2 + np.eye(n) / 0.1 ** 2, np.vstack([A, np.eye(n), -np.eye(n)]), np.concatenate([b, lo, -hi]))

    def stretched(self):
        return 0.0 if self.opened else super().stretched()

    def pressed(self):
        """m that the spoon is pressed into the holder."""
        m, d = self.env.sim.model, self.env.sim.data
        return 0.0 if self.opened else max(0.0, float(d.qpos[m.jnt_qposadr[mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_JOINT, 'tool/holder_along')]]))

    def bent(self):
        return 0.0 if self.opened else super().bent()

    @property
    def opened(self):
        return self.holder is not None and self.holder.opened_at is not None

    def action(self):
        now, b = self.env.sim.data.time, self.bite
        if self.set['fault'] and b.state in ('rests', 'faulty'):
            a = self.fault(now)
            if a is not None:
                return a
        if self.opened and not self.draws_back:                    # the switch in the holder: the arm stands still, then it goes straight back
            if now - self.holder.opened_at < self.STANDS:
                return np.zeros(len(self.per_action), dtype=np.float32)
            self.draws_back = True
            if b.state not in ('done',):
                b.go('out', now)
                b.line, b.far, b.mark, b.waits_until = tuple(np.copy(x) for x in self.spoon()), 0.0, None, 0.0
        if self.opened:
            self.came = -1.0                                       # nothing to pull at: the hand does not run ahead
        a = super().action()
        if self.set['watch']:
            a = np.clip(self.watch(a * self.per_action) / self.per_action, -1, 1).astype(np.float32)
        return a

    def fault(self, now):
        """For testing the holder alone: half a second after the spoon rests in the mouth the program breaks. It drives the hand on, at full speed and without watching, in one direction for ``LASTS`` seconds:
        1 further in, 2 and 3 to the sides, 4 up, 5 down, 6 out. The switch in the holder stops the arm."""
        b = self.bite
        if b.state == 'rests' and now - b.since < 0.5:
            return None
        if b.state == 'rests':
            b.go('faulty', now)
            self.broke = tuple(np.copy(x) for x in self.spoon())
        if now - b.since > self.LASTS:
            b.go('done', now)
            b.goal = lambda t: (*self.spoon(), 0.0)
        if self.opened or b.state == 'done':
            return np.zeros(len(self.per_action), dtype=np.float32)
        at, R = self.broke
        way = {1: -R[:, 2], 2: R[:, 0], 3: -R[:, 0], 4: R[:, 1], 5: -R[:, 1], 6: R[:, 2]}[int(self.set['fault'])]
        now_at, _ = self.spoon()
        e, J = self.error(self.env.sim.data, now_at + 0.10 * way, R, near=0.10)
        a = J.T @ np.linalg.solve(J @ J.T + 1e-4 * np.eye(6), e) / self.per_action
        return (a / max(1.0, np.abs(a).max())).astype(np.float32)

    def notes(self):
        return dict(thinks_mm=round(1000 * self.least, 1), held_off=self.held_off)
