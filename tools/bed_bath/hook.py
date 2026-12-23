"""A washing tool without motors: a stiff hook with a soft sponge on each of its three inner sides (card #362).

The hook is open on one side; the arm enters there and has about a finger's room inside. Only one of the three sponges touches the arm at a time, pressed on with a steady,
small force through the soft mount: the far one is pulled, the one at the side is pushed sideways, the near one is pushed. So whoever carries it washes all round the limb
and stays on one side of it. Half way it leaves the arm, turns round by half a turn and comes in from the other side.
"""
import math

import mujoco
import numpy as np

import pad
from hands import GENTLE, about, ease
from pad import ACROSS, PASSES, PITCH, SINK
from scene import BED, EDGE, PREFIX, cross, frame

THICK = SINK + 0.010                                                   # from a sponge's face to the outside of its stiff back
ROOM = 0.018                                                           # m, on every side of the thickest place of the arm
NORMAL = dict(near=np.array([0, 1.0, 0]), side=np.array([-1.0, 0, 0]), far=np.array([0, -1.0, 0]))
TILT = math.radians(30)
OUT, BACK = 0.21, 0.16                                                 # m: sideways out of the hook, and back from the arm, for an upper arm of 3.5 cm radius
LATE = 0.24, 0.16                                                      # m from the shoulder
BLEND = 0.16                                                           # m
CLEAR = 0.03                                                           # m: so far every corner of the hook stays from the arm while it turns round
DEEP = 0.006                                                           # m: so deep the hand may dent the sponge
AROUND = 0.10                                                          # m per rad
LOSS, FINE = 30.0, 4.0                                                 # what a metre costs that the hook does not reach, all six lines together; the first way with a price below this is taken
PUSH, THIN = 4.4, 0.043                                                # N, for an upper arm of this radius (m) or less


def blend(a, b, u):
    return a + (b - a) * ease(u)


def between(a, b, u):
    """From one of ``leans`` to another."""
    return tuple((blend(p[0], q[0], u), blend(p[1], q[1], u), (blend(p[2][0], q[2][0], u), blend(p[2][1], q[2][1], u))) for p, q in zip(a, b))


