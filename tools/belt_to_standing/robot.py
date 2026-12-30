"""One robot for the whole routine: two UR30 arms on the U-shaped wheeled frame of card 367, one on each side of the chair, brakes on. Each hand ends in a snap hook on a swivel for a handle of the
belt. Round the right one is a coupling: there it carries the wrap gripper, until it has put it back on the stand.

Why this arm: in card 367 one hook pulled up to 285 N, and the arm there was rated for 14 kg. This one is rated for 30 kg, and no hand is told to pull harder than that (when a heavy person drops, the hook can still get more). It also reaches from the stand
behind the chair to the person's front. The place of the frame, of the stand, and which way the hand points at the gripper were found by a search on practice people and are the same for everybody.

What the arms do is put on the joints as torques (``act``): they follow a place (while they carry the gripper), go through joint angles, or pull with a force."""
import mujoco
import numpy as np
from scipy.optimize import least_squares

import person as PP
import shape
import ur30
from assistive_mujoco.envs.human_creation import PREFIX
from place import EVERY, POINT, WIDTH, mat, quat, turn
from ur30 import FAST, HOOK, RATED, TOP, Arm, between, nearest
from wrap import ABOVE, BEHIND, BOOM_UP, REACH

BASE = np.array([0.86, -0.45, 0.49])                                   # the left arm's foot; the right one's x is the other way round
STAND = dict(pos=(-0.46, 0.76, 0.70))
DOWN = np.array([0, 0, -1.0])                                          # the hand looks down on the gripper's coupling, in the gripper's frame
SIDE, HANDLE = ('right', 'left'), (0, 3)
AIM = np.array([0, -0.012, 0.045])                                     # where on a handle's bar the hook is aimed at: above the middle
CLOSE = 0.008                                                          # m, how near the bar has to be for the hook to snap shut
MOST = RATED * 9.81 - 9.81                                             # N: rated load less the hook's own weight
OVER = np.array([[1.4, -2.35, -2.5, 1.15, 0.15, 0.0], [-1.4, -0.8, 2.5, 1.95, -0.1, 0.0]])      # elbows up: where the search for the lifting postures starts, right and left arm, rad
NEAR, KEEP = 0.06, 1500.0                                               # m: closer than this the arm moves its elbow and wrist away from the person; N/m
KP, KD = 400.0, 40.0                                                   # 1/s2, 1/s
STURDY = np.diag([0, 0, 0, 1.5, 1.5, 1.5])                              # kg m2: the light wrist is held as firmly as if it were heavier
FRAME_KG = 120.0


def rods(m, d, names=None):
    """The person's parts (or the parts named) as capsules: points a, b, radii."""
    want = (lambda n, g: n.startswith(PREFIX) and m.geom_contype[g] and 'sole' not in n) if names is None else lambda n, g: n in names
    return shape.rods(m, d, [g for g in range(m.ngeom) if want(m.geom(g).name, g)])


def chair_rods(seat):
    A, B, R = [], [], []
    for z in (0.26, 0.36, 0.46):
        A.append((-0.21, 0.235, seat + z)), B.append((0.21, 0.235, seat + z)), R.append(0.04)
    for x in (-0.21, 0.21):
        A.append((x, 0.215, 0.02)), B.append((x, 0.24, seat + 0.47)), R.append(0.014)
        A.append((x, -0.18, 0.02)), B.append((x, -0.18, seat - 0.04)), R.append(0.014)
    for y in (-0.18, -0.06, 0.06, 0.18):
        A.append((-0.2, y, seat - 0.025)), B.append((0.2, y, seat - 0.025)), R.append(0.03)
    return np.array(A), np.array(B), np.array(R)


def join(*sets):
    return tuple(np.concatenate(x) for x in zip(*sets))


BELL_AT = np.array([-REACH, BEHIND, WIDTH / 2 + ABOVE + BOOM_UP])
FLANGE_R = np.c_[[1.0, 0, 0], np.cross(DOWN, [1.0, 0, 0]), DOWN]       # the flange's turn, seen from the gripper
FLANGE_P = BELL_AT - 0.03 * DOWN


def flange_for(p, q):
    """Where the flange has to be to hold the gripper at a place."""
    R = mat(q)
    return p + R @ FLANGE_P, quat(R @ FLANGE_R)


