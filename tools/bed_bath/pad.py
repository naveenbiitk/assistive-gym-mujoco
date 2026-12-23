"""For comparison: an ideal hand that strokes the arm with a flat, soft sponge instead of a gripper that hugs it (card #362).

The sponge is 8 cm across and 3.5 cm along the arm. It is pressed on with a steady force and goes from the wrist to the armpit and back, three times on every line; the lines
lie side by side round the arm. ``lying``: the arm stays on the bed, nobody lifts it (so far the usual way in the gym). Otherwise it is lifted just like for the gripper.
"""
import math

import mujoco
import numpy as np

import hands
from hands import GENTLE, TICK, ease
from scene import BED, EDGE, SETTLE, frame

PUSH = 4.4                                                             # N
FRONT = np.array([0, PUSH, 0])
ACROSS, ALONG, PITCH, BALL, SINK = 7, 3, 0.012, 0.008, 0.02            # the sponge's face: balls on springs
SPRING = 35.0                                                          # N/m, of each ball
AWAY = 0.06                                                            # m: between two lines the sponge leaves the skin this far
CLOSE = 0.015                                                          # m: so far above the skin it goes along the arm
LINES, PASSES = 6, 3
CORRECT, FAR = 0.30, 0.035                                             # s and m: how fast and how far the carrier goes after the force that it feels
GIVE = 0.10                                                            # s: and faster where it presses too hard


def sponge(p, name, at, n, rub):
    """A soft face at ``at`` that looks along ``n`` (in the tool's x-y plane): balls on springs on a stiff back."""
    side = np.cross(n, [0, 0, 1.0])
    size = np.abs(side) * ACROSS * PITCH / 2 + np.abs(n) * 0.004 + np.array([0, 0, ALONG * PITCH / 4])                             # the sponge sticks out beyond its back, so that a tilted one does not press with the back's edge
    p.add_geom(name='pad/%s_back' % name, type=mujoco.mjtGeom.mjGEOM_BOX, pos=at - n * (SINK + 0.006), size=size, mass=0.05, contype=2, conaffinity=1, rgba=[0.3, 0.33, 0.38, 1])
    for i in range(ACROSS):
        for j in range(ALONG):
            k = 'pad/%s%d_%d' % (name, i, j)
            b = p.add_body(name=k, pos=at - n * BALL + side * (i - (ACROSS - 1) / 2) * PITCH + np.array([0, 0, (j - (ALONG - 1) / 2) * PITCH]), gravcomp=1.0)
            b.add_joint(name=k, type=mujoco.mjtJoint.mjJNT_SLIDE, axis=n, stiffness=[SPRING, 0, 0], damping=[0.6, 0, 0], range=[-SINK, 0.002], limited=True)
            b.add_geom(name=k, type=mujoco.mjtGeom.mjGEOM_SPHERE, size=[BALL, 0, 0], mass=0.002, contype=4, conaffinity=1, friction=[rub, 0.005, 0.0001], rgba=[0.55, 0.78, 0.95, 1])


