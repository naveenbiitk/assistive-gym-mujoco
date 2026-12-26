"""Two KUKA LBR iiwa 14 arms beside the bed take the place of the ideal hands (card #362).

Same washing, same hook, same cuff as with the ideal hands of ``hands.py``. What changes: the hook and the cuff sit on the flanges of two real arms, which have their real reach, joint
ranges, joint speeds and motor torques, stand on the floor, and must not press on the person with any of their links. Why this arm: holding a limp arm up takes 40 to 60 N
at the hand, more than a Franka Panda (3 kg) or a Sawyer (4 kg) may carry; this one carries 14 kg, reaches 0.82 m, feels the load in every joint, and there is a version
of it for medical use.
"""
import math

import mujoco
import numpy as np

import arm
import hands
import hook
from hands import TICK, ease
from hook import LOSS
from scene import BED, EDGE, ROUND, SETTLE, cross

STIFF = np.array([4000, 4000, 3000, 3000, 2000, 1000, 1000.0])         # Nm/rad: the joints' position control
INERTIA = np.array([4.0, 4.0, 1.5, 1.5, 0.3, 0.15, 0.05])              # kg m2, roughly what each joint moves
ROTOR = 0.05                                                           # kg m2
CAREFUL = 0.8                                                          # of the joints' top speeds
PAYLOAD = 1.2                                                          # kg: the hook, force sensor and mount; and the cuff's
WASH = dict(base=(-0.879, 0.478, 1.026), long=0.075, approach=0.080, clock=1.392, turns=1, rest=(0, -0.73, 0, -1.5, 0, 0.7, 0),
            start=(1.85, -1.50, 0.53, 1.35, -0.23, -1.85, -1.15), home=(1.0, -1.63, 0.5, 1.1, -0.2, -1.8, -1.6))
WIDE = dict(base=(-1.066, 0.307, 1.071), long=0.18, start=(2.05, -1.48, 0.55, 1.2, -0.1, -1.8, -1.5), home=(1.0, -1.63, 0.5, 1.1, -0.2, -1.8, -1.6))           # beside a very broad person its stand is wheeled further out
HOLD = dict(base=(-0.712, 0.775, 0.664), long=(0.22, 0.16), down=(-0.196, -0.970, -1.0), rest=(0, 0.20, 0, -1.5, 0, 0.7, 0),
            home=(-0.315, 0.712, -0.201, -1.002, -0.108, 0.392, 0.0))          # long: of the stem between flange and hand, and beside a very broad person
UPRIGHT = np.array([[0, 0, 1], [1, 0, 0], [0, 1.0, 0]])                # the hook on the flange: its y (towards the limb) is the flange's z


