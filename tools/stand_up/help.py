"""How the hands help. They hold the belt's two side handles and know three things: where their own hands are, how hard they pull, and how much higher the
handles are when this person stands (from the length of the legs). Nobody tells them how strong the person is or what the person is about to do.

'none'    nobody helps
'up'      pull straight up, always as hard as allowed
'lead'    the hands go their own way, forward and then up, at a set speed, stiff
'ours'    see ``Ours``
"""
import mujoco
import numpy as np

from scene import DT

HANDS = (0, 3)                                                         # right side, left side
TOP = 0.50                                                             # most pull, both hands together, as a share of the body weight


def smooth(u):
    u = np.clip(u, 0, 1)
    return u * u * (3 - 2 * u)


class Hands:
    """Common to all ways: a pull with a limit per hand and a limit on how fast it changes."""

    def __init__(self, s, **more):
        self.s, self.more = s, more
        self.p0 = self.at()[0]
        seen = s.who.get('seen') or dict(feet=0.0, rise=0.0, weight=1.0)
        self.rise = s.wish.z1 - s.wish.z0 + seen['rise'] + more.get('rise_error', 0.0)
        self.weight = s.will.weight * seen['weight']
        self.feet = s.wish.mid[1] + seen['feet'] + more.get('feet_error', 0.0)      # seen by a camera
        self.top = more.get('top', TOP) * self.weight / 2
        self.v, self.t0 = np.zeros((2, 3)), s.t0
        self.f = np.zeros((2, 3))
        self.start()

    def at(self):
        """Where the two hands are, and how fast they move. The robot knows both from its own joints."""
        s = self.s
        if s.robot is not None:
            return s.robot.tips()
        p, v, o = [], [], np.zeros(6)
        for n in HANDS:
            p.append(s.point(n))
            mujoco.mj_objectVelocity(s.m, s.d, mujoco.mjtObj.mjOBJ_XBODY, s.handle[n], o, 0)
            v.append(o[3:] + np.cross(o[:3], p[-1] - s.d.xpos[s.handle[n]]))
        return np.array(p), np.array(v)

    def start(self):
        pass

    def __call__(self, s):
        dt = DT
        p, v = self.at()
        self.v += (v - self.v) * 0.3                                   # a sensor's lag, 5 ms
        f = self.want(s.d.time - self.t0, p, self.v, dt)
        size = np.linalg.norm(f, axis=1, keepdims=True)
        f = f * np.minimum(1, self.top / np.maximum(size, 1e-9))
        self.f += np.clip(f - self.f, -self.more.get('rate', 1500) * dt, self.more.get('rate', 1500) * dt)
        s.pull[list(HANDS)] = self.f

    def want(self, t, p, v, dt):
        return np.zeros((2, 3))


class Up(Hands):
    """Straight up with all the force there is, until the person stands."""

    def want(self, t, p, v, dt):
        u = smooth((t - 0.8) / 1.0)
        left = self.p0[:, 2] + self.rise - p[:, 2]
        f = np.zeros((2, 3))
        f[:, 2] = u * np.clip(self.top * np.clip(left / 0.06, 0, 1) - 150 * v[:, 2], 0, None)
        return f


class Lead(Hands):
    """The hands lead along a way of their own: forward, then up, in ``time`` seconds, like a stiff machine."""

    def want(self, t, p, v, dt):
        T, ahead = self.more.get('time', 3.0), self.feet + 0.045 - self.p0[:, 1].mean()      # ends over the feet
        u = np.clip((t - 0.5) / T, 0, 1)
        q = self.p0 + np.array([0, ahead, 0]) * smooth(u / 0.7) + np.array([0, 0, self.rise]) * smooth((u - 0.3) / 0.7)
        return 3000 * (q - p) - 250 * v