class Pad(hands.Hug):
    lying = False
    speed = 0.12
    more, presses = 0.0, 0.0

    def add_washer(self, s):
        self.shape = None
        f = self.carrier(s, 'washer', self.AT, [0.03, 0.01, 0.03])
        self.soft_mount(f)
        p = s.body('palm')
        sponge(p, 'a', np.zeros(3), np.array([0, 1.0, 0]), self.who['rub'])

    def bind_washer(self):
        m = self.m
        self.palm = m.body('palm').id
        self.bind_carrier()
        self.mount = [m.joint('mount_' + k).qposadr[0] for k in ('s0', 's1', 's2', 't0', 't1', 't2')]
        for g in range(m.ngeom):
            n = m.geom(g).name
            self.is_tool[g] |= n.startswith('pad/')
            self.cloth_geom[g] = n.startswith('pad/') and not n.endswith('_back')
        self.old, self.new, self.tick, self.where, self.press = None, None, 0, None, 0.0
        self.toolgeoms = [g for g in range(m.ngeom) if self.is_tool[g]]
        self.trunk = [g for g in range(m.ngeom) if self.is_human[g] and not self.is_arm[g] and g not in (self.gh, self.gw)]
        if self.lying:
            self.SIDE = np.array([-0.35, 0, 1.0])
            self.trunk = self.trunk + [m.geom('bed').id]

    def place(self, along, back=0.0, roll=0.0):
        s, P, T, r = self.line(*self.seen())
        c, t = (np.array([np.interp(along, s, A[:, i]) for i in range(3)]) for A in (P, T))
        R = frame(t, -self.SIDE) @ np.array([[math.cos(roll), -math.sin(roll), 0], [math.sin(roll), math.cos(roll), 0], [0, 0, 1]])
        return c - R[:, 1] * (float(np.interp(along, s, r)) + back), R

    def control(self, u):
        hands.Lifted.control(self, u)
        if self.where is None:
            return
        if self.tick % TICK == 0:
            self.old, self.new = self.new, self.where(u)
        q = (self.tick % TICK + 1) / TICK
        (x0, R0, p0), (x1, R1, p1) = self.old or self.new, self.new
        R = R0 + q * (R1 - R0)
        R = frame(R[:, 2], R[:, 1])
        p, dt = p0 + q * (p1 - p0), self.m.opt.timestep
        want = float(np.linalg.norm(p))
        if want > 1e-6:                                                # pressed on through the soft mount; a force sensor in it tells how hard, and the carrier slowly corrects
            n = p / want
            f = -GENTLE * self.d.qpos[self.mount[:3]]
            self.presses = felt = math.copysign(np.linalg.norm(f), f @ n)                                                               # all of it, also what the sponge drags and what pushes along the arm
            self.more = min(FAR, max(-FAR, self.more + (want - felt) / GENTLE * dt / (CORRECT if felt < want else GIVE)))
            p = p / GENTLE + self.more * n
        else:
            self.more *= 1 - dt / CORRECT
        self.carry(x0 + q * (x1 - x0) + R @ p, R)
        self.tick += 1
        if u >= 1.0:                                                   # and there it stays
            last = self.where(1.0)
            self.where = lambda _: last

    def reach(self, roll, lo, hi):
        """From where to where along the arm the sponge can go on this line without coming nearer than 5 mm to the trunk or the bed."""
        k = mujoco.MjData(self.m)
        k.qpos[:] = self.d.qpos
        k.qpos[self.mount] = 0
        pair = np.zeros(6)

        def free(s):
            x, R = self.place(s, 0.0, roll)
            for up in (0.0, 0.03, 0.06, 0.09, 0.12, 0.16, 0.20, 0.25) if self.lying else (0.0,):                                         # on the bed it comes down from above
                self.jump(k, x + np.array([0, 0, up]), R)
                mujoco.mj_kinematics(self.m, k)
                if min(mujoco.mj_geomDistance(self.m, k, a, b, 0.05, pair) for a in self.toolgeoms for b in self.trunk) < 0.005:
                    return False
            return True
        ok = [s for s in np.arange(lo, hi, 0.01) if free(s)]
        return (min(ok), max(ok)) if ok else None

    def above(self, u, a, b):
        """Between two lines, ``a`` and ``b`` (place along the arm, turn about it): away from the skin, round, and back. On the bed it goes up and comes down again; round the
        lifted arm it goes back to the forearm close above the skin and turns there, far from the trunk."""
        (p, v), (q, w) = a, b
        up, there, down = ease(min(1.0, 3 * u)), ease(float(np.clip(3 * u - 1, 0, 1))), ease(max(0.0, 3 * u - 2))
        if self.lying:
            x, R = self.place(p + (q - p) * there, 0.004, v + (w - v) * there)
            return x + np.array([0, 0, 0.25]) * (up - down), R
        mid = 0.03 + 0.4 * np.linalg.norm(self.seen()[1] - self.seen()[2])
        return self.place(p + (mid - p) * up + (q - mid) * down, CLOSE + (AWAY - CLOSE) * (ease(max(0.0, 2 * up - 1)) - ease(min(1.0, 2 * down))), v + (w - v) * there)

    def wash(self, watch=None):
        S, E, W = self.seen()
        lo, hi = self.FROM, np.linalg.norm(E - W) + 0.03 + np.linalg.norm(S - E) - self.armpit
        rolls = np.arange(LINES) * 2 * math.pi / LINES if not self.lying else np.radians([-90, -60, -30, 0, 30, 60, 90])
        off, none, last = 0.004 if self.lying else CLOSE, np.zeros(3), None
        for roll in rolls:
            ends = self.reach(roll, lo, hi)                            # the arm on the bed may have rolled a little in the meantime
            if ends is None or ends[1] - ends[0] < 0.05:
                continue
            here = ends[0], roll
            if last is None:
                x, R = self.above(0.5, here, here)
                self.jump(self.d, x, R)
                self.old, self.new = None, (x, R, none)
                self.carry(x, R)
                mujoco.mj_forward(self.m, self.d)
            self.where = lambda u: (*self.above(u if last else 0.5 + 0.5 * u, last or here, here), none)
            if not self.run('it goes to the next line', 3.0, watch):
                return False
            self.where = lambda u: (*self.place(ends[0], off * (1 - ease(u)), roll), FRONT * u)
            if not self.run('it touches', 0.6, watch):
                return False
            pts = [ends[0] if n % 2 == 0 else ends[1] for n in range(PASSES + 1)]
            for n, (p, q) in enumerate(zip(pts, pts[1:])):
                self.heading = 1 if q > p else -1
                self.where = lambda u: (*self.place(p + (q - p) * ease(u), 0.0, roll), FRONT)
                if not self.run('stroke %d' % n, max(0.8, 1.3 * abs(q - p) / self.speed), watch):
                    return False
            self.heading, last = 0, (pts[-1], roll)
            self.where = lambda u: (*self.place(last[0], off * ease(u), roll), FRONT * (1 - u))
            if not self.run('it leaves', 0.6, watch):
                return False
        end = (self.FROM + 0.05, 0.0 if self.lying else 2 * math.pi)   # and at last back to the side it came from
        self.where = lambda u: (*self.above(0.67 * u, last, end), none)
        if not self.run('it goes away', 2.0, watch):
            return False
        x, R, _ = self.new
        out = np.array([EDGE - 0.45, x[1] - 0.3, max(x[2], BED + 0.5)])
        self.where = lambda u: (x + ease(u) * (out - x), R, none)
        return self.run('it goes away', 1.5, watch)

    def go(self, watch=None):
        if not self.lying:
            return super().go(watch)
        ok = self.run('the arm lies', SETTLE, watch) and self.wash(watch)
        return dict(ok=ok, why=self.why, **self.score())


class PadLying(Pad):
    lying = True