class Robot:
    """One arm on its pedestal: turns the place that its tool should have into joint angles, 100 times a second, and lets the joints' motors follow."""

    def __init__(self, name, base, long, turn, rest, spin=False):
        self.name, self.base, self.long, self.turn, self.spin = name, np.array(base), long, np.asarray(turn), spin
        yaw = math.atan2(0.30 - base[1], -0.45 - base[0])
        self.B = np.array([[math.cos(yaw), -math.sin(yaw), 0], [math.sin(yaw), math.cos(yaw), 0], [0, 0, 1]])
        self.rest, self.thick = np.array(rest, float), STEM if spin else arm.THICK
        along = np.arange(0.03, long - 0.05, 0.02) if spin else np.arange(0.03, long - 0.03, 0.04)
        self.k, self.stem = arm.Kinematics(long, turn, along, self.thick), len(along) if spin else 0

    def build(self, s):
        x, y, z = self.base
        s.worldbody.add_geom(name=self.name + '_stand', type=mujoco.mjtGeom.mjGEOM_CYLINDER, pos=[x, y, z / 2], size=[STAND, z / 2, 0], rgba=[0.75, 0.77, 0.80, 1], contype=8, conaffinity=1 | 8)
        f = s.worldbody.add_frame(pos=self.base, quat=hands.quat(self.B))
        child = arm.load()
        child.option.integrator = s.option.integrator
        for b in child.bodies:
            b.gravcomp = 1.0                                           # its own controller carries its own weight
        for g in child.geoms:
            if g.type != mujoco.mjtGeom.mjGEOM_MESH:
                g.contype, g.conaffinity = 8, 1 | 8                    # its links touch the person, the bed, the other robot
                g.rgba = [0, 0, 0, 0]
        for i in range(7):
            j = child.joint('joint%d' % (i + 1))
            j.armature = ROTOR
            a = child.add_actuator(name='joint%d' % (i + 1), trntype=mujoco.mjtTrn.mjTRN_JOINT, target=j.name)
            kv = 2 * math.sqrt(STIFF[i] * INERTIA[i])
            a.gaintype, a.biastype = mujoco.mjtGain.mjGAIN_FIXED, mujoco.mjtBias.mjBIAS_AFFINE
            a.gainprm[0], a.biasprm[1], a.biasprm[2] = STIFF[i], -STIFF[i], -kv
            a.forcelimited, a.forcerange = True, [-arm.TORQUE[i], arm.TORQUE[i]]
        s.attach(child, prefix=self.name + '/', frame=f)
        q = hands.quat(self.turn)
        t = s.body(self.name + '/link7').add_body(name=self.name + '_flange', pos=[0, 0, arm.FLANGE + self.long], quat=q, gravcomp=1.0)
        t.add_geom(type=mujoco.mjtGeom.mjGEOM_CYLINDER, fromto=[*(self.turn.T @ [0, 0, -self.long]), *(self.turn.T @ [0, 0, -0.01])], size=[self.thick, 0, 0], mass=PAYLOAD, contype=0, conaffinity=0,
                   rgba=[0.25, 0.27, 0.30, 1])
        if self.long > 0.095:                                          # its handle touches things like the arm's links do
            t.add_geom(name=self.name + '_handle', type=mujoco.mjtGeom.mjGEOM_CAPSULE, fromto=[*(self.turn.T @ [0, 0, 0.04 - self.long]), *(self.turn.T @ [0, 0, -0.08 if self.spin else -0.05])], size=[self.thick, 0, 0], mass=0,
                       contype=0 if self.spin else 8, conaffinity=2 | 4 | 8 if self.spin else 1 | 8, rgba=[0, 0, 0, 0])                                            # the stem of the cuff touches only the other robot and the hook: see RESULTS.md
        return t

    def bind(self, m):
        j = [m.joint('%s/joint%d' % (self.name, i + 1)) for i in range(7)]
        self.adr, self.dof = np.array([x.qposadr[0] for x in j]), np.array([x.dofadr[0] for x in j])
        self.act = np.array([m.actuator('%s/joint%d' % (self.name, i + 1)).id for i in range(7)])
        self.kv = -m.actuator_biasprm[self.act, 2]
        self.links = [g for g in range(m.ngeom) if m.geom(g).name == '' and m.body(m.geom_bodyid[g]).name.startswith(self.name + '/') and m.geom_contype[g] or m.geom(g).name in (self.name + '_handle', self.name + '_stand')]
        self.q0 = self.q1 = self.last = None
        self.load, self.tick, self.tried, self.off = np.zeros(6), 0, np.zeros(7), 0.0

    def inside(self, x, R):
        return self.B.T @ (x - self.base), self.B.T @ R

    def step(self, q, x, R, dt, n=1, limit=arm.LIMIT, still=False):
        for _ in range(n):
            q, e, w = self.k.move(q, *self.inside(x, R), self.rest, self.spin, most=arm.FASTEST * CAREFUL * dt / n, share=0.0 if still else min(1.0, dt / n / DRIFT), limit=limit)
        return q, e, w

    plan, clock = None, 0.0                                            # (times, postures) that it thought of before, and the time since the start of that way

    def put(self, d, q):
        d.qpos[self.adr] = q
        self.q0 = self.q1 = np.array(q)

    strong = False
    near, stuck, waits, shy = None, 0, 0, -99                                              # how much room a posture has; how often it had to stand still for want of room
    halt, shown, rate = False, 0.0, 1.0                                # it waits where it is on its way; and how fast it goes, compared with the plan

    def lead(self, d, x, R, dt):
        """Called at every physics step with where the tool should be now."""
        if self.tick % TICK == 0:
            self.q0 = self.q1
            if self.plan is None:
                self.q1, self.off, _ = self.step(self.q1, x, R, TICK * dt, still=self.last is not None and np.abs(self.last - x).max() < 1e-7)
            else:
                self.clock += TICK * dt * self.rate
                self.shown = self.shown if self.halt else self.clock
                rest = np.array([np.interp(self.shown, self.plan[0], self.plan[1][:, i]) for i in range(7)])
                now, most, goal = self.near(self.q0), arm.FASTEST * CAREFUL * TICK * dt, None
                if self.spin:                                          # a round cuff may point where the thought-out posture points it
                    R = self.B @ self.k.fk(rest)[1]
                if self.shy > -50:                                     # after it had to go back it does not dart forward again
                    a, goal = self.B @ self.k.fk(self.q0)[0] + self.base, x
                    x = a + (x - a) * min(1.0, CALM / max(1e-9, float(np.linalg.norm(x - a))))
                ways = [lambda: self.k.move(self.q0, *self.inside(x, R), rest, self.spin, most=most, share=0.3, pull=1.0)[:2],           # its spare joint keeps to the posture that it thought of;
                        lambda: self.k.move(self.q0, *self.inside(x, R), rest, self.spin, most=most, share=0.0)[:2],                                # if a link would come too near, only the tool goes on;
                        lambda: (self.q0 + BACKWARD * (rest - self.q0) * min(1.0, float(np.min(most / np.maximum(np.abs(rest - self.q0), 1e-9)))), self.off)]    # or it goes back to that posture, if the sponge does not press hard already
                for go in ways[:2] if self.strong else ways:
                    self.q1, self.off = go()
                    room = self.near(self.q1)
                    if room > NEAREST + (SHY if self.shy > 0 and go is not ways[-1] else 0.0) or room >= now + 1e-5:
                        self.stuck, self.shy = 0, 30 if go is ways[2] else self.shy - 1                                                        # once it had to go back it waits for a little more room, or a trembling arm shakes it too
                        break
                else:                                                  # and if that is too near as well, it stops where it is
                    self.q1, self.stuck = self.q0, self.stuck + 1
                    self.waits += 1
                if goal is not None:
                    self.off = float(np.linalg.norm(self.B @ self.k.fk(self.q1)[0] + self.base - goal))
            self.last = np.array(x)
        self.drive(d, dt)

    def lead_joints(self, d, q, dt):
        if self.tick % TICK == 0:
            self.q0, self.q1 = self.q1, np.array(q)
        self.drive(d, dt)

    def drive(self, d, dt):
        u = (self.tick % TICK + 1) / TICK
        q, v = self.q0 + u * (self.q1 - self.q0), (self.q1 - self.q0) / (TICK * dt)
        if self.tick % TICK == 0:                                      # it feels the load at its flange (torque sensors in all joints) and holds against it
            self.k.fk(d.qpos[self.adr])
            mujoco.mj_jac(self.k.m, self.k.d, self.k.jp, self.k.jr, self.k.d.xpos[self.k.tool], self.k.tool)
            self.torque = self.k.jp.T @ (self.B.T @ self.load[:3])
        d.ctrl[self.act] = q + (self.kv * v + self.torque) / STIFF
        self.tried = np.maximum(self.tried, np.abs(d.actuator_force[self.act]) / arm.TORQUE)
        self.tick += 1