class Ours(Hands):
    """Gives as much help as is missing, and no more.

    Forward first: a light pull brings the hips towards the feet. Then up: the pull grows as long as the person does not come up at ``speed``, and shrinks when they
    come up faster by themselves. Along the way the hands keep the belt over the feet, as far forward as it is when people stand up by themselves (``PATH``), so they
    hold the person against falling to the front and back. Each side gets more when it hangs lower. When the person drops, the hands hold on, harder than they ever help.
    When it does not work out, the robot says so and lets the person down on the seat, slowly (``back``)."""
    PATH = ((0.0, 0.17), (0.3, 0.13), (0.6, 0.085), (1.0, 0.045))      # share of the way up -> how far behind the middle of the feet the handles are, m

    def start(self):
        self.lift, self.high, self.stuck, self.back, self.mark, self.last, self.hangs, self.slow = 0.0, 0.0, 0.0, None, 0.0, 0.0, 0.0, np.zeros(2)
        self.calm = 0.0
        self.normal, self.catch = self.top, max(self.more.get('catch', 0.8) * self.weight / 2, self.top)

    def want(self, t, p, v, dt):
        g, W = self.more.get, self.weight
        z, vz = p[:, 2].mean() - self.p0[:, 2].mean(), v[:, 2].mean()
        h = np.clip(z / self.rise, 0, 1.1)
        self.high = max(self.high, h)
        if h > self.mark + 0.03 or h > 0.9 and self.lift < 0.2 * W or self.high < 0.1:      # when the person last got further up
            self.mark, self.last = max(self.mark, h), t
        self.calm += (vz - self.calm) * dt / g('lag', 0.1)               # a trembling person must not look like one who rises
        self.slow += np.array([vz - self.slow[0], self.f[:, 2].sum() / W - self.slow[1]]) * dt / 0.3
        hangs = self.high > 0.3 and self.slow[1] > 0.38 and self.slow[0] < 0.04      # the belt may have slid up: the hands' height alone does not show that the person sank
        self.hangs = max(self.hangs + (dt if hangs else -dt), 0.0)
        self.stuck = self.stuck + dt if self.lift > 1.9 * self.normal and h < 0.5 and vz < 0.02 else 0.0
        if self.back is None and g('sit_back', 1) and (z < g('off', -0.035) or self.stuck > 2.5 or t - self.last > g('wait', 3.0) or self.hangs > g('hangs', 1.5) or t > 9 and h < 0.5):
            self.back = (t, h, p[:, 1].mean())
            self.s.wish.told = t + self.t0 - self.s.wish.start         # the robot speaks
        self.top = self.catch if self.back or vz < -0.08 and self.high > 0.1 else self.normal
        y0 = self.p0[:, 1].mean()
        if self.back:
            y = y0 + (self.back[2] - y0) * (1 - smooth((t - self.back[0]) / (1.5 if self.back[1] > 0.1 else 0.6)))      # first over the seat again, then down
        else:
            y = y0 + (self.feet + np.interp(h, *zip(*self.PATH)) - y0) * smooth((t - 0.2) / g('forward', 1.3))
        f = np.zeros((2, 3))
        cap, brake = g('level', 0.08) * W / 2, g('brake', 0.25) * W / 2      # forward is a light pull, holding back may be firm
        f[:, 1] = np.clip(g('ky', 600) * (np.clip(3 * (y - p[:, 1]), -0.25, 0.25) - v[:, 1]), -cap, brake)
        f[:, 0] = np.clip(-600 * (p[:, 0].mean()) - 100 * v[:, 0].mean(), -0.03 * W, 0.03 * W)
        if self.back:                                                  # down at 0.12 m/s, but not in front of the seat
            over = p[:, 1].mean() > y0 - 0.06
            down = 0.12 if h > 0.5 or over else -0.10 if z < 0.01 else 0.0      # slid off the front of the seat: up a little first
            self.lift += np.clip(4.0 * (-down - vz), -0.4, 2.0) * W * dt if h > 0.03 or not over else -0.5 * W * dt
        elif t > g('go', 1.0):
            fixed = g('told', 0) and max(1.15 - self.s.wish.can, 0.0) or g('fixed', 0)      # for comparison: a lift that does not depend on how it goes
            short = g('speed', 0.12) * np.clip((1.0 - h) / 0.15, 0, 1) - self.calm
            if h > 0.95:
                self.lift = self.lift - g('ease', 0.10) * W * dt
            elif fixed:
                self.lift = min(self.lift + 0.25 * W * dt, fixed * W)
            else:
                self.lift += np.clip((g('ki', 2.0) if short > 0 else g('fall', 5.0)) * short, -0.6, g('grow', 0.15)) * W * dt
        self.lift = np.clip(self.lift, 0, 2 * (self.catch if self.back else self.normal))
        drop = max(-vz - (0.12 if self.back else 0), 0) * g('hold', 1500) if self.high > 0.1 else 0.0
        lift = self.lift + drop + (max(self.high - 0.03 - h, 0) * 3000 if self.high > 0.5 and not self.back else 0.0)
        tilt = np.clip((p[0, 2] - self.p0[0, 2]) - (p[1, 2] - self.p0[1, 2]), -0.05, 0.05)
        f[:, 2] = lift * np.clip(0.5 + np.array([-1, 1]) * g('tilt', 6) * tilt, 0.2, 0.8)
        return f


WAYS = dict(none=Hands, up=Up, lead=Lead, ours=Ours)