class Robot:
    flange = 'right_arm/wrist_3'

    def __init__(self, plan, tries=8):
        """Plans both arms' postures for somebody of the size the robot was told: it imagines that they get up by themselves, and follows the handles."""
        self.plan, x, y, z = plan, *BASE
        self.arms = [Arm((-x, y, z)), Arm((x, y, z))]
        self.body_kg = 2 * float(self.arms[0].m.body_subtreemass[1]) + FRAME_KG
        self.columns = (np.array([[-x, y, 0.10], [x, y, 0.10], [-x, y + 0.30, 0.07], [x, y + 0.30, 0.07]]), np.array([[-x, y, z - 0.03], [x, y, z - 0.03], [-x, y - 0.66, 0.07], [x, y - 0.66, 0.07]]), np.array([0.10, 0.10, 0.05, 0.05]))
        self.imagine()
        self.lift = [self.postures(k, tries) for k in range(2)]
        self.wrapped = self.wrap_postures()
        self.most, self.fast, self.force_most = np.zeros((2, 6)), 0.0, 0.0

    # ------------------------------------------------------------- before it starts
    def imagine(self):
        from scene import Scene
        PP.body.ARMS.update(PP.CROSSED)
        seen = {k: self.plan.seen[k] for k in ('gender', 'height', 'thickness', 'seat', 'tuck', 'forward')}
        for lean, quick in ((0.65, 1.1), (0.55, 1.3), (0.75, 1.3), (0.65, 1.6)):
            s = Scene(dict(seen, lean=lean, quick=quick, wait=0.0, strength=(1.5, 1.5), patience=9.0, grip=0.45))
            way, share = [], []

            def watch(s):
                if s.k % (5 * EVERY) == 0:
                    way.append((s.point(0), s.point(3), rods(s.m, s.d)))      # noqa: B023
                    share.append(s.wish.share())                       # noqa: B023
            s.step(5.5, None, watch)
            if min(share[-20:]) > 0.9:                                 # the imagined person really stands
                break
        PP.body.ARMS.update(PP.RAISED)
        share, end = np.array(share), len(share) - 1
        k = [0] + [int(np.argmax(share >= x)) or end for x in (0.15, 0.4, 0.65, 0.9)] + [end]
        chair = chair_rods(seen['seat'])
        self.hands = [np.array([way[i][n] for i in k]) for n in range(2)]
        self.bodies = [join(way[i][2], chair, self.columns) for i in k]
        self.heights = [np.maximum.accumulate(h[:, 2] - h[0, 2]) + np.arange(len(k)) * 1e-6 for h in self.hands]
        self.weight = s.will.weight

    def room(self, arm, *others):
        C = arm.capsules()
        return min(between(C, o).min() for o in others)

    def postures(self, k, tries):
        """Joint angles along the handles' way up: light on the joints, away from the person, not stretched out."""
        arm, way, rng = self.arms[k], self.hands[k], np.random.default_rng(k)
        pull = min(0.25 * self.weight, MOST)

        def cost(q, i, before):
            load = arm.load(q, np.array([0, 0, pull]))
            miss = arm.d.site_xpos[arm.grip] - way[i]
            near = np.minimum(between(arm.capsules(), self.bodies[i]).min(axis=1) - arm.margin, 0)
            comes = arm.d.site_xmat[arm.grip].reshape(3, 3)[:, 2] @ [(1, -1)[k], 0, 0]      # the hook comes from the side, not from below along the thigh
            r = [miss * 60, load * 1.2, near * 50, [3 * max(0.75 - comes, 0)], [max(0.06 - arm.spread(), 0) * 20], np.maximum(np.abs(q[2:3]) - 2.6, 0) * 20]
            if before is not None:
                r.append((q - before) * 0.25)
            return np.concatenate(r)
        lo, hi, mid, start = arm.lo + 0.02, arm.hi - 0.02, len(way) // 2, []
        for n in range(tries):
            s = least_squares(cost, OVER[k] + rng.normal(size=6) * 0.15 * n, args=(mid, None), bounds=(lo, hi), max_nfev=30)
            start.append((s.cost, s.x))
        start.sort(key=lambda x: x[0])
        best = None
        for c, q in start[:3]:
            keep = {mid: (q, 2 * c)}
            for order in (range(mid + 1, len(way)), range(mid - 1, -1, -1)):
                a = q
                for i in order:
                    s = least_squares(cost, a, args=(i, a), bounds=(lo, hi), max_nfev=20)
                    a = s.x
                    keep[i] = (a, 2 * s.cost)
            total = sum(v[1] for v in keep.values())
            if best is None or total < best[0]:
                best = total, np.array([keep[i][0] for i in range(len(way))])
        return best[1]

    def wrap_postures(self):
        """The right arm's posture half way in behind the back: elbow and shoulder so that the rest of the way can be followed from there without a jump."""
        arm, pl, best = self.arms[0], self.plan, None
        p0, R0 = np.array(STAND['pos'], float), np.array(((1, 0, 0), (0, 0, 1), (0, -1, 0)), float).T
        high = pl.over_there(p0)
        W = [(p0 + R0 @ [0, h, 0], quat(R0)) for h in (0, 0.1, 0.2)] + [(high, turn(0.5 * np.pi / 2)), (0.5 * high + 0.5 * pl.at(0, -pl.far)[0], turn(0.3))] + [pl.at(0, x)[:2] for x in np.linspace(-pl.far, 0, 6)] + [pl.at(u)[:2] for u in np.linspace(0.15, 1, 7)]
        T, mid = [flange_for(*w) for w in W], 8
        O = self.bodies[0]
        for pan in (0, np.pi):
            for lift, elbow in ((-1.0, 1.6), (-2.2, -1.6), (-0.4, 2.2), (-2.7, -2.2)):
                for w1 in (-1, 1.0):
                    for w2 in (1.5, -1.5):
                        q, e = arm.solve(np.array([pan, lift, elbow, w1, w2, 0.0]), *T[mid], 80)
                        if e > 1e-3:
                            continue
                        Q = {mid: (q + np.pi) % (2 * np.pi) - np.pi}
                        for order in (range(mid + 1, len(T)), range(mid - 1, -1, -1)):
                            a = Q[mid]
                            for k in order:
                                b, e = arm.solve(a, *T[k], 60)
                                if e > 1e-3 or np.abs(b - a).max() > 1.6:
                                    break
                                Q[k] = a = b
                        if len(Q) < len(T):
                            continue
                        gap, free = 1.0, 1.0
                        for k in range(len(T)):
                            arm.set(Q[k])
                            gap, free = min(gap, self.room(arm, O, self.columns)), min(free, arm.spread())
                        v = min(gap, 0.05) + min(free, 0.12)
                        if best is None or v > best[0]:
                            best = v, gap, free, Q[0]
        self.reaches = best is not None
        if best is None:
            return self.lift[0][0]
        self.wrap_room, self.wrap_free = best[1:3]
        return best[3]

    def path(self, k, a, b, obstacles, seed=0, room=0.03, most=6000):
        """Joint angles from ``a`` to ``b`` that keep clear of everything: straight if it can, else two trees that grow towards each other (RRT-Connect), then cut short."""
        arm = self.arms[k]
        b = a + (b - a + np.pi) % (2 * np.pi) - np.pi                  # the short way round
        for i in range(6):
            if not arm.lo[i] + 0.05 < b[i] < arm.hi[i] - 0.05:
                b[i] -= np.sign(b[i]) * 2 * np.pi
        looks = [0]

        def gap(q):
            looks[0] += 1
            arm.set(q)
            return min(float((between(arm.capsules(), o).min(axis=1) - np.minimum(arm.margin, room)).min()) for o in obstacles) if arm.d.site_xpos[arm.flange][2] > 0.15 else -1.0
        ends = min(gap(a), gap(b), 0.0)                                # where it starts or ends nearer than that, it may stay so near

        def free(p, q):
            n = max(int(np.ceil(np.abs(q - p).max() / 0.08)), 1)
            return all(gap(p + (q - p) * u) >= ends - 1e-6 for u in np.linspace(0, 1, n + 1)[1:])
        if free(a, b):
            return [a, b], ends + room
        rng = np.random.default_rng(seed)
        lo, hi = np.minimum(a, b) - [1.0, 1.0, 1.2, 1.5, 1.5, 0.5], np.maximum(a, b) + [1.0, 1.0, 1.2, 1.5, 1.5, 0.5]
        lo, hi = np.maximum(lo, arm.lo + 0.05), np.minimum(hi, arm.hi - 0.05)
        T = [([a], [-1]), ([b], [-1])]

        def grow(tree, to, step=0.35):
            """One step towards ``to`` from the nearest knot; the new knot, or None."""
            Q, up = tree
            d = np.abs(np.array(Q) - to).max(axis=1)
            i = int(d.argmin())
            q = Q[i] + (to - Q[i]) * min(1.0, step / max(d[i], 1e-9))
            if not free(Q[i], q):
                return None
            Q.append(q)
            up.append(i)
            return q
        way = None
        while way is None and looks[0] < most:
            to = rng.uniform(lo, hi) if rng.random() < 0.85 else T[1][0][0]
            q = grow(T[0], to)
            if q is not None:
                while True:
                    r = grow(T[1], q)
                    if r is None:
                        break
                    if np.abs(r - q).max() < 1e-9:
                        parts = []
                        for Q, up in T:
                            i, line = len(Q) - 1, []
                            while i >= 0:
                                line.append(Q[i])
                                i = up[i]
                            parts.append(line)
                        way = parts[0][::-1] + parts[1][1:]
                        if way[0] is not a and np.abs(way[0] - a).max() > 1e-9:
                            way = way[::-1]
                        break
            T = T[::-1]
        if way is None:
            return [a, b], -1.0
        for _ in range(60):                                            # cut corners
            if len(way) < 3:
                break
            i, j = sorted(rng.integers(0, len(way), 2))
            if j - i > 1 and free(way[i], way[j]):
                way = way[:i + 1] + way[j:]
        return way, ends + room

    # ------------------------------------------------------------- in the scene
    def add(self, place, s):
        """Frame and arms into the scene, and the hooks that can close on the two side handles."""
        G = mujoco.mjtGeom
        steel, kw = [0.86, 0.87, 0.89, 1], dict(contype=16, conaffinity=1)
        f = s.worldbody.add_body(name='frame')
        x, y, z = BASE
        for side in (-1, 1):
            f.add_geom(type=G.mjGEOM_BOX, size=[0.055, 0.50, 0.03], pos=[side * x, y - 0.18, 0.07], rgba=steel, **kw)
            f.add_geom(type=G.mjGEOM_BOX, size=[0.10, 0.10, (z - 0.10) / 2], pos=[side * x, y, 0.10 + (z - 0.10) / 2], rgba=[0.25, 0.42, 0.55, 1], **kw)
            for dy in (0.30, -0.64):
                f.add_geom(type=G.mjGEOM_CYLINDER, size=[0.04, 0.02, 0], pos=[side * x, y + dy, 0.04], quat=[0.7071, 0, 0.7071, 0], rgba=[0.15, 0.15, 0.16, 1], contype=0, conaffinity=0)
        f.add_geom(type=G.mjGEOM_BOX, size=[x, 0.045, 0.03], pos=[0, y - 0.66, 0.07], rgba=steel, **kw)
        for name, side in zip(SIDE, (-1, 1)):
            s.attach(ur30.spec(), prefix=name + '_arm/', frame=s.worldbody.add_frame(pos=[side * x, y, z]))
        for name, n in zip(SIDE, HANDLE):
            s.add_equality(name='hooked_' + name, type=mujoco.mjtEq.mjEQ_CONNECT, objtype=mujoco.mjtObj.mjOBJ_BODY, name1=name + '_arm/wrist_3', name2='handle%d' % n, active=False)
        for part in ('wrist_3', 'wrist_2', 'wrist_1'):
            s.add_exclude(bodyname1='right_arm/' + part, bodyname2='grip')

    def bind(self, s):
        """Finds itself in the scene. The right hand has the wrap gripper, above the belt; the left arm is folded away."""
        m, self.s = s.m, s
        self.q = np.array([[m.jnt_qposadr[m.joint('%s_arm/%s' % (k, j)).id] for j in ur30.JOINTS] for k in SIDE])
        self.v = np.array([[m.jnt_dofadr[m.joint('%s_arm/%s' % (k, j)).id] for j in ur30.JOINTS] for k in SIDE])
        self.eq = np.array([m.equality('hooked_' + k).id for k in SIDE])
        self.site = np.array([m.site(k + '_arm/grip').id for k in SIDE])
        m.eq_solref[self.eq] = [0.01, 1]
        m.eq_data[s.carry, :11] = [*BELL_AT, 0, 0, 0.03, *quat(FLANGE_R.T), 1]
        self.stiff, self.mode, self.aim, self.hooked = 1.0, ['carry', 'joints'], [None, None], [False, False]
        self.park = self.parked(1)
        q0, _ = self.arms[0].solve(self.wrapped, *flange_for(*s.want), 200)
        s.d.qpos[self.q[0]], s.d.qpos[self.q[1]] = q0, self.park
        self.want, self.next, self.track = [q0.copy(), self.park.copy()], [q0.copy(), self.park.copy()], None
        self.kg = float(sum(m.body_mass[s.grip_bodies]))
        self.watch_person()

    def watch_person(self):
        m = self.s.m
        self.person = shape.Person(m, [g for g in range(m.ngeom) if m.geom(g).name.startswith(PREFIX) and m.geom_contype[g] and not m.geom(g).name.endswith(('sole', 'foot', 'shin'))])
        self.careful, self.shy, self.seen, self.off = True, np.zeros((2, 6)), [], np.array([self.plan.off[k] for k in 'xyz'])

    def away(self, a):
        """Joint torques that move the arm away from where the camera sees the person, 0.1 s late and up to 1 cm wrong on each axis."""
        x, y, r = self.seen[max(len(self.seen) - 11, 0)]
        gap, at, to = nearest(a.capsules(), (x + self.off, y + self.off, r))
        tau, J = np.zeros(6), np.zeros((3, 6))
        for i in np.flatnonzero((gap < NEAR) & (a.margin > 0.05)):
            mujoco.mj_jac(a.m, a.d, J, None, at[i], a.m.geom_bodyid[a.rods[i]])
            tau += J.T @ to[i] * min(KEEP * (NEAR - gap[i]), 80.0)
        return tau

    def parked(self, k):
        """Out of the way of the gripper: the hook half a metre beside the handle."""
        arm, side = self.arms[k], (-1, 1)[k]
        to = self.hands[k][0] + [side * 0.45, -0.20, 0.10]
        q = self.lift[k][0]
        for u in np.linspace(0.1, 1, 10):
            p = self.hands[k][0] + u * (to - self.hands[k][0])
            q = least_squares(lambda x: np.r_[(arm.at(x) - p) * 60, (x - q) * 0.3, np.minimum(between(arm.capsules(), self.bodies[0]).min(axis=1) - 0.08, 0) * 25], q, bounds=(arm.lo + 0.02, arm.hi - 0.02), max_nfev=30).x      # noqa: B023
        return q

    def tips(self):
        """Where the hooks are and how fast they move, from the joints' angles and speeds; right, left."""
        d, p, v = self.s.d, [], []
        for k in range(2):
            a, J = self.arms[k], np.zeros((3, 6))
            p.append(a.at(d.qpos[self.q[k]]))
            mujoco.mj_jacSite(a.m, a.d, J, None, a.grip)
            v.append(J @ d.qvel[self.v[k]])
        return np.array(p), np.array(v)

    def soften(self, share):
        """How stiffly the right arm keeps its place: 1 as usual, less while the belt is pulled tight, so that the gripper follows the person instead of pressing."""
        self.stiff = share

    def act(self, s):
        """Joint torques of both arms."""
        d, tick = s.d, s.k % EVERY == 0
        if tick:
            self.seen = self.seen[-11:] + [self.person(d)]
        for k in range(2):
            a, q, v = self.arms[k], d.qpos[self.q[k]], d.qvel[self.v[k]]
            if tick:
                self.want[k] = self.next[k]
                if self.mode[k] == 'carry':
                    self.next[k], _ = a.solve(self.want[k], *flange_for(*s.want), 6)
                elif self.mode[k] == 'joints' and self.aim[k] is not None:
                    self.next[k] = self.aim[k]
            a.d.qpos[:], a.d.qvel[:] = q, v
            mujoco.mj_forward(a.m, a.d)
            M = np.zeros((6, 6))
            mujoco.mj_fullM(a.m, a.d, M)
            tau = a.d.qfrc_bias - a.d.qfrc_passive
            if self.mode[k] in ('carry', 'joints'):
                goes = (self.next[k] - self.want[k]) / 0.01
                now = self.want[k] + (self.next[k] - self.want[k]) * (s.k % EVERY + 1) / EVERY
                tau = tau + (M + STURDY) @ (self.stiff * KP * (now - q) + KD * (goes - v))
                if self.mode[k] == 'carry':                            # it knows the weight in its hand
                    J, kg, more = np.zeros((3, 6)), self.kg, s.load * s.belt_kg
                    at = (d.subtree_com[s.gripper] * kg + more * d.xpos[s.gripper]) / (kg + more)
                    kg += more
                    mujoco.mj_jac(a.m, a.d, J, None, at, a.m.body('wrist_3').id)
                    tau = tau + J.T @ [0, 0, 9.81 * kg]
            else:
                J = np.zeros((3, 6))
                mujoco.mj_jacSite(a.m, a.d, J, None, a.grip)
                Mi = np.linalg.inv(M)
                L = np.linalg.inv(J @ Mi @ J.T + 2e-3 * np.eye(3))      # a little soft, so that a stretched arm stays calm
                x = a.d.site_xpos[a.grip]
                if self.mode[k] == 'reach':
                    f = L @ (400 * (self.aim[k] - x) - 40 * (J @ v))
                else:
                    f = s.pull[HANDLE[k]]
                    size = np.linalg.norm(f)
                    f = f * min(1.0, MOST / max(size, 1e-9))
                    self.force_most = max(self.force_most, float(np.linalg.norm(f)))
                up = np.clip(x[2] - self.hands[k][0, 2], 0, self.heights[k][-1])
                want = np.array([np.interp(up, self.heights[k], self.lift[k][:, j]) for j in range(6)]) + self.turns[k]
                N = np.eye(6) - J.T @ (L @ J @ Mi)
                if tick:
                    self.shy[k] = self.away(a) if self.careful else np.zeros(6)
                tau = tau + J.T @ f + np.clip(N @ (M @ (50 * np.clip(want - q, -0.3, 0.3) - 14 * v) + self.shy[k]), -0.3 * TOP, 0.3 * TOP)
            tau -= 60 * np.sign(v) * np.maximum(np.abs(v) - 0.9 * FAST, 0)
            tau = np.clip(tau, -TOP, TOP)
            self.most[k] = np.maximum(self.most[k], np.abs(tau) / TOP)
            self.fast = max(self.fast, float((np.abs(v) / FAST).max()))
            d.qfrc_applied[self.v[k]] = tau

    # ------------------------------------------------------------- from the gripper to the handles
    def through(self, routine, ways, speed=0.8):
        """Both arms go through their joint angles, softly, together; ``speed``: rad/s of the fastest joint."""
        s = self.s
        T = max(max(sum(np.abs(np.diff(w, axis=0)).max(axis=1)) for w in ways) / speed * 1.5, 0.5)
        n = int(T / 0.01)
        L = []
        for w in ways:
            w = np.array(w)
            c = np.r_[0, np.cumsum(np.abs(np.diff(w, axis=0)).max(axis=1))]
            L.append((w, c / max(c[-1], 1e-9)))
        for i in range(n):
            u = (i + 1) / n
            u = u * u * (3 - 2 * u)
            for k, (w, c) in enumerate(L):
                self.aim[k] = np.array([np.interp(u, c, w[:, j]) for j in range(6)]) if c[-1] else w[0]
            s.step(0.01, watch=routine.watch)

    def take_handles(self, routine):
        """The right hand lets the gripper go and moves round to the front; both hooks go to where the robot sees the side handles and snap shut on touch. With checks: a hook that did not close
        feels its way round the place."""
        s, pl = self.s, self.plan
        body = join(rods(s.m, s.d), chair_rods(s.who['seat']))
        stand = (np.array([[s.p0[0] - 0.6, s.p0[1], s.p0[2] - 0.02]]), np.array([[s.p0[0] + 0.6, s.p0[1], s.p0[2] - 0.02]]), np.array([0.07]))
        self.mode, starts, self.turns = ['joints', 'joints'], [], []
        seen = lambda k: s.point(HANDLE[k]) + s.d.xmat[s.handle[HANDLE[k]]].reshape(3, 3) @ (AIM - POINT) + pl.handles[k]      # noqa: E731
        for k in range(2):                                             # a posture with the hook beside the handle
            arm, q, p = self.arms[k], self.lift[k][0], seen(k)
            for u in np.linspace(0.2, 1, 5):
                at = p + u * np.array([(-1, 1)[k] * 0.14, 0.0, 0.03])
                q = least_squares(lambda x: np.r_[(arm.at(x) - at) * 60, (x - q) * 0.3], q, bounds=(arm.lo + 0.02, arm.hi - 0.02), max_nfev=30).x      # noqa: B023
            starts.append(q)
        up = self.arms[0].solve(s.d.qpos[self.q[0]].copy(), s.d.site_xpos[s.m.site('right_arm/flange').id] + [0, 0, 0.20], quat(s.d.site_xmat[s.m.site('right_arm/flange').id].reshape(3, 3)), 100)[0]
        here = [s.d.qpos[self.q[k]].copy() for k in range(2)]
        self.next, self.want = [h.copy() for h in here], [h.copy() for h in here]
        self.through(routine, [[here[0], up], [here[1]]])
        ways = []
        self.path_room = 1.0
        for k, a in enumerate((up, here[1])):
            w, room = self.path(k, a, starts[k], (body, stand, self.columns), seed=k)
            self.path_room = min(self.path_room, room)
            ways.append(w)
            self.turns.append(np.round((w[-1] - self.lift[k][0]) / (2 * np.pi)) * 2 * np.pi)
        self.through(routine, ways)
        go = self.tips()[0]
        self.mode, self.aim = ['reach', 'reach'], [go[0].copy(), go[1].copy()]
        ring = [np.zeros(3)] + [r * np.array([np.cos(a), np.sin(a), 0]) for r in (0.007, 0.013) for a in np.linspace(0, 2 * np.pi, 9)[:-1]]
        spot, waited = [0, 0], [0.0, 0.0]
        for _ in range(int(14.0 / 0.01)):
            for k in range(2):
                if self.hooked[k]:
                    self.aim[k] = self.tips()[0][k] * 0.2 + self.aim[k] * 0.8
                    continue
                p = seen(k) + ring[spot[k]]
                step = p - self.aim[k]
                far = np.linalg.norm(step)
                self.aim[k] = self.aim[k] + step * min(1, (0.10 if far > 0.03 else 0.03) * 0.01 / max(far, 1e-9))
                waited[k] += 0.01 if far < 0.002 else 0.0
                if waited[k] > 0.4 and routine.checks and spot[k] < len(ring) - 1:
                    spot[k], waited[k] = spot[k] + 1, 0.0
                self.snap(k)
            s.step(0.01, watch=routine.watch)
            if all(self.hooked):
                break
        routine.log['hook_tries'] = max(spot) + 1
        if not all(self.hooked):
            return False
        for u in np.linspace(0, 1, 30):                                # the hook slides to the top of the handle's bar
            for k in range(2):
                s.m.eq_data[self.eq[k], 3:6] = self.caught[k] + (POINT - self.caught[k]) * u
            s.pull[list(HANDLE)] = [0, 0, 5.0 * u]
            self.mode = ['pull', 'pull']
            s.step(0.01, watch=routine.watch)
        return True

    def snap(self, k):
        """The hook closes when the handle's bar is within reach of its gate."""
        s, h = self.s, self.s.handle[HANDLE[k]]
        x = s.d.xmat[h].reshape(3, 3).T @ (s.d.site_xpos[self.site[k]] - s.d.xpos[h])
        on = np.array([0, np.clip(x[1], POINT[1], -POINT[1]), POINT[2]])
        if np.linalg.norm(x - on) < CLOSE:
            self.caught = getattr(self, 'caught', {})
            self.caught[k] = on
            s.m.eq_data[self.eq[k], :6] = [0, 0, HOOK, *on]
            s.d.eq_active[self.eq[k]] = True
            self.hooked[k] = True
            self.aim[k] = s.d.site_xpos[self.site[k]].copy()

    # ------------------------------------------------------------- looking
    def pulling(self):
        """What the hooks really pull with, N: right and left, x, y, z."""
        d = self.s.d
        f = np.array([d.efc_force[:d.nefc][(d.efc_type[:d.nefc] == 0) & (d.efc_id[:d.nefc] == e)] for e in self.eq])
        return f if f.shape == (2, 3) else np.zeros((2, 3))

    def steady(self):
        """How far inside its wheels the weight of frame and arms stays while it pulls, m (below 0 it would tip)."""
        x, y, z = BASE
        F, P = -self.pulling(), self.tips()[0]
        W = 9.81 * self.body_kg
        down = W - F[:, 2].sum()
        px = (P[:, 0] * -F[:, 2] + F[:, 0] * P[:, 2]).sum() / down
        py = (W * (y - 0.17) + (P[:, 1] * -F[:, 2] + F[:, 1] * P[:, 2]).sum()) / down
        return float(min(x - abs(px), y + 0.30 - py, py - (y - 0.64)))