# ------------------------------------------------------------- thinking the way through before moving
SEEDS = [np.array([a, b, 0, c, 0, d, 0.0]) for a in (0, 1.2, -1.2) for b, c, d in ((0.8, -1.6, 0.8), (0.3, -1.9, 1.0), (-0.6, 1.6, -0.8))]
TRIES = 10
LONG, SHORT = (0.42, 0.25), hook.LATE                                  # m from the shoulder: from here on the hook leans, and fully
OPTIONS = [(0.0, 0.35, LONG), (0.0, 0.15, SHORT), (0.0, 0.35, SHORT), (0.3, 0.50, LONG), (0.3, 0.35, SHORT)]
OPTIONS += [(side, lean, where) for side in (0.0, 0.2, 0.3, 0.4, 0.6, -0.2, -0.4) for lean, where in ((0.35, LONG), (0.35, SHORT), (0.15, SHORT), (0.50, LONG), (0.50, SHORT))]
#                                                                      to find room, the whole washing can be turned about the arm (rad), and the hook can lean away from the shoulder (rad)
MIXES = 16                                                             # so many changes of single lines it thinks through
FIRST, MOST = 5, 14                                                              # it always thinks through the first ones, and then those that reach most of the skin, so many in all
UNSURE = 9.0                                                           # it does not start with a plan worse than this
GIVES = 1 / hands.GENTLE + 0.0035                                      # m/N: where it presses, the soft mount gives way, and the sponge
PATIENCE = 12                                                          # hundredths of a second that it waits for room, as a trembling arm may give it a moment later
NEAREST = 0.005                                                        # m: it makes no move that brings a link nearer than this to the person, the bed or the other robot
DRIFT = 0.133                                                          # s: the spare joint moves to its best posture this slowly, in thought and in fact
TOUCH = 0.005                                                          # m: nearer than this counts as a contact
BACKWARD, SHY, CALM = 0.15, 0.004, 0.002                               # share of the way back to the thought-out posture in 10 ms; m; m in 10 ms
STEM = 0.012                                                           # m, the radius of the steel stem between the holding robot's flange and the cuff
STAND = 0.11                                                           # m, the radius of a stand
DODGE = 0.03                                                           # m: with less room than this it swings its elbow away
ROOM = 0.010                                                           # m: so far every link stays from the person, the bed and the other robot


def person(b, robot):
    """The person as the planner of ``robot`` sees them: round-ended rods, without the arm that is washed."""
    m, d, out = b.m, b.d, []
    for g in range(m.ngeom):
        if b.is_human[g] and not b.is_arm[g] and g not in (b.gh, b.gw):
            R = d.geom_xmat[g].reshape(3, 3)
            out += [(d.geom_xpos[g] + R @ u, d.geom_xpos[g] + R @ v, r) for u, v, r in cover(m, g)]
    for r in (b.holds, b.washes):                                      # and the robots' stands; a robot never comes near the top of its own
        x, y, z = r.base
        out.append((np.array([x, y, 0.1]), np.array([x, y, z - (0.25 if r is robot else 0.06)]), STAND))
    return tuple(np.array(x) for x in zip(*out))


def cover(m, g, most=0.12):
    """Round-ended rods (end, end, radius, in the geom's own frame) that hold a part of the body: one for balls and capsules, one for every 12 cm of a leg, a foot or a piece of the
    head, which have no radius."""
    kind, size, z = m.geom_type[g], m.geom_size[g], np.array([0, 0, 1.0])
    if kind in ROUND:
        h = size[1] if kind == ROUND[1] else 0.0
        return [(-h * z, h * z, size[0])]
    if kind == int(mujoco.mjtGeom.mjGEOM_ELLIPSOID):
        i, r = int(np.argmax(size)), float(np.sort(size)[1])
        return [(-(size[i] - r) * np.eye(3)[i], (size[i] - r) * np.eye(3)[i], r)]
    k = m.geom_dataid[g]
    a, n = m.mesh_vertadr[k], m.mesh_vertnum[k]
    f = m.mesh_face[m.mesh_faceadr[k]:m.mesh_faceadr[k] + m.mesh_facenum[k]]
    V = m.mesh_vert[a:a + n].astype(float)
    P = np.vstack([V[f[:, i]] + (V[f[:, j]] - V[f[:, i]]) * t for i, j in ((0, 1), (1, 2), (2, 0)) for t in np.linspace(0, 1, 7)])                       # points all over its surface
    w = np.linalg.svd(P - P.mean(0), full_matrices=False)[2][0]        # its long direction
    t, out = P @ w, []
    edges = np.linspace(t.min(), t.max(), max(1, round((t.max() - t.min()) / most)) + 1)
    for lo, hi in zip(edges, edges[1:]):
        Q = P[(t >= lo - 1e-9) & (t <= hi + 1e-9)]
        s, side = Q @ w, Q - (Q @ w)[:, None] * w
        c = (side.max(0) + side.min(0)) / 2
        c -= (c @ w) * w
        off = np.linalg.norm(side - c, axis=1)
        r = float(off.max()) + 1e-4
        free = np.sqrt(r * r - off ** 2)
        p, q = float((s + free).min()), float((s - free).max())        # so far the rod can end before the end of the part, as it is round there
        if p > q:
            p = q = (p + q) / 2
            r = float(np.sqrt(off ** 2 + (s - p) ** 2).max())
        out.append((c + p * w, c + q * w, r))
    return out


