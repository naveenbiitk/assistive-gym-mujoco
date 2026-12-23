"""How the hands help. They hold the belt's two side handles and know three things: where their own hands are, how hard they pull, and how much higher the
handles are when this person stands (from the length of the legs). Nobody tells them how strong the person is or what the person is about to do.

'none'    nobody helps
'up'      pull straight up, always as hard as allowed
'lead'    the hands go their own way, forward and then up, at a set speed, stiff
'ours'    see ``Ours``
"""
import mujoco
import numpy as np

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
        self.rise = s.wish.z1 - s.wish.z0 + more.get('height_error', 0.0)
        self.weight = s.will.weight                                    # a scale in the seat or a nurse's note; +-5 % does not matter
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
        dt = 0.002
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
        T, ahead = self.more.get('time', 3.0), self.more.get('ahead', 0.36)
        u = np.clip((t - 0.5) / T, 0, 1)
        q = self.p0 + np.array([0, -ahead, 0]) * smooth(u / 0.7) + np.array([0, 0, self.rise]) * smooth((u - 0.3) / 0.7)
        return 3000 * (q - p) - 250 * v


class Ours(Hands):
    """Gives as much help as is missing, and no more.

    Forward first: a light pull brings the hips towards the feet. Then up: the pull grows as long as the person does not come up at ``speed``, and shrinks when they
    come up faster by themselves. Along the way the hands keep the belt over the feet, as far forward as it is when people stand up by themselves (``PATH``), so they
    hold the person against falling to the front and back. Each side gets more when it hangs lower. When the person drops, the hands hold on."""
    PATH = ((0.0, 0.17), (0.3, 0.13), (0.6, 0.085), (1.0, 0.045))      # share of the way up -> how far behind the middle of the feet the handles are, m

    def start(self):
        self.lift, self.on, self.high = 0.0, False, 0.0
        self.feet = self.s.wish.mid[1] + self.more.get('feet_error', 0.0)      # seen by a camera

    def want(self, t, p, v, dt):
        g, W = self.more.get, self.weight
        z, vz = p[:, 2].mean() - self.p0[:, 2].mean(), v[:, 2].mean()
        h = np.clip(z / self.rise, 0, 1.1)
        self.high = max(self.high, h)
        aim = self.feet + np.interp(h, *zip(*self.PATH))
        y0 = self.p0[:, 1].mean()
        u = smooth((t - 0.2) / g('forward', 1.3))
        y = y0 + (aim - y0) * u
        f = np.zeros((2, 3))
        cap, brake = g('level', 0.12) * W / 2, g('brake', 0.25) * W / 2      # forward is a light pull, holding back may be firm
        v_want = np.clip(3 * (y - p[:, 1]), -0.25, 0.25)
        f[:, 1] = np.clip(g('ky', 600) * (v_want - v[:, 1]), -cap, brake)
        f[:, 0] = np.clip(-600 * (p[:, 0].mean()) - 100 * v[:, 0].mean(), -0.03 * W, 0.03 * W)
        # up
        if t > g('go', 1.0):
            speed = g('speed', 0.16) * np.clip((1.0 - h) / 0.15, 0, 1)
            short = speed - vz
            if h > 0.95:
                self.lift = max(self.lift - g('ease', 0.10) * W * dt, 0.0)
            else:
                self.lift += np.clip(g('ki', 2.0) * short, -0.5, g('grow', 0.25)) * W * dt
            self.lift = np.clip(self.lift, 0, 2 * self.top)
        drop = max(-vz, 0) * g('hold', 1500) if self.high > 0.1 else 0.0
        lift = self.lift + drop + (max(self.high - 0.03 - h, 0) * 3000 if self.high > 0.5 else 0.0)
        tilt = np.clip((p[0, 2] - self.p0[0, 2]) - (p[1, 2] - self.p0[1, 2]), -0.05, 0.05)
        part = np.clip(0.5 + np.array([-1, 1]) * g('tilt', 6) * tilt, 0.2, 0.8)
        f[:, 2] = lift * part
        return f


WAYS = dict(none=Hands, up=Up, lead=Lead, ours=Ours)
