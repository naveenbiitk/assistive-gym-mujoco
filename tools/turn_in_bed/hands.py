"""Ideal hands: padded hands that push the person over (card #379). No robot yet."""
import math

import mujoco
import numpy as np

from foam import Foam
from scene import BED, DT, Bed, PREFIX
from sheet import Sheet

PAD = (0.060, 0.095, 0.035)                                            # half height, half length, thickness of the padding, m
EDGE = 0.025                                                           # m, rounded over this at the rim
PLATE = 0.006


def add_pad(body, name, rgba=(0.20, 0.45, 0.75, 1)):
    """A padded plate on ``body``: front towards its +z, the plate's front at its origin."""
    G = mujoco.mjtGeom
    kw = dict(contype=0, conaffinity=0)
    body.add_geom(name=name + '_plate', type=G.mjGEOM_BOX, size=[PAD[0], PAD[1], PLATE / 2], pos=[0, 0, -PLATE / 2], mass=0.3, rgba=[0.35, 0.37, 0.40, 1], **kw)
    body.add_geom(name=name + '_foam', type=G.mjGEOM_BOX, size=[PAD[0] - 0.005, PAD[1] - 0.005, PAD[2] / 2], pos=[0, 0, PAD[2] / 2], mass=0.05, rgba=list(rgba), **kw)


def pad_foam(m, body, mu=0.5):
    return Foam('pad', [PAD[0], PAD[1], PAD[2], EDGE], 300e3, mu, PAD[2], of=m.body(body).id)


def about_y(psi):
    """The frame of a pad whose front looks up (0) or towards the person's left (90 degrees), its long side along the person."""
    c, s = math.cos(psi), math.sin(psi)
    return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])


def rotvec(R):
    q, v = np.zeros(4), np.zeros(3)
    mujoco.mju_mat2Quat(q, R.ravel())
    mujoco.mju_quat2Vel(v, q, 1.0)
    return v


class Spring:
    """An ideal hand's muscle: draws the body ``of`` to a place, softly, and can push with a given force besides."""

    def __init__(self, m, name):
        self.b = m.body(name).id
        self.x = self.R = None
        self.k, self.c, self.kr, self.cr = np.full(3, 2000.0), 120.0, 60.0, 3.0
        self.extra = np.zeros(3)
        self.f = np.zeros(3)

    def act(self, m, d):
        b = self.b
        w, v = d.cvel[b, :3], d.cvel[b, 3:]
        r = d.xpos[b] - d.subtree_com[m.body_rootid[b]]
        v = v + np.cross(w, r)
        R = d.xmat[b].reshape(3, 3)
        A = self.R                                                      # the stiffness is given in the hand's own directions
        f = A @ (self.k * (A.T @ (self.x - d.xpos[b]))) - self.c * v + self.extra
        t = self.kr * rotvec(self.R @ R.T) - self.cr * w
        self.f = f
        d.xfrc_applied[b, :3] += f
        d.xfrc_applied[b, 3:] += t + np.cross(d.xpos[b] - d.xipos[b], f)