def limb(b):
    S, E, W = b.seen()
    H = b.d.geom_xpos[b.gh]
    return np.array([S, E, W]), np.array([E, W, H]), np.array([b.ru, 0.5 * (b.ru + b.rf), b.rh])


def gaps(P, rods):
    """Distance of every point of ``P`` from the nearest rod's surface."""
    a, c, r = rods
    u = c - a
    t = np.clip(np.einsum('ijk,jk->ij', P[:, None] - a[None], u) / np.maximum((u * u).sum(1), 1e-9), 0, 1)
    return (np.linalg.norm(P[:, None] - a[None] - t[:, :, None] * u[None], axis=2) - r).min(1)


def gap_bed(P):
    lo, hi = np.array([EDGE, -1.24, 0.0]), np.array([-EDGE - 0.2, 1.24, BED])
    q = np.maximum(np.maximum(lo - P, P - hi), 0)
    out = np.linalg.norm(q, axis=1)
    return np.where(out > 0, out, -np.minimum(P - lo, hi - P).min(1))


def rooms(robot, P, body, rods, other):
    """How far each of the robot's balls, at ``P``, is from the person and the bed, and from the other robot (``other``: places and sizes of its balls)."""
    rad = robot.k.m.geom_size[:, 0]
    if robot.spin:                                                     # the holding arm is at the hand anyway
        rods = tuple(x[:2] for x in rods)
    room = np.minimum(np.minimum(gaps(P, body), gap_bed(P)), gaps(P, rods)) - rad
    room[len(room) - robot.stem:] = 9.0
    return room, 9.0 if other is None else float(((np.linalg.norm(P[:, None] - other[0][None], axis=2) - other[1]).min(1) - rad)[1:].min())


def samples(b, every=0.15):
    """(seconds, place, turn, close to the skin, the person's arm where it swings aside, line of the washing) along the way."""
    out, rods = [], limb(b)
    for name, seconds, where, push, _, line in b.segments():
        if name == 'it turns round':
            b.halfway = len(out)
        n = max(2, int(round(seconds / every)))
        for u in (np.arange(n) + 1) / n:
            (x, R), p, arm_rods = where(u), push(u), None
            if p.any():
                b.swung = swing(rods, R @ p, x + R @ [0, b.middle, 0], b.heavy)
                x, R = where(u)
                arm_rods, b.swung = limb(b), None
            out.append((seconds / n, x + GIVES * R @ p, R, 'stroke' in name or 'touches' in name, arm_rods, line))
    return out


def swing(rods, f, c, weight):
    """Shoulder, elbow and wrist while the sponge presses with ``f`` near ``c``: a bent arm that hangs from the shoulder and the held hand swings aside like the seat of a swing."""
    S, E, W, H = *rods[0], rods[1][2]
    a = (H - S) / np.linalg.norm(H - S)
    off = lambda x: x - S - ((x - S) @ a) * a
    c = min((p + np.clip((c - p) @ (q - p) / ((q - p) @ (q - p)), 0, 1) * (q - p) for p, q in ((S, E), (E, W))), key=lambda x: np.linalg.norm(x - c))
    turn = a @ cross(off(c), f) / (weight * np.linalg.norm(off(E)) * math.hypot(a[0], a[1]) + 1e-6)
    B = hands.about(a, math.asin(np.clip(turn, -0.6, 0.6)))
    return S, S + B @ (E - S), S + B @ (W - S)


def think(robot, way, body, arm_rods, other=None, limit=None, starts=None, enough=9e9, clear=ROOM):
    """Follow ``way`` in thought from every posture that reaches its start. Gives the best: how much it breaks the rules (0: nothing), its first posture, details."""
    k, lim, best, seen, firsts = robot.k, arm.LIMIT if limit is None else limit, None, [], []
    fail, off = 3.0, 9.0
    x, R = way[0][1:3]
    free = np.append(lim[:6], 50.0)
    for q in (SEEDS if starts is None else starts):
        for i in range(60):
            q, e, n = k.move(q, *robot.inside(x, R), robot.rest, robot.spin, most=np.full(7, 0.3), damp=0.05 if i < 40 else 0.02, limit=free)
        off = min(off, e + 0.3 * n)
        if e + 0.3 * n > 0.03 or any(np.abs(q - p)[:6].max() < 0.2 for p in seen):
            continue
        seen.append(q)
        firsts += [np.append(q[:6], (q[6] + math.pi) % (2 * math.pi) - math.pi + 2 * math.pi * j) for j in (0, -1, 1)]
    for q in firsts:
        if abs(q[6]) > lim[6] - 0.02:
            continue
        last, q0, cost, Q, C, K, worst = None, q, 0.0, [], [], [], [0.0, 0.0, 9.0, 9.0]
        for dt, x, R, near, *more in way:
            rods = arm_rods if not more or more[0] is None else more[0]
            q, e, n = robot.step(q, x, R, dt, max(2, round(dt / 0.12)), lim, last is not None and np.abs(last - x).max() < 1e-7)
            last = x
            def look(q):
                k.fk(q)
                room, far = rooms(robot, k.d.geom_xpos @ robot.B.T + robot.base, body, rods, other)
                return room, far, min(far, float(room[1:].min()))
            room, far, least = look(q)
            if least < DODGE or e > 0.004:                             # little room, or at the end of its reach: it swings its elbow to the side where that is better
                for a in (0.3 * dt, 0.3 * dt, 0.3 * dt, 0.15 * dt):
                    v = k.spare(q)
                    tries = []
                    for sign in (1, -1):
                        p, ep, np_ = robot.step(np.clip(q + sign * a * v, -lim + 0.03, lim - 0.03), x, R, dt, 1, lim, True)
                        tries.append((look(p), p, ep, np_))
                    t = max(tries, key=lambda t: t[0][2] - 2 * max(0.0, t[2] - 0.004))
                    if t[0][2] - 2 * max(0.0, t[2] - 0.004) < least - 2 * max(0.0, e - 0.004) + 1e-4:
                        break
                    (room, far, least), q, e, n = t
                    if least > DODGE and e < 0.004:
                        break
            if other is not None:
                K.append(far < min(clear, float(room[1:].min())))
                room[1] = min(room[1], far)
            c, j = float(room[1:].min()), float((lim - np.abs(q)).min())
            w = 1.0 if near else 0.3
            C.append(min(3.0, w * max(0.0, e - 0.008) / 0.02 + w * max(0.0, n - 0.06) / 0.1 + max(0.0, clear - c) / 0.02 + max(0.0, TOUCH - c) / 0.002 + 0.1 * max(0.0, 0.05 - j) / 0.05))
            cost += C[-1]
            worst = [max(worst[0], e * w), max(worst[1], n * w), min(worst[2], c), min(worst[3], j)]
            Q.append(q)
            if cost > min(enough, best[0] if best else 9e9):
                fail = min(fail, 2.0 - len(Q) / len(way))
                break
        else:
            best = (cost, q0, np.array(Q), worst, np.array(C), K)
            if cost < 1.0:
                break
    return best or ((enough if enough < 9e9 else 999.0) * (fail if fail < 3 else 2.0 + min(off, 1.0)), None, None, None, None, None)


