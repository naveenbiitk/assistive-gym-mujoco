"""Another posture of the robot's arm for the rest of the pull (card 413).

The sleeve hangs from one point of the robot's hand, so only the hand's place counts (3 numbers) and an arm with 7 joints has 4 movements left. ``Planner.search`` keeps many postures at
once, drags them all along the rest of the script's path, changes each a little by chance on the way, and returns the chain of postures that keeps the links furthest from the person.
Joints only, no cloth and no forces, the person where the robot is told the person is: a real robot can work this out.
"""
import mujoco
import numpy as np


class Arm:
    """The robot's arm by its joints alone, in a copy of the scene."""

    def __init__(self, u, wrong):
        self.u, self.m, m = u, u.sim.model, u.sim.model
        self.d = mujoco.MjData(m)
        self.qadr, self.dof, self.site = u.robot_qadr, u.robot_dofadr, u.ee_site
        j = m.dof_jntid[self.dof]
        has = m.jnt_limited[j].astype(bool)
        self.lo, self.hi = np.where(has, m.jnt_range[j, 0], -np.inf), np.where(has, m.jnt_range[j, 1], np.inf)
        self.wrong = np.broadcast_to(wrong, (3, 3))[0]
        self.J, self.seg = np.zeros((3, m.nv)), np.zeros(6)
        hits = lambda g: bool(m.geom_contype[g] or m.geom_conaffinity[g])                                # noqa: E731
        hand = m.body_weldid[m.site_bodyid[self.site]]
        weld = lambda g: m.body_weldid[m.geom_bodyid[g]]                                                 # noqa: E731
        moves = [g for g in u.robot_geoms if m.geom_contype[g] and self._joints(m.geom_bodyid[g])]
        self.links = [g for g in moves if weld(g) != hand]
        self.hand = [g for g in moves if weld(g) == hand]
        self.person = np.array([g for g in u.human_geoms if hits(g)])
        mine = set(u.robot_geoms) | set(u.human_geoms)
        self.things = np.array([g for g in range(m.ngeom) if g not in mine and hits(g) and m.geom_type[g] != mujoco.mjtGeom.mjGEOM_PLANE], int)
        self.own = self._pairs(moves) if u.robot.self_collision else []
        self.count = 0
        self.see()

    def _joints(self, b):
        """Whether one of the arm's joints moves this body."""
        mine = set(self.m.dof_jntid[self.dof])
        while b:
            if any(j in mine for j in range(self.m.body_jntadr[b], self.m.body_jntadr[b] + self.m.body_jntnum[b])):
                return True
            b = self.m.body_parentid[b]
        return False

    def _pairs(self, moves):
        """Pairs of the robot's own parts that can press each other: not neighbours, and not those that touch already at the start (their shapes overlap)."""
        m, d = self.m, self.u.sim.data
        mask = lambda a, b: (m.geom_contype[a] & m.geom_conaffinity[b]) or (m.geom_contype[b] & m.geom_conaffinity[a])        # noqa: E731
        weld, up = lambda g: m.body_weldid[m.geom_bodyid[g]], lambda b: m.body_weldid[m.body_parentid[b]]        # noqa: E731
        apart = {(int(s) >> 16, int(s) & 0xffff) for s in m.exclude_signature}
        out = []
        for i, a in enumerate(moves):
            for b in moves[i + 1:]:
                x, y = weld(a), weld(b)
                p, q = sorted((int(m.geom_bodyid[a]), int(m.geom_bodyid[b])))
                if x != y and up(x) != y and up(y) != x and mask(a, b) and (p, q) not in apart and (q, p) not in apart and mujoco.mj_geomDistance(m, d, int(a), int(b), 0.01, None) > 0:
                    out.append((int(a), int(b)))
        return out

    def see(self):
        """Takes over where everything is now."""
        d, s = self.d, self.u.sim.data
        d.qpos[:], d.mocap_pos[:], d.mocap_quat[:] = s.qpos, s.mocap_pos, s.mocap_quat

    def set(self, q):
        self.d.qpos[self.qadr] = q
        mujoco.mj_kinematics(self.m, self.d)

    def at(self):
        return self.d.site_xpos[self.site]

    def jac(self):
        mujoco.mj_comPos(self.m, self.d)
        mujoco.mj_jacSite(self.m, self.d, self.J, None, self.site)
        return self.J[:, self.dof]

    def to(self, q, goal, free=None, turns=3):
        """The posture next to ``q`` with the hand at ``goal`` (within 4 mm, else None), after the joint movement ``free`` as far as that leaves the hand where it is."""
        q = q.copy()
        self.set(q)
        for k in range(turns + 1):
            err = goal - self.at()
            if k and np.linalg.norm(err) < 0.004:
                return q
            if k == turns:
                return None
            J = self.jac()
            A = np.linalg.inv(J @ J.T + 1e-4 * np.eye(3))
            dq = J.T @ (A @ err)
            if k == 0 and free is not None:
                dq += free - J.T @ (A @ (J @ free))
            q = np.clip(q + dq, self.lo, self.hi)
            self.set(q)

    def near(self, geoms, others, most):
        """The distance (m, at most ``most``) of each of these geoms from the nearest of the others."""
        m, d, P, R, out = self.m, self.d, self.d.geom_xpos[others], self.m.geom_rbound[others], []
        for g in geoms:
            x = most
            for h in others[((P - d.geom_xpos[g]) ** 2).sum(1) < (R + m.geom_rbound[g] + x) ** 2]:
                x = min(x, mujoco.mj_geomDistance(m, d, int(g), int(h), x, None))
            out.append(x)
        return np.array(out)

    def room(self, most=0.08, hand=0.03, hangs=0.0):
        """For the posture that is set (m): each link from the person; at the end the hand from the person (at most ``hand``), and everything from the furniture and the arm from itself."""
        m, d = self.m, self.d
        self.count += 1
        d.geom_xpos[self.person] += self.wrong
        a, b = self.near(self.links, self.person, most), self.near(self.hand, self.person, hand).min(initial=hand)
        if hangs:                                                       # the sleeve hangs from the hand: the same room for what is this far (m) below it
            d.geom_xpos[self.hand] -= (0, 0, hangs)
            b = min(b, self.near(self.hand, self.person, hand).min(initial=hand))
            d.geom_xpos[self.hand] += (0, 0, hangs)
        d.geom_xpos[self.person] -= self.wrong
        c = self.near(self.links + self.hand, self.things, 0.02).min() if len(self.things) else 0.02
        for g, h in self.own:
            if c <= 0:
                break
            c = min(c, mujoco.mj_geomDistance(m, d, g, h, 0.02, None))
        return np.append(a, (b, c))