class Hook(pad.Pad):
    passes = PASSES
    leaning = LATE                                                     # m from the shoulder: from here on it leans away from the shoulder, and fully
    how = None                                                         # line -> (approach, lean, leaning) at the forearm and at the upper arm, where these differ
    enter = 0.55                                                       # share of the forearm, from the wrist
    cut = {}                                                           # (line, end) -> how much earlier it stops there, m: for a robot that has no room
    speed = 0.12
    LINES = (('far', 0.0), ('side', -TILT), ('side', TILT)), (('side', TILT), ('side', -TILT), ('near', 0.0))                      # before and after it turns round

    def add_washer(self, s):
        R = float(s.geom(PREFIX + 'right_upperarm').size[0])
        self.push = PUSH * min(1.45, max(1.0, (R / THIN) ** 1.5))        # a thicker arm is flatter: the same pressure needs more force
        self.half = h = R + ROOM                                       # from the hook's middle to each sponge
        self.middle = h + THICK                                        # from the palm to the hook's middle
        self.behind = BACK + 2 * max(0.0, R - 0.035)                     # it turns round in front of the arm, so a thicker one needs more room
        f = self.carrier(s, 'washer', self.AT, [0.03, 0.01, 0.03])
        self.soft_mount(f)
        p = s.body('palm')
        c = np.array([0, self.middle, 0])
        for k, n in NORMAL.items():
            pad.sponge(p, k, c - n * h, n, self.who['rub'])
        w = h + THICK - 0.004                                          # the corners
        for i, y in enumerate((self.middle - w, self.middle + w)):
            a = ACROSS * PITCH / 2
            p.add_geom(name='pad/arm%d_back' % i, type=mujoco.mjtGeom.mjGEOM_CAPSULE, fromto=[a, y, 0, w, y, 0], size=[0.006, 0, 0], mass=0.02, contype=2, conaffinity=1, rgba=[0.3, 0.33, 0.38, 1])
            p.add_geom(name='pad/leg%d_back' % i, type=mujoco.mjtGeom.mjGEOM_CAPSULE, fromto=[w, y, 0, w, self.middle + math.copysign(a, y - self.middle), 0], size=[0.006, 0, 0], mass=0.02, contype=2,
                       conaffinity=1, rgba=[0.3, 0.33, 0.38, 1])

    def leans(self, key):
        return self.how[key] if self.how else ((self.approach, self.lean, self.leaning),) * 2

    def place(self, along, face=None, roll=0.0, flip=False, out=0.0, back=0.0, touch=1.0, how=None):
        """The palm so that the arm at ``along`` is in the middle of the hook, or touches the sponge ``face``; ``out``: the hook has moved sideways out of the arm's way;
        ``how``: from ``leans``."""
        s, P, T, r = self.line(*self.seen())
        S, E, W = self.seen()
        c, t = (np.array([np.interp(along, s, A[:, i]) for i in range(3)]) for A in (P, T))
        fore, upper = how
        share = ease(float(np.clip(0.5 + (along - 0.03 - np.linalg.norm(E - W)) / BLEND, 0, 1)))                                              # it goes over from the one to the other about the elbow
        a = roll * (-1 if flip else 1) + fore[0] + (upper[0] - fore[0]) * share
        R = frame(t, -self.SIDE) @ np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]])
        far, lean = np.linalg.norm(S - c), 0.0
        for (_, most, leaning), much in ((fore, 1 - share), (upper, share)):
            first, last = LATE if face == 'near' else leaning          # the near sponge passes through the crook of the elbow and would press its edge into it
            lean += much * most * float(np.clip((first - far) / (first - last), 0, 1))
        R = about(cross(R[:, 1], t), lean) @ R
        if flip:
            R = R * [-1, 1, -1]
        o = np.array([out, -self.middle - back, 0.0])
        if face is not None:
            o = o + NORMAL[face] * touch * (self.half - float(np.interp(along, s, r)))
        return c + R @ o, R

    def bind_washer(self):
        super().bind_washer()
        self.trunk = self.trunk + [self.m.geom('bed').id]              # the hook must not get stuck on the bed either

    def ends_of(self, face, roll, flip, lo, hi):
        """From where to where along the arm it can go on this line: a bent hand beside the wrist would push the sponge away, and near the armpit the hook meets the trunk."""
        k = mujoco.MjData(self.m)
        k.qpos[:] = self.d.qpos
        k.qpos[self.mount] = 0
        pair = np.zeros(6)

        def room(s, others):
            self.jump(k, *self.place(s, face, roll, flip, how=self.leans((face, roll, flip))))
            mujoco.mj_kinematics(self.m, k)
            return min(mujoco.mj_geomDistance(self.m, k, a, b, 0.05, pair) for a in self.toolgeoms for b in others)
        first = next((s for s in np.arange(lo, lo + 0.05, 0.005) if room(s, (self.gh, self.gw)) > -DEEP), lo + 0.05)
        return first, next((s for s in np.arange(hi, lo, -0.01) if room(s, self.trunk) > 0.005), lo)

    stops, held, along = {}, False, None                               # line -> between where and where it stays there, when it notices on the way that it has no room further on

    def within(self, key, s):
        lo, hi = self.stops.get(key, (-9.0, 9.0))
        self.along, out = (key, s), min(hi, max(lo, s))
        self.held = abs(out - s) > 1e-9
        return out

    def segments(self):
        """name, seconds, where (share of the time -> place, turn), the push in the tool's own directions (share -> N), heading, which line it belongs to"""
        S, E, W = self.seen()
        lo, hi = self.FROM, np.linalg.norm(E - W) + 0.03 + np.linalg.norm(S - E) - self.armpit
        mid, out, none = 0.03 + self.enter * np.linalg.norm(E - W), [], lambda u: np.zeros(3)               # it enters and leaves at the forearm, far from the trunk
        self.far_ends = {}
        elbow, bent = 0.03 + np.linalg.norm(E - W), self.bend()

        def span(p, q):                                                # a way past a bent elbow takes longer, as the hook has to turn there
            return abs(q - p) + (AROUND * bent if min(p, q) < elbow < max(p, q) else 0.0)
        for f, lines in enumerate(self.LINES):
            flip = bool(f)
            how = self.leans((*lines[0], flip))
            put = lambda *a, flip=flip, how=how, **k: self.place(*a, flip=flip, how=how, **k)
            if f == 0:
                out.append(('it comes', 1.5, lambda u, put=put: put(mid, out=OUT, back=self.behind * (1 - ease(u))), none, 0, None))
            out.append(('it goes round the arm', 2.0, lambda u, put=put: put(mid, out=OUT * (1 - ease(u))), none, 0, None))
            at, turn, line = mid, 0.0, None
            for n, (face, roll) in enumerate(lines):
                key = face, roll, flip
                a, b = self.ends_of(face, roll, flip, lo, hi)
                b = self.far_ends[key] = b - self.cut.get((key, 1), 0.0)
                a, push = a + self.cut.get((key, 0), 0.0), NORMAL[face] * self.push
                pts = [(a, b)[(n + (abs(at - a) > abs(at - b))) % 2] for n in range(self.passes + 1)]
                safe = min(max(at, lo + 0.05), hi - 0.12)
                if abs(at - safe) > 0.005:
                    out.append(('it goes to the next line', max(0.6, 1.5 * span(at, safe) / 0.2), lambda u, put=put, key=line, at=at, safe=safe, turn=turn: put(blend(self.within(key, at), safe, u), roll=turn), none, 0, line))
                    at, line = safe, None
                old, how = how, self.leans(key)
                if abs(turn - roll) > 0.01 or old != how:
                    far = max(abs((roll - turn) * (-1 if flip else 1) + q[0] - p[0]) for p, q in zip(old, how))
                    out.append(('it goes to the next line', max(1.0, far), lambda u, put=put, key=line, at=at, turn=turn, roll=roll, old=old, how=how: put(
                        self.within(key, at), roll=blend(turn, roll, u), how=between(old, how, u)), none, 0, None))
                    turn = roll
                    put = lambda *a, flip=flip, how=how, **k: self.place(*a, flip=flip, how=how, **k)
                p = pts[0]
                out.append(('it goes to the next line', max(0.6, 1.5 * span(at, p) / 0.2), lambda u, put=put, old=line, at=at, p=p, turn=turn: put(blend(self.within(old, at), p, u), roll=turn), none, 0, key))
                line = key
                out.append(('it touches', 0.8, lambda u, put=put, p=p, turn=turn, face=face: put(p, face, turn, touch=ease(u)), lambda u, push=push: push * ease(u), 0, key))
                for m, (p, q) in enumerate(zip(pts, pts[1:])):
                    out.append(('stroke %d%s of %s' % (m, 'b' if flip else '', face), max(0.8, 1.3 * span(p, q) / self.speed),
                                lambda u, put=put, key=key, p=p, q=q, turn=turn, face=face: put(self.within(key, blend(p, q, u)), face, turn), lambda u, push=push: push, 1 if q > p else -1, key))
                at = pts[-1]
                out.append(('it lets go', 0.6, lambda u, put=put, key=key, at=at, turn=turn, face=face: put(self.within(key, at), face, turn, touch=1 - ease(u)), lambda u, push=push: push * (1 - ease(u)), 0, key))
            out.append(('it goes to the middle', max(0.6, 1.5 * span(at, mid) / 0.2), lambda u, put=put, key=key, at=at, turn=turn: put(blend(self.within(key, at), mid, u), roll=blend(turn, 0.0, u)), none, 0, key))
            out.append(('it leaves the arm', 2.0, lambda u, put=put: put(mid, out=OUT * ease(u)), none, 0, None))
            if f == 0:
                out.append(('it goes back', 1.2, lambda u, put=put: put(mid, out=OUT, back=self.behind * ease(u)), none, 0, None))

                then = self.leans((*self.LINES[1][0], True))

                def turned(u, put=put, then=then):
                    (x0, R), (x1, Q) = put(mid, out=OUT, back=self.behind), self.place(mid, out=OUT, back=self.behind, flip=True, how=then)
                    q, w = np.zeros(4), np.zeros(3)                    # a half turn, and what is left to the other half's own turn about the arm
                    mujoco.mju_mat2Quat(q, (Q @ (about(R[:, 1], self.turns * math.pi) @ R).T).ravel())
                    mujoco.mju_quat2Vel(w, q, 1.0)
                    n = np.linalg.norm(w)
                    return x0 + (x1 - x0) * ease(u), (about(w / n, n * ease(u)) if n > 1e-6 else np.eye(3)) @ about(R[:, 1], self.turns * math.pi * ease(u)) @ R
                wider = self.wider(turned)
                out.append(('it turns round', self.slow + 2 * np.linalg.norm(wider) / 0.2, lambda u, turned=turned, wider=wider: (turned(u)[0] + 4 * ease(u) * (1 - ease(u)) * wider, turned(u)[1]), none, 0, None))
                out.append(('it comes', 1.2, lambda u, then=then: self.place(mid, out=OUT, back=self.behind * (1 - ease(u)), flip=True, how=then), none, 0, None))
            else:
                out.append(('it goes back', 1.2, lambda u, put=put: put(mid, out=OUT, back=self.behind * ease(u)), none, 0, None))
        return out

    def wider(self, way):
        """How much further away from the arm the middle of ``way`` has to be, so that no corner of the hook comes nearer than CLEAR to it."""
        S, E, W = self.seen()
        H = self.d.geom_xpos[self.gh]
        A, U = np.array([S, E, W]), np.array([E - S, W - E, H - W])
        w, a, r = self.half + THICK, ACROSS * PITCH / 2, np.array([self.ru, self.ru, self.rh])
        P = np.array([(x, self.middle + y, z) for x, y in [(x, y) for x in np.linspace(-a, w, 5) for y in (-w, w)] + [(w, y) for y in np.linspace(-w, w, 5)[1:-1]] for z in (-a, 0, a)])
        us = np.linspace(0, 1, 13)
        at = [way(u) for u in us]
        d = at[0][0] + at[-1][0] - (E + W)                             # square to the forearm, towards the hook
        d -= (d @ (W - E)) * (W - E) / ((W - E) @ (W - E))
        d /= np.linalg.norm(d)

        def gap(u, x, R, far):
            Q = x + 4 * ease(u) * (1 - ease(u)) * far * d + P @ R.T
            t = np.clip(np.einsum('ijk,jk->ij', Q[:, None] - A[None], U) / (U * U).sum(1), 0, 1)
            return float((np.linalg.norm(Q[:, None] - A[None] - t[:, :, None] * U[None], axis=2) - r).min())
        ends = min(CLEAR, gap(0, *at[0], 0), gap(1, *at[-1], 0))
        self.gap = []
        for far in np.arange(0, 0.21, 0.01):
            self.gap.append(min(gap(u, *p, far) for u, p in zip(us, at)))
            if self.gap[-1] >= ends - 0.002:
                break
        return d * 0.01 * int(np.argmax(self.gap))

    def ready(self, x, R, watch):
        self.jump(self.d, x, R)
        self.carry(x, R)
        mujoco.mj_forward(self.m, self.d)
        return True

    def look(self, hint=None):
        """What the washing would cost with the arm held as it is now, and how it would be done."""
        self.segments()
        S, E, W = self.seen()
        full = np.linalg.norm(E - W) + 0.03 + np.linalg.norm(S - E) - self.armpit
        return LOSS * sum(full - x for x in self.far_ends.values()), None

    def settle(self, watch):
        """Looks how much of the arm it would reach, and holds the arm another way when that is not enough."""
        self.prices, now, best = [], 0, (9e9, None, 0)
        for n, way in enumerate(self.directions()):
            if n:
                if not self.hold_elsewhere(*way, watch):
                    if self.why:
                        return False
                    self.prices.append(None)
                    continue
                now = n
            price, how = self.look()
            self.prices.append(round(float(price), 1))
            best = min(best, (price, how, n), key=lambda x: x[0])
            if price < FINE:
                return True
        if best[2] != now:
            if not self.hold_elsewhere(*self.directions()[best[2]], watch):
                self.why = self.why or 'it finds no way back'
                return False
            price, _ = self.look(best[1])
            if price > best[0] + 1.0:                                  # the arm does not hang exactly as it did before
                self.look()
        return True

    def wash(self, watch=None):
        if not self.settle(watch) or not self.ready(*self.segments()[0][2](0.0), watch):
            return False
        self.old, self.new, parts = None, None, self.segments()
        for name, seconds, where, push, heading, _ in parts:
            self.where, self.heading = (lambda u, where=where, push=push: (*where(u), push(u))), heading
            if not self.run(name, self.longer(name, seconds, where), watch):
                return False
        return self.leave(watch)

    def longer(self, name, seconds, where):
        """When it stopped earlier on a line, the way from there to the next one can be longer than it was planned."""
        if not self.stops or not name.startswith('it goes to the'):
            return seconds
        x = [where(u)[0] for u in np.linspace(0, 1, 11)]
        return max(seconds, 1.5 * sum(np.linalg.norm(b - a) for a, b in zip(x, x[1:])) / 0.2)

    def leave(self, watch):
        x, R, _ = self.new
        y = x - 0.25 * R[:, 1]                                         # first straight back from the arm
        out = np.array([EDGE - 0.75, y[1] - 0.6, BED + 0.6])
        self.where = lambda u: (x + ease(min(1.0, 2 * u)) * (y - x) + ease(max(0.0, 2 * u - 1)) * (out - y), R, np.zeros(3))
        return self.run('it goes away', 3.0, watch)