DOWNS = [HOLD['down']] + [(x, y, -1.0) for x, y in ((0.0, -0.6), (-0.3, -0.5), (0.3, -0.5), (0.0, -0.2), (0.4, -0.1), (-0.5, -0.2), (0.0, -1.6), (0.0, 0.3), (0.7, 0.7), (1.0, 0.0), (0.3, 0.6))]       # so the holding arm can point at the hand
SPARES = [HOLD['rest']] + [(0, 0.20, turn, -1.5, 0, 0.7, 0) for turn in (0.8, -0.8, 1.6, -1.6)]
ASIDE = (0.0, 0.4, 0.8)                                                # and so far aside the hand can go on its way
HAPPY = 0.3                                                            # it takes the first way that breaks the rules so little


def pointing(z):
    z = np.array(z) / np.linalg.norm(z)
    x = np.cross([0, 1.0, 0], z)
    x /= np.linalg.norm(x)
    return np.column_stack([x, np.cross(z, x), z])


class TwoRobots:
    """The whole washing by the two arms. To be mixed with the class of an ideal hand that carries the same tool."""
    speed, slow, enter = 0.08, 5.0, 0.40

    def carrier(self, s, name, pos, size):
        if name == 'holder':
            self.down = pointing(HOLD['down'])
            self.holds = r = Robot('holder', HOLD['base'], HOLD['long'][hands.broad(self.who)], np.eye(3), HOLD['rest'], spin=True)
        else:
            self.stand = {**WASH, **WIDE} if hands.broad(self.who) else WASH
            self.washes = r = Robot('washer', self.stand['base'], self.stand['long'], UPRIGHT @ hands.about(np.array([0, 1.0, 0]), WASH['clock']), WASH['rest'])
        return r.build(s)

    def bind_holder(self):
        self.holds.bind(self.m)
        self.holds.put(self.d, np.array(HOLD['home']))
        self.cuffs = [self.m.joint('cuff_%d' % i).qposadr[0] for i in range(3)]
        self.flange_h = self.m.body('holder_flange').id

    def bind_carrier(self):
        self.thoughts = []
        self.washes.bind(self.m)
        self.washes.put(self.d, np.array(self.stand['home']))
        self.flange_w = self.m.body('washer_flange').id
        self.is_robot = np.zeros(self.m.ngeom + 1, bool)
        self.is_robot[self.holds.links + self.washes.links] = True
        self.twin = self.TWIN(self.who)                                # the planner's picture of the person, with the bare tool
        self.bump, self.clash = 0.0, 0.0
        self.heavy = 0.5 * 9.81 * float(self.m.body_subtreemass[self.S])                                                              # N: as if half of the arm's weight hung at the elbow

    def ends_of(self, *a):
        self.twin.d.qpos[self.twin.adr] = self.d.qpos[self.adr]
        mujoco.mj_forward(self.twin.m, self.twin.d)
        self.twin.how = self.how
        return self.twin.ends_of(*a)

    swung, was, begun = None, '', 0.0

    def seen(self):
        return super().seen() if self.swung is None else self.swung

    # ------------------------------------------------------------- every physics step
    hold_goal, wash_goal, joint_goal = None, None, None

    def hold_to(self, x):
        self.hold_goal = x

    def carry(self, x, R):
        self.wash_goal = x, R

    def late(self):
        """The arm is led on only while the holding robot is where it should be; it goes back to the posture that it thought of first."""
        return self.hold_goal is not None and self.holds.plan is not None and self.holds.off > 0.025

    def control(self, u):
        more = self.more
        self.holds.rate = 0.0 if self.late() else 1.0
        super().control(u)
        if self.washes.stuck or self.washes.off > 0.004:               # while the robot is not where it should be, too little force is no reason to press harder
            self.more = min(self.more, more)
        d, dt = self.d, self.m.opt.timestep
        for r, flange, joints, k in ((self.holds, self.flange_h, self.cuffs, hands.STIFF), (self.washes, self.flange_w, self.mount[:3], hands.GENTLE)):
            r.load[:3] += (-k * d.xmat[flange].reshape(3, 3) @ d.qpos[joints] - r.load[:3]) * dt / 0.05
        if self.hold_goal is None:
            self.holds.lead_joints(d, self.holds.q1, dt)
        else:
            self.holds.lead(d, self.hold_goal, self.down, dt)
        if self.joint_goal is not None:
            self.washes.lead_joints(d, self.joint_goal(u), dt)
        elif self.wash_goal is None:
            self.washes.lead_joints(d, self.washes.q1, dt)
        else:
            if self.stage != self.was:
                self.was, self.begun = self.stage, self.along[1] if self.along else 0.0
            if self.washes.stuck >= PATIENCE and self.heading and not self.held:                                                      # the arm is never quite where it thought: the sponge goes no further that way
                key, s = self.along
                lo, hi = self.stops.get(key, (-9.0, 9.0))
                if min(s - lo, hi - s, abs(s - self.begun)) > 0.05:    # but where it has just begun, or comes back, it only waits
                    self.stops[key] = (lo, s) if self.heading > 0 else (s, hi)
            self.washes.strong = self.presses > 1.2 * self.push
            self.washes.halt = bool(self.heading and self.held)
            self.washes.lead(d, *self.wash_goal, dt)

    def read(self, k):
        """The robots' links count like the washing tool when they touch the person; touching each other or the bed is counted by itself."""
        super().read(k)
        d, n = self.d, self.d.ncon
        g, adr = d.contact.geom[:n], d.contact.efc_address[:n]
        on = self.is_robot[g].any(axis=1) & (adr >= 0)
        if on.any():
            f = np.array([np.linalg.norm(d.efc_force[a:a + 3]) for a in adr[on]])
            skin = self.is_human[g[on]].any(axis=1)
            self.bump, self.clash = max(self.bump, float(f[skin].sum())), max(self.clash, float(f[~skin].sum()))
            self.peak = max(self.peak, self.now + float(f[skin].sum()))

    # ------------------------------------------------------------- the holding arm thinks ahead too
    def hangs(self, H):
        """Where the arm is, roughly, while its hand is held at ``H``: the elbow hangs down, or lies on the bed."""
        S, E, W = self.seen()
        a, b, c = np.linalg.norm(E - S), np.linalg.norm(W - E), np.linalg.norm(self.d.geom_xpos[self.gh] - W)
        u, z = H - S, np.array([0, 0, 1.0])
        n = np.linalg.norm(u)
        u, n = u / n, min(n, a + b + c - 1e-3)
        along = (a * a - (b + c) ** 2 + n * n) / (2 * n)
        high = math.sqrt(max(0.0, a * a - along * along))
        v = (z @ u) * u - z
        v /= np.linalg.norm(v)
        s = cross(u, v)
        s = -s if s[0] > 0 else s                                      # away from the trunk
        q = float(np.clip((BED + self.ru - S[2] - along * u[2]) / min(-1e-6, high * v[2]), -1, 1))
        E = S + along * u + high * (q * v + math.sqrt(1 - q * q) * s if S[2] + along * u[2] + high * v[2] < BED + self.ru else v)
        W = E + (H - E) * b / (b + c)
        return np.array([S, E, W]), np.array([E, W, H]), np.array([self.ru, 0.5 * (self.ru + self.rf), self.rh])

    def think_hold(self, parts, every=0.2):
        """``parts``: (seconds, where the hand is held or the empty cuff goes, whether it holds the hand). Finds from which side to hold it, and a posture for every moment."""
        r, body, best = self.holds, person(self, self.holds), None
        self.washes.k.fk(self.d.qpos[self.washes.adr])
        other = self.washes.k.d.geom_xpos @ self.washes.B.T + self.washes.base, self.washes.k.m.geom_size[:, 0]
        lies, now = limb(self), r.q1.copy()
        x, y, z = self.washes.base
        tower = np.array([[x, y, h] for h in np.arange(0.5, z, 0.05)])
        tower = np.vstack([other[0], tower]), np.append(other[1], np.full(len(tower), STAND))
        first = r.B @ r.k.fk(now)[1]
        x0 = r.B @ r.k.fk(now)[0] + r.base
        tries = [(aside, down, spare) for aside in ASIDE for down in DOWNS for spare in SPARES]
        for n, (aside, down, spare) in enumerate(tries):
            if n % (len(DOWNS) * len(SPARES)) == 0:
                self.aside, rods, arm_is = aside, [], lies
                points = [(seconds / n, where((i + 1) / n), holds) for seconds, where, holds in parts for n in [max(2, round(seconds / every))] for i in range(n)]
                for _, x, holds in points:
                    arm_is = self.hangs(x) if holds else arm_is        # where the hand is let go, the arm stays
                    rods.append(arm_is)
                hits = sum(max(0.0, 0.03 - float((gaps(tower[0], x) - tower[1]).min())) / 0.02 for x, p in zip(rods, points) if p[2])                    # the arm that it carries must not meet the other robot either
            R = pointing(down)
            way = [(points[0][0], x0, first, False, lies)] + [(dt, x, R, True, arm_rods) for (dt, x, _), arm_rods in zip(points, rods)]
            r.rest = np.array(spare)
            o = think(r, way, body, lies, other, starts=[now], enough=(best[0] if best else 9e9) - hits, clear=2 * ROOM)
            o = (o[0] + hits, *o[1:])
            if o[1] is not None and (best is None or o[0] < best[0]):
                best, times, self.pointed = o, np.cumsum([w[0] for w in way]) - way[0][0], (aside, down, spare[2])
                if best[0] < HAPPY:
                    break
        r.rest = np.array(HOLD['rest'])
        self.thoughts.append(round(float(best[0]), 2) if best else -1.0)
        if best is None:
            return False
        self.aside = self.pointed[0]
        r.plan, r.clock, r.shown = (times, best[2]), 0.0, 0.0

        def near(q):
            r.k.fk(q)
            room, far = rooms(r, r.k.d.geom_xpos @ r.B.T + r.base, body, limb(self), other)
            return min(float(room[1:].min()), far)
        r.near = near
        return True

    # ------------------------------------------------------------- the parts of the work that an ideal hand does not have
    def grip(self, x, watch):
        """It comes from above, and takes the hand. (How the cuff is closed round the hand is not simulated: once there, it holds.)"""
        a, up, seen = self.d.xpos[self.flange_h].copy(), np.array([0, 0, 0.15]), [x]

        def hand():                                                    # it keeps looking at the hand, which may still move
            seen[0] = seen[0] + 0.02 * (self.d.geom_xpos[self.gh] - seen[0])
            return seen[0]
        comes, path = max(2.0, np.linalg.norm(x + up - a) / 0.25), self.round_shoulder(x, self.lift_goal())
        if not self.think_hold([(comes, lambda u: a + (x + up - a) * ease(u), False), (1.5, lambda u: x + up * (1 - ease(u)), False), (0.5, lambda u: x, False), (4.0, lambda u: path(ease(u)), True)]):
            self.why = 'the robot finds no way to the hand'
            return False
        self.at = lambda u: a + (hand() + up - a) * u
        if not self.run('the robot comes to the hand', comes, watch):
            return False
        self.at = lambda u: hand() + up * (1 - u)
        if not self.run('it takes the hand', 1.5, watch):
            return False
        self.at = lambda u: hand()
        if not self.run('it takes the hand', 0.5, watch):
            return False
        if self.holds.off > 0.04:
            self.why = 'the robot does not reach the hand'
            return False
        self.d.eq_active[self.hold] = True
        return True

    def before_lowering(self, way):
        up = np.array([0, 0, 0.20])
        self.think_hold([(self.lays, lambda u: way(ease(u)), True), (2.0, lambda u: way(1.0) + up * ease(u), False)])

    def let_go(self, watch):
        self.d.eq_active[self.hold] = False
        a = self.hold_goal
        self.at = lambda u: a + np.array([0, 0, 0.20]) * u
        return self.run('the robot leaves the hand', 2.0, watch)

    def before_moving(self, way, seconds):
        ok = self.think_hold([(seconds, lambda u: way(ease(u)), True)])
        return ok and self.thoughts[-1] < UNSURE

    def look(self, hint=None):
        """Think first: from which side, where to stop, where to come to the arm. ``hint``: how it was best before, when only that is worth a thought."""
        body, rods, r = person(self, self.washes), limb(self), self.washes
        self.holds.plan, self.down = None, self.holds.B @ self.holds.k.fk(self.holds.q1)[1]                                             # the other one just holds still now
        self.holds.k.fk(self.d.qpos[self.holds.adr])
        other = self.holds.k.d.geom_xpos @ self.holds.B.T + self.holds.base, self.holds.k.m.geom_size[:, 0]
        self.around = body, other
        self.turns, self.passes = WASH['turns'], 1
        S, E, W = self.seen()
        full = np.linalg.norm(E - W) + 0.03 + np.linalg.norm(S - E) - self.armpit

        keys = [(*line, bool(f)) for f, lines in enumerate(self.LINES) for line in lines]
        N = 2 * len(keys)                                              # each line has a half at the forearm and one at the upper arm

        def take(parts, cut, enter):                                   # one of OPTIONS for each half of each line
            h = [(WASH['approach'] + OPTIONS[n][0], *OPTIONS[n][1:]) for n in parts]
            self.how, self.cut, self.enter = {k: (h[2 * i], h[2 * i + 1]) for i, k in enumerate(keys)}, dict(cut), enter
        least = []
        for n in range(len(OPTIONS)):
            take((n,) * N, {}, type(self).enter)
            self.segments()
            least.append([LOSS * (full - self.far_ends[k]) if end else 0.0 for k in keys for end in (0, 1)])
        best, part = (9e9,), [{} for _ in range(N)]

        def trial(parts, cut, enter, tries=TRIES):
            nonlocal best
            take(parts, cut, enter)
            for _ in range(tries):
                way = samples(self, 0.4)
                o = think(r, way, body, rods, other, starts=[np.array(self.stand['start'])])
                short, move, c = {}, 0.0, np.zeros(N)
                if o[1] is not None:                                   # where it has no room it stops a little earlier, or comes to the arm at another place
                    now = 0
                    for m, (cost, robot, (_, x, _, _, _, line)) in enumerate(zip(o[4], o[5], way)):
                        now = keys.index(line) if line else max(now, len(self.LINES[0])) if m >= self.halfway else now
                        end = int(np.linalg.norm(x - S) < np.linalg.norm(x - W))
                        c[2 * now + end] += cost
                        if cost > 0.03 and line is None:
                            move += cost if robot else -cost
                        elif cost > 0.03:
                            short[line, end] = max(short.get((line, end), 0.0), 0.01 if cost < 0.2 else 0.02 if cost < 0.8 else 0.03)
                else:
                    c += o[0]
                cuts = [{(k, e): v for (k, e), v in self.cut.items() if 2 * keys.index(k) + e == h} for h in range(N)]
                price = [least[n][h] + 5 * c[h] - 4 * min(0.1, c[h]) + LOSS * sum(cuts[h].values()) for h, n in enumerate(parts)]
                for h, n in enumerate(parts):
                    if price[h] < part[h].get(n, (9e9,))[0]:
                        part[h][n] = price[h], cuts[h], self.enter
                if sum(price) < best[0]:
                    best = sum(price), o, (parts, dict(self.cut), self.enter), price
                if o[0] < 0.5 or not (short or move):
                    break
                if abs(move) > 0.1:
                    self.enter = float(np.clip(self.enter + math.copysign(0.08, move), 0.15, 0.75))
                for k, v in short.items():
                    self.cut[k] = self.cut.get(k, 0.0) + v
        if hint:
            trial(*hint)
        else:
            far = [sorted(range(FIRST, len(OPTIONS)), key=lambda n: sum(least[n][f * len(self.LINES[0]) * 2:][:2 * len(self.LINES[f])])) for f in (0, 1)]
            for n in [*range(FIRST), *dict.fromkeys(n for two in zip(*far) for n in two)][:MOST]:
                if any(least[n][h] + 0.3 < min((v[0] for v in part[h].values()), default=9e9) for h in range(N)):                                 # otherwise it cannot get better than what it has
                    trial((n,) * N, {}, type(self).enter)
            mix = [min(p, key=lambda n: p[n][0]) for p in part]
            if best[0] > 1.0 and len(set(mix)) > 1:                    # the best way for every half together
                trial(tuple(mix), {k: v for p, n in zip(part, mix) for k, v in p[n][1].items()}, best[2][2], 4)
            tried = set()                                              # and then, one after the other, another way for a half or a whole line where that promises most
            for _ in range(MIXES):
                parts, cut, enter = best[2]
                moves = []
                for h in range(N):
                    for halves in ((h,), (h, h + 1))[:1 + (h % 2 == 0)]:
                        for n in part[h]:
                            if all(n in part[k] for k in halves) and (halves, n) not in tried:
                                moves.append((sum(best[3][k] - part[k][n][0] for k in halves), halves, n))
                gain, halves, n = max(moves, default=(0.0, (), 0))
                if gain < 0.4 or best[0] < 1.0:
                    break
                tried.add((halves, n))
                same = {(k, e): v for (k, e), v in cut.items() if 2 * keys.index(k) + e not in halves}
                trial(tuple(n if h in halves else q for h, q in enumerate(parts)), same | {k: v for h in halves for k, v in part[h][n][1].items()}, enter, 4)
        o = best[1]
        take(*best[2])
        self.thought, self.worst, self.passes = o[0], o[3], type(self).passes
        return best[0], best[2]

    def ready(self, x, R, watch):
        """It goes to the start of the washing, if it found a way."""
        (body, other), rods, r = self.around, limb(self), self.washes
        if self.thought > UNSURE:
            self.why = 'the robot finds no way with enough room'
            return False
        way = samples(self, 0.2)
        o = think(r, way, body, rods, other, starts=[np.array(self.stand['start'])])
        if o[1] is None:
            self.why = 'the robot finds no way with enough room'
            return False
        r.plan, r.clock = (np.cumsum([w[0] for w in way]), o[2]), 0.0

        def near(q):                                                   # with the person's arm where it is now
            r.k.fk(q)
            room, far = rooms(r, r.k.d.geom_xpos @ r.B.T + r.base, body, limb(self), other)
            return min(float(room[1:].min()), far)
        r.near, self.stops = near, {}
        a, b = self.washes.q1.copy(), o[1]
        self.joint_goal = lambda u: a + (b - a) * ease(u)
        ok = self.run('the other robot comes', max(1.5, 1.6 * np.max(np.abs(b - a) / (arm.FASTEST * CAREFUL))), watch)
        self.carry(*self.segments()[0][2](0.0))
        self.joint_goal, self.old, self.new = None, None, None
        return ok

    def longer(self, name, seconds, where):
        out = super().longer(name, seconds, where)
        self.washes.rate = seconds / out
        return out

    def leave(self, watch):
        self.where, self.wash_goal, self.heading, self.washes.plan = None, None, 0, None
        a, b = self.washes.q1.copy(), np.array(self.stand['home'])
        self.joint_goal = lambda u: a + (b - a) * ease(u)
        ok = self.run('it goes away', max(1.5, 1.6 * np.max(np.abs(b - a) / (arm.FASTEST * CAREFUL))), watch)
        self.joint_goal = None
        return ok

    def go(self, watch=None):
        ok = self.run('the arm lies', SETTLE, watch) and self.lift(watch)
        done = ok and self.wash(watch)
        ok = ok and self.why != 'unstable' and self.lower(watch)       # also when it did not wash
        return dict(ok=bool(ok and done), why=self.why, **self.score())

    def score(self):
        return dict(super().score(), bump=round(self.bump, 1), clash=round(self.clash, 1), how=[[round(float(h[0] - WASH['approach']), 1), h[1]] for two in (self.how or {}).values() for h in two], thought=round(float(getattr(self, 'thought', -1)), 2), holds=self.thoughts, prices=getattr(self, 'prices', []), stops=len(self.stops), waits=self.washes.waits,
                    motor=round(100 * float(max(self.holds.tried.max(), self.washes.tried.max()))))


class RobotHook(TwoRobots, hook.Hook):
    TWIN = hook.Hook