def cost(room, want=0.05, least=0.02, near=0.01):
    """What a posture costs: little while every link stays ``want`` away, much closer than ``least``; the hand, the furniture and the arm itself count only close by."""
    a, b, c = room[:-2], room[-2], room[-1]
    return float((np.maximum(0.0, want - a) ** 2).sum() / want ** 2 + 4 * np.maximum(0.0, (least - a) / 0.01).sum() + 40 * (a <= 0).sum()
                 + 2 * max(0.0, (near - b) / near) + 20 * (b <= 0) + 3 * max(0.0, (0.015 - c) / 0.015) + 20 * (c <= 0))


class Planner:
    def __init__(self, arm, seed=0, keep=60, first=500, each=3, stir=0.15, want=0.05, least=0.02, stride=0.5):
        self.arm, self.rng = arm, np.random.default_rng([413, seed])
        self.keep, self.first, self.each, self.stir, self.want, self.least, self.stride = keep, first, each, stir, want, least, stride

    near = 0.01                                                         # m: the hand counts when it is closer than this

    def price(self, q, room=None):
        return cost(self.arm.room() if room is None else room, self.want, self.least, self.near)

    def thin(self, Q, C, n, apart=0.2):
        """The ``n`` cheapest that differ from each other by at least ``apart`` (rad, over all joints)."""
        out = []
        for i in np.argsort(C):
            if len(out) >= n:
                break
            if not out or np.min(np.linalg.norm(Q[out] - Q[i], axis=1)) > apart:
                out.append(int(i))
        return out

    def around(self, q, goal):
        """Postures the arm can reach from ``q`` with the hand held still: a tree of small steps. Returns the postures, how far each is, and from which it was reached."""
        arm, rng, n = self.arm, self.rng, len(q)
        q0 = arm.to(q, goal, turns=8)
        if q0 is None:                                                  # the hand is behind its goal: the hand comes first
            q0 = q.copy()
            arm.set(q0)
            goal = arm.at().copy()
        Q, L, P = [q0], [0.0], [-1]
        arm.set(q0)
        r0 = arm.room()
        low = np.append(np.minimum(self.least, r0[:-2] - 0.001), (min(0.005, r0[-2] - 0.001), min(0.002, r0[-1] - 0.001)))
        for _ in range(self.first):
            aim = np.clip(q0 + rng.normal(0, 1.2, n), arm.lo, arm.hi)
            i = int(np.argmin(np.linalg.norm(np.array(Q) - aim, axis=1)))
            step = aim - Q[i]
            x = arm.to(Q[i], goal, step * min(1.0, 0.25 / np.linalg.norm(step)))
            if x is None or np.linalg.norm(x - Q[i]) < 0.03 or np.linalg.norm(x - Q[i]) > 0.6:
                continue
            if not (arm.room() >= low).all():                           # no link closer than ``least``, or than now
                continue
            Q.append(x), L.append(L[i] + np.linalg.norm(x - Q[i])), P.append(i)
        return np.array(Q), np.array(L), P

    def search(self, q, H, weight=None, anywhere=False, many=1, among=None):
        """``H``: the hand's places along the path (n x 3), the first one where it is now. Returns [(cost, postures before it goes on, postures at H, rooms at H)], best first; shorter than H if the arm does not reach the end."""
        arm, rng, n = self.arm, self.rng, len(q)
        weight = np.ones(len(H)) if weight is None else weight
        if anywhere or among is not None:                               # ``among``: only from these postures, rather one close to ``q``
            T, P = self.anywhere(H[0]) if among is None else among, None
            if not len(T):
                return None
            L = np.zeros(len(T)) if among is None else np.linalg.norm(T - q, axis=1)
        else:
            T, L, P = self.around(q, H[0])
        C = np.array([self.price(x, (arm.set(x), arm.room())[1]) for x in T]) + 0.05 * L
        k = self.thin(T, C, self.keep)
        layers = [(T[k], C[k], k, [0] * len(k))]
        for h, g in zip(H[1:], weight[1:]):
            Q, C = layers[-1][0], layers[-1][1]
            N, D, F, S = [], [], [], []
            for i in range(len(Q)):
                for e in range(self.each):
                    x = arm.to(Q[i], h, None if e == 0 else rng.normal(0, self.stir, n))
                    if x is None:
                        continue
                    far = np.linalg.norm(x - Q[i])
                    if np.abs(x - Q[i]).max() > self.stride:
                        continue
                    r = arm.room()
                    N.append(x), D.append(C[i] + g * self.price(x, r) + 0.05 * far), F.append(i), S.append(r)
            if not N:                                                   # the arm does not reach that far: the chain ends here
                break
            N, D = np.array(N), np.array(D)
            k = self.thin(N, D, self.keep)
            layers.append((N[k], D[k], [F[i] for i in k], [S[i] for i in k]))
        out = []
        for last in range(len(layers[-1][0])):
            i, way, rooms = last, [], []
            for Q, C, F, S in reversed(layers[1:]):
                way.append(Q[i]), rooms.append(S[i])
                i = F[i]
            b, before = layers[0][2][i], []
            if any(b == o[0] for o in out):                             # one chain, the best, for every posture to start from
                continue
            arm.set(T[b])
            rooms.append(arm.room())
            x = b
            while x >= 0:
                before.append(T[x])
                x = P[x] if P else -1
            out.append((b, layers[-1][1][last], np.array(before[::-1]), np.array([T[b]] + way[::-1]), np.array(rooms[::-1])))
            if len(out) == many:
                break
        return [o[1:] for o in out]

    def anywhere(self, goal, tries=1500, most=400):
        """Postures of every kind with the hand at ``goal`` that touch nothing, the best first."""
        arm, out, cost = self.arm, [], []
        lo, hi = np.maximum(arm.lo, -np.pi), np.minimum(arm.hi, np.pi)
        for _ in range(tries):
            x = arm.to(self.rng.uniform(lo, hi), goal, turns=10)
            if x is not None:
                r = arm.room()
                if (r > 0).all():
                    out.append(x), cost.append(self.price(None, r))
        return np.array(out)[np.argsort(cost)[:most]] if out else np.zeros((0, len(lo)))

    def connect(self, q, to, near=0.6, tries=6000, step=0.15, held=False, clear=None):
        """A way for the joints from posture ``q`` to posture ``to`` in the air, before the pull: two trees that grow towards each other (RRT-Connect), the hand never further than ``near`` (m)
        from where it hangs now; no link closer to the person than 3 cm, and the hand and the sleeve that hangs from it not closer than 10 cm, or no closer than now. ``held``: during the pull, the hand stays where it is, and no link comes closer than ``least`` or than now. ``clear``: nothing hangs from the hand, and it keeps this far (m) from the person. The postures on the way, or None."""
        arm, rng = self.arm, self.rng
        hand, hangs = (0.1, 0.12) if clear is None else (clear, 0.0)
        arm.set(q)
        home, now = arm.at().copy(), arm.room(hand=hand, hangs=hangs)
        arm.set(to)
        low = np.minimum(now, arm.room(hand=hand, hangs=hangs)) - 0.005
        low = np.append(np.minimum(self.least if held else 0.03, low[:-2]), (min(0.005 if held else hand, low[-2]), min(0.002, low[-1] + 0.004)))

        def ok(x):
            arm.set(x)
            return np.linalg.norm(arm.at() - home) <= (0.01 if held else near) and bool((arm.room(hand=hand, hangs=hangs) >= low).all())

        def go(T, x, all_the_way):
            Q, P = T
            i = int(np.argmin(np.linalg.norm(np.array(Q) - x, axis=1)))
            while True:
                d = x - Q[i]
                n = np.linalg.norm(d)
                y = x if n <= step else Q[i] + d * step / n
                if held and n > step:                                   # back to where the hand keeps its place; it has to get closer all the same
                    y = arm.to(y, home, turns=4)
                    if y is None or np.linalg.norm(x - y) > n - 0.03:
                        return i, False
                if not ok(y):
                    return i, False
                Q.append(y), P.append(i)
                i = len(Q) - 1
                if n <= step:
                    return i, True
                if not all_the_way:
                    return i, False

        def back(T, i):
            way = []
            while i >= 0:
                way.append(T[0][i])
                i = T[1][i]
            return way
        if not ok(to):
            return None
        A, B, turned, count = ([q], [-1]), ([to], [-1]), False, arm.count
        lo, hi = np.maximum(arm.lo, np.minimum(q, to) - 1.5), np.minimum(arm.hi, np.maximum(q, to) + 1.5)
        i, there = go(A, to, True)
        j = 0
        while not there:
            if arm.count - count > tries:
                return None
            aim = rng.uniform(lo, hi)
            i, _ = go(A, aim, False)
            j, there = go(B, A[0][i], True)
            if not there:
                A, B, turned = B, A, not turned
        if turned:
            A, B, i, j = B, A, j, i
        W = back(A, i)[::-1] + back(B, j)
        for _ in range(200):                                            # shorter: straight pieces where they are free
            if len(W) < 3:
                break
            a, b = sorted(rng.choice(len(W), 2, replace=False))
            n = int(np.ceil(np.linalg.norm(W[b] - W[a]) / step))
            if b - a < 2 or n >= b - a:
                continue
            mid = [W[a] + (W[b] - W[a]) * k / n for k in range(1, n)]
            if held:
                mid = [arm.to(x, home, turns=4) for x in mid]
            if all(x is not None and ok(x) for x in mid):
                W[a + 1:b] = mid
        return np.array(W)

    def relax(self, Q, H, start=None, turns=150, stiff=2.0):
        """A chain a little further from the person and with smaller steps: again and again a stretch of it is moved a little, the hand still in its places, and stays so if that costs less.
        ``start``: the posture the arm is in, from which the chain has to go on."""
        arm, rng, n = self.arm, self.rng, len(Q)
        Q = Q.copy()

        R = []
        for x in Q:
            arm.set(x)
            R.append(arm.room())
        R = np.array(R)
        C = np.array([self.price(None, r) for r in R])

        def pull(V, i, j):                                              # of the steps between i - 1 and j + 1
            W = [V[k] for k in range(max(i - 1, 0), min(j + 2, n))]
            if i == 0 and start is not None:
                W.insert(0, start)
            return stiff * float((np.diff(W, axis=0) ** 2).sum())
        for t in range(turns):
            at, wide = rng.choice(n, p=(C + 0.05) / (C + 0.05).sum()), rng.integers(1, 8)      # mostly where it costs
            i, j = max(0, at - wide), min(n - 1, at + wide)
            size = np.cos(np.pi / 2 * (np.arange(i, j + 1) - at) / (wide + 1))
            if t % 3:
                d = rng.normal(0, 0.15 * rng.random() + 0.02, Q.shape[1])
                V = Q[i:j + 1] + size[:, None] * d
            else:                                                       # or towards the middle between its neighbours
                P = np.concatenate([Q[:1] if start is None else [start], Q, Q[-1:]])
                V = Q[i:j + 1] + 0.7 * size[:, None] * ((P[i:j + 1] + P[i + 2:j + 3]) / 2 - Q[i:j + 1])
            N, S = Q.copy(), []
            for k in range(i, j + 1):
                x = arm.to(V[k - i], H[k])
                if x is None:
                    break
                N[k] = x
                S.append(arm.room())
            if len(S) < j - i + 1:
                continue
            c = np.array([self.price(None, r) for r in S])
            if c.sum() + pull(N, i, j) < C[i:j + 1].sum() + pull(Q, i, j):
                Q, C[i:j + 1], R[i:j + 1] = N, c, S
        return Q, R

    def aside(self, q, along):
        """The hand goes straight to a place where it and the sleeve that hangs from it are 10 cm clear of the person, the rest of the arm follows: (postures, places) on the way, or None.
        ``along``: the direction in which the person's hand points."""
        arm = self.arm
        arm.set(q)
        home, now = arm.at().copy(), arm.room()
        low = np.append(np.minimum(0.03, now[:-2] - 0.005), (min(0.02, now[-2] - 0.005), 0.0))
        out = np.array([along[0], along[1], 0.0]) / max(np.linalg.norm(along[:2]), 1e-6)
        for way in (out, out + (0, 0, 0.7), np.array([0, 0, 1.0]), out + (0, 0, -0.5)):
            way, Q, L, x = way / np.linalg.norm(way), [q], [home], q
            for k in range(1, 13):
                x = arm.to(x, home + 0.03 * k * way, turns=5)
                if x is None or not (arm.room() >= low).all():
                    break
                Q.append(x), L.append(home + 0.03 * k * way)
                if arm.room(hand=0.1, hangs=0.12)[-2] >= 0.1:
                    return Q, L
        return None

    def from_the_end(self, q, H, along, many=3, turns=3):
        """A chain found from its end: at the shoulder there are few postures with room, on the way there many. So it starts there with postures of every kind and drags them back to the start of the pull,
        and on to a place clear of the person. There the arm changes from its posture to the chain's first one in the air. Returns (cost, the postures before the pull, postures at H, rooms at H) or None."""
        first = self.aside(q, along)
        if first is None:
            return None
        Q, L = first
        n = len(L) - 1
        line = np.concatenate([H[::-1], L[1:]])
        for _ in range(turns):                                          # another draw of postures may find a chain that can be reached
            for c, _, way, rooms in self.search(q, line, anywhere=True, many=many) or []:
                if len(way) < len(line):
                    continue
                way, rooms = self.relax(way, line)
                for near in (0.4, 0.7, 0.7):
                    air = self.connect(Q[-1], way[-1], near)
                    if air is not None:
                        return c, np.concatenate([Q[:-1], air, way[::-1][1:n + 1]]), way[::-1][n:], rooms[::-1][n:]
        return None

    def from_the_end_held(self, q, H, many=3, turns=2):
        """The same during the pull: the arm changes its posture with the hand held still."""
        for _ in range(turns):
            for c, _, way, _ in self.search(q, H[::-1], anywhere=True, many=many) or []:
                if len(way) < len(H):
                    continue
                way, rooms = self.relax(way, H[::-1])
                on = self.connect(q, way[-1], held=True, tries=4000)
                if on is not None:
                    return c, on, way[::-1], rooms[::-1]
        return None