class Push(Bed):
    """Two padded hands push at the shoulder blade and at the buttock. This class knows the person's true place: it only asks what is possible."""
    PHI = math.radians(50)                                             # where on the back: 0 straight under the spine, 90 the side
    RATE = math.radians(8)
    LEVEL = {'top': 0.05, 'low': 0.0}

    def tools(self, s):
        for n in ('top', 'low'):
            b = s.worldbody.add_body(name=n, pos=[-0.9, 0, 1.0], gravcomp=1.0)
            b.add_freejoint()
            b.explicitinertial, b.mass, b.ipos, b.inertia = True, 2.5, [0, 0, -0.02], [0.03, 0.03, 0.03]
            add_pad(b, n)

    def bind(self):
        m = self.m
        self.pads = {n: pad_foam(m, n) for n in ('top', 'low')}
        self.hand = {n: Spring(m, n) for n in ('top', 'low')}
        self.on = {'top': self.root, 'low': self.hips}
        self.force = dict(top=0.0, low=0.0)
        self.felt = dict(top=np.zeros(3), low=np.zeros(3))
        self.goal, self.rate = None, 0.0
        self.park()

    def park(self):
        for i, n in enumerate(('top', 'low')):
            h = self.hand[n]
            h.x, h.R = np.array([-0.9, 0.4 - 0.5 * i, 1.0]), about_y(0.0)
            self.jump(n, h.x, h.R)

    def jump(self, n, x, R):
        q = self.m.jnt_qposadr[self.m.body_jntadr[self.m.body(n).id]]
        a = np.zeros(4)
        mujoco.mju_mat2Quat(a, R.ravel())
        self.d.qpos[q:q + 3], self.d.qpos[q + 3:q + 7] = x, a

    def spot(self, n):
        """The place on the back in the frame of chest or hips: middle of the pad's front and its outward direction."""
        side = -1.0
        out = np.array([side * math.sin(self.PHI), math.cos(self.PHI), 0])
        b = self.on[n]
        k = np.flatnonzero((self.skin.body == b) | ((n == 'top') & np.isin(self.skin.part, ('right_pecs', 'chest'))))
        x = self.skin.x[k] if n != 'top' else self.skin.x[k]
        R = self.d.xmat[b].reshape(3, 3)
        y = (x - self.d.xpos[b]) @ R
        z0 = {'top': 0.05, 'low': float(self.m.body_pos[self.m.body(PREFIX + 'right_thigh').id][2])}[n]
        near = np.abs(y[:, 2] - z0) < 0.08
        far = (y[near] @ out).max()                                    # the outermost skin in that direction
        i = y[near][np.argmax(y[near] @ out)]
        return np.array([i[0], i[1], z0]) , out, far

    def reach(self):
        self.skin.move(self.d)
        self.at = {}
        for n in ('top', 'low'):
            p, out, _ = self.spot(n)
            self.at[n] = p, out

    def place(self, n):
        """Where the pad belongs now."""
        b = self.on[n]
        p, out = self.at[n]
        R = self.d.xmat[b].reshape(3, 3)
        x, o = self.d.xpos[b] + R @ p, R @ out
        psi = math.atan2(-o[0], -o[2])                                 # the pad looks against the skin
        return x, about_y(psi)

    def control(self):
        d, m = self.d, self.m
        for n in ('top', 'low'):
            h = self.hand[n]
            if self.goal is not None:
                x, R = self.place(n)
                h.x, h.R = x - R[:, 2] * PAD[2], R
                b = self.on[n]
                turn = d.cvel[b, 1]                                    # how fast that part turns about the bed's long line
                want = self.rate * min(1.0, max(0.0, (self.goal - math.radians(self.tilt_of(b))) / math.radians(6)))
                self.force[n] = float(np.clip(self.force[n] + DT * 250 * (want - turn), 0, 400))
                h.k = np.array([800.0, 300.0, 0.0])
                h.extra = R[:, 2] * (self.force[n] + 60 * (want - turn))
            h.act(m, d)
            self.felt[n] = self.touch(self.pads[n]).copy()


ROD = 0.30                                                             # m, half length of the rod in the sheet's edge


class Pull(Bed):
    """One ideal hand pulls the turning sheet by the rod in its edge. ``LEAN``: direction of the pull, 0 straight up, 90 degrees flat over the person to their left."""
    LEAN = math.radians(35)

    def tools(self, s):
        b = s.worldbody.add_body(name='rod', pos=[-0.35, 0.3, BED + 0.02], gravcomp=1.0)
        b.add_freejoint()
        b.explicitinertial, b.mass, b.ipos, b.inertia = True, 2.0, [0, 0, 0], [0.08, 0.02, 0.08]
        b.add_geom(name='rod', type=mujoco.mjtGeom.mjGEOM_CAPSULE, size=[0.010, 0, 0], fromto=[0, -ROD, 0, 0, ROD, 0], contype=0, conaffinity=0, rgba=[0.85, 0.35, 0.15, 1])

    def bind(self):
        self.rod = Spring(self.m, 'rod')
        self.sheet, self.goal, self.rate, self.f = None, None, 0.0, 0.0
        self.pull = np.zeros(3)

    def lay_sheet(self):
        d = self.d
        self.skin.move(d)
        top, low = d.xpos[self.root][1] + 0.16 * self.who['height'], d.geom_xpos[self.m.geom(PREFIX + 'hips').id][1] - 0.08
        self.mid = (top + low) / 2
        q = self.m.jnt_qposadr[self.m.body_jntadr[self.m.body('rod').id]]
        x = np.array([-0.36, self.mid, BED + 0.02])
        d.qpos[q:q + 7] = [*x, 1, 0, 0, 0]
        mujoco.mj_forward(self.m, d)
        self.sheet = Sheet(self.m, self.skin, self.m.body('rod').id, ROD, low, top, mu=self.who['mu'])
        self.sheet.lay(d, self.press, 0.05)
        self.rod.x, self.rod.R = x, np.eye(3)
        self.rod.k[:] = 3000

    def control(self):
        if self.sheet is None:
            return
        d, r = self.d, self.rod
        if self.goal is not None:
            turn = d.cvel[self.root, 1]
            want = self.rate * min(1.0, max(0.0, (self.goal - math.radians(self.tilt)) / math.radians(6)))
            self.f = float(np.clip(self.f + DT * 250 * (want - turn), 0, 500))
            u = np.array([math.sin(self.LEAN), 0, math.cos(self.LEAN)])
            r.k = np.array([300.0, 3000.0, 300.0]) * 0
            r.k[1] = 3000
            r.x = d.xpos[r.b].copy()
            r.x[1] = self.mid
            r.extra = u * (self.f + 60 * (want - turn))
            v = d.cvel[r.b, 3:]
        self.pull = self.sheet.act(d, self.press)
        r.act(self.m, d)
