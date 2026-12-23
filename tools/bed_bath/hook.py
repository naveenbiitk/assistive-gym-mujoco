"""A washing tool without motors: a stiff hook with a soft sponge on each of its three inner sides (card #362).

The hook is open on one side; the arm enters there and has about a finger's room inside. Only one of the three sponges touches the arm at a time, pressed on with a steady,
small force through the soft mount: the near one is pushed, the one at the side is pushed sideways, the far one is pulled. So whoever carries it washes all round the limb
and stays on one side of it. Half way it leaves the arm, turns round by half a turn and comes in from the other side.
"""
import math

import mujoco
import numpy as np

import pad
from hands import GENTLE, about, ease
from pad import ACROSS, PASSES, PITCH, SINK
from scene import BED, EDGE, PREFIX, frame

THICK = SINK + 0.010                                                   # from a sponge's face to the outside of its stiff back
ROOM = 0.012                                                           # m, on every side of the thickest place of the arm
NORMAL = dict(near=np.array([0, 1.0, 0]), side=np.array([-1.0, 0, 0]), far=np.array([0, -1.0, 0]))
TILT = math.radians(30)
OUT, BACK = 0.21, 0.16                                                 # m: sideways out of the hook, and back from the arm
PUSH = 6.5                                                             # N


class Hook(pad.Pad):
    speed = 0.12
    LINES = (((('near', 0.0), ('side', TILT), ('side', -TILT))), ((('side', -TILT), ('side', TILT), ('far', 0.0))))

    def add_washer(self, s):
        R = float(s.geom(PREFIX + 'right_upperarm').size[0])
        self.half = h = R + ROOM                                       # from the hook's middle to each sponge
        self.middle = h + THICK                                        # from the palm to the hook's middle
        f = self.carrier(s, 'washer', self.AT, [0.03, 0.01, 0.03])
        self.soft_mount(f)
        p = s.body('palm')
        c = np.array([0, self.middle, 0])
        for k, n in NORMAL.items():
            pad.sponge(p, k, c - n * h, n)
        w = h + THICK - 0.004                                          # the corners
        for i, y in enumerate((self.middle - w, self.middle + w)):
            a = ACROSS * PITCH / 2
            p.add_geom(name='pad/arm%d_back' % i, type=mujoco.mjtGeom.mjGEOM_CAPSULE, fromto=[a, y, 0, w, y, 0], size=[0.006, 0, 0], mass=0.02, contype=2, conaffinity=1, rgba=[0.3, 0.33, 0.38, 1])
            p.add_geom(name='pad/leg%d_back' % i, type=mujoco.mjtGeom.mjGEOM_CAPSULE, fromto=[w, y, 0, w, self.middle + math.copysign(a, y - self.middle), 0], size=[0.006, 0, 0], mass=0.02, contype=2,
                       conaffinity=1, rgba=[0.3, 0.33, 0.38, 1])

    def place(self, along, face=None, roll=0.0, flip=False, out=0.0, back=0.0, touch=1.0):
        """The palm so that the arm at ``along`` is in the middle of the hook, or touches the sponge ``face``; ``out``: the hook has moved sideways out of the arm's way."""
        s, P, T, r = self.line(*self.seen())
        S = self.seen()[0]
        c, t = (np.array([np.interp(along, s, A[:, i]) for i in range(3)]) for A in (P, T))
        a = roll * (-1 if flip else 1) + self.approach
        R = frame(t, -self.SIDE) @ np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]])
        lean = self.lean * float(np.clip((0.27 - np.linalg.norm(S - c)) / 0.10, 0, 1))
        R = about(np.cross(R[:, 1], t), lean) @ R
        if flip:
            R = R * [-1, 1, -1]
        o = np.array([out, -self.middle - back, 0.0])
        if face is not None:
            o = o + NORMAL[face] * touch * (self.half - float(np.interp(along, s, r)))
        return c + R @ o, R

    def ends_of(self, face, roll, flip, lo, hi):
        k = mujoco.MjData(self.m)
        k.qpos[:] = self.d.qpos
        k.qpos[self.mount] = 0
        pair = np.zeros(6)
        for s in np.arange(hi, lo, -0.01):
            self.jump(k, *self.place(s, face, roll, flip))
            mujoco.mj_kinematics(self.m, k)
            if min(mujoco.mj_geomDistance(self.m, k, a, b, 0.05, pair) for a in self.toolgeoms for b in self.trunk) > 0.005:
                return s
        return lo

    def segments(self):
        """name, seconds, where (share of the time -> place, turn), the push in the tool's own directions (share -> N), heading"""
        S, E, W = self.seen()
        lo, hi = self.FROM, np.linalg.norm(E - W) + 0.03 + np.linalg.norm(S - E) - self.armpit
        mid, out, none = 0.03 + 0.55 * np.linalg.norm(E - W), [], lambda u: np.zeros(3)               # it enters and leaves in the middle of the forearm, far from the trunk
        self.far_ends = {}
        for f, lines in enumerate(self.LINES):
            flip = bool(f)
            put = lambda *a, flip=flip, **k: self.place(*a, flip=flip, **k)
            if f == 0:
                out.append(('it comes', 1.5, lambda u, put=put: put(mid, out=OUT, back=BACK * (1 - ease(u))), none, 0))
            out.append(('it goes round the arm', 2.0, lambda u, put=put: put(mid, out=OUT * (1 - ease(u))), none, 0))
            at, turn = mid, 0.0
            for n, (face, roll) in enumerate(lines):
                b = self.far_ends[face, roll, flip] = self.ends_of(face, roll, flip, lo, hi)
                a, push = lo, NORMAL[face] * PUSH
                pts = [a, b, a, b] if abs(at - a) <= abs(at - b) else [b, a, b, a]
                safe = min(max(at, lo + 0.05), hi - 0.12)
                if abs(at - safe) > 0.005:
                    out.append(('it goes to the next line', max(0.6, 1.5 * abs(at - safe) / 0.2), lambda u, put=put, at=at, safe=safe, turn=turn: put(at + (safe - at) * ease(u), roll=turn), none, 0))
                    at = safe
                if abs(turn - roll) > 0.01:
                    out.append(('it goes to the next line', 1.0, lambda u, put=put, at=at, turn=turn, roll=roll: put(at, roll=turn + (roll - turn) * ease(u)), none, 0))
                    turn = roll
                p = pts[0]
                out.append(('it goes to the next line', max(0.6, 1.5 * abs(at - p) / 0.2), lambda u, put=put, at=at, p=p, turn=turn: put(at + (p - at) * ease(u), roll=turn), none, 0))
                out.append(('it touches', 0.8, lambda u, put=put, p=p, turn=turn, face=face: put(p, face, turn, touch=ease(u)), lambda u, push=push: push * ease(u), 0))
                for m, (p, q) in enumerate(zip(pts, pts[1:])):
                    out.append(('stroke %d%s of %s' % (m, 'b' if flip else '', face), max(0.8, 1.3 * abs(q - p) / self.speed),
                                lambda u, put=put, p=p, q=q, turn=turn, face=face: put(p + (q - p) * ease(u), face, turn), lambda u, push=push: push, 1 if q > p else -1))
                at = pts[-1]
                out.append(('it lets go', 0.6, lambda u, put=put, at=at, turn=turn, face=face: put(at, face, turn, touch=1 - ease(u)), lambda u, push=push: push * (1 - ease(u)), 0))
            out.append(('it goes to the middle', max(0.6, 1.5 * abs(at - mid) / 0.2), lambda u, put=put, at=at, turn=turn: put(at + (mid - at) * ease(u), roll=turn * (1 - ease(u))), none, 0))
            out.append(('it leaves the arm', 2.0, lambda u, put=put: put(mid, out=OUT * ease(u)), none, 0))
            if f == 0:
                out.append(('it goes back', 1.2, lambda u, put=put: put(mid, out=OUT, back=BACK * ease(u)), none, 0))

                def turned(u):
                    (x0, R), (x1, _) = self.place(mid, out=OUT, back=BACK), self.place(mid, out=OUT, back=BACK, flip=True)
                    return x0 + (x1 - x0) * ease(u), about(R[:, 1], self.turns * math.pi * ease(u)) @ R
                out.append(('it turns round', self.slow, turned, none, 0))
                out.append(('it comes', 1.2, lambda u: self.place(mid, out=OUT, back=BACK * (1 - ease(u)), flip=True), none, 0))
            else:
                out.append(('it goes back', 1.2, lambda u, put=put: put(mid, out=OUT, back=BACK * ease(u)), none, 0))
        return out

    def ready(self, x, R, watch):
        self.jump(self.d, x, R)
        self.carry(x, R)
        mujoco.mj_forward(self.m, self.d)
        return True

    def wash(self, watch=None):
        parts = self.segments()
        if not self.ready(*parts[0][2](0.0), watch):
            return False
        self.old, self.new = None, None
        for name, seconds, where, push, heading in parts:
            self.where, self.heading = (lambda u, where=where, push=push: (*where(u), push(u))), heading
            if not self.run(name, seconds, watch):
                return False
            last = self.where(1.0)
            self.where = lambda u: last
        return self.leave(watch)

    def leave(self, watch):
        x, R, _ = self.new
        y = x - 0.25 * R[:, 1]                                         # first straight back from the arm
        out = np.array([EDGE - 0.75, y[1] - 0.6, BED + 0.6])
        self.where = lambda u: (x + ease(min(1.0, 2 * u)) * (y - x) + ease(max(0.0, 2 * u - 1)) * (out - y), R, np.zeros(3))
        return self.run('it goes away', 3.0, watch)
