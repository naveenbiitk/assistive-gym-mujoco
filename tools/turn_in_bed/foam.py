"""Soft things a lying person touches: mattress, pillow, padded hands, wedge (card #379).

MuJoCo's own contact between a round limb and a flat bed acts at one or two points, so it says nothing about the pressure on the skin. Here the skin of the whole body is
covered with small patches (about 2.5 cm wide), and every patch feels the foam under it by itself, like the cells of a pressure mat ("elastic foundation"). The deeper a patch
is pressed in, the harder the foam pushes back; sideways it holds by friction, with real sticking (each patch remembers where it stuck). The sums go to MuJoCo as forces on the
limbs, before every step. Everything else (limbs, joints, limb on limb, robots) is MuJoCo's.
"""
import math

import mujoco
import numpy as np
from scipy.spatial import ConvexHull

G = mujoco.mjtGeom
MMHG = 133.322                                                         # Pa
CELL = 0.025                                                           # m, about the width of one patch


# ----------------------------------------------------------------- patches on the surface of a shape
def dense(m, g):
    """Many points on geom ``g``, evenly spread: points, outward normals, area of each, in the geom's frame."""
    t, s = m.geom_type[g], m.geom_size[g]
    n = 6000
    k = np.arange(n) + 0.5
    z, a = 1 - 2 * k / n, math.pi * (1 + 5 ** 0.5) * k
    ball = np.c_[np.sqrt(1 - z ** 2) * np.cos(a), np.sqrt(1 - z ** 2) * np.sin(a), z]
    if t == G.mjGEOM_SPHERE:
        return ball * s[0], ball, np.full(n, 4 * math.pi * s[0] ** 2 / n)
    if t == G.mjGEOM_ELLIPSOID:
        p = ball * s[:3]
        w = ball / s[:3]
        stretch = np.linalg.norm(w, axis=1) * np.prod(s[:3])          # area of the ball's patch on the ellipsoid
        return p, w / np.linalg.norm(w, axis=1)[:, None], 4 * math.pi / n * stretch
    if t == G.mjGEOM_CAPSULE:
        r, h = s[:2]
        caps = ball * r + np.c_[np.zeros((n, 2)), np.sign(ball[:, 2]) * h]
        c = 2 * math.pi * r * 2 * h
        q = max(100, int(6000 * c / (4 * math.pi * r * r)))
        k = np.arange(q) + 0.5
        a = 2 * math.pi * ((k * 0.6180339887498949) % 1)
        side = np.c_[np.cos(a), np.sin(a), np.zeros(q)]
        return (np.r_[caps, side * r + np.c_[np.zeros((q, 2)), (2 * k / q - 1) * h]], np.r_[ball, side],
                np.r_[np.full(n, 4 * math.pi * r * r / n), np.full(q, c / q)])
    assert t == G.mjGEOM_MESH, t
    i = m.geom_dataid[g]
    v = m.mesh_vert[m.mesh_vertadr[i]:m.mesh_vertadr[i] + m.mesh_vertnum[i]].astype(float)
    hull = ConvexHull(v)
    P, N, A = [], [], []
    for tri, eq in zip(hull.simplices, hull.equations):
        p, q, r = v[tri]
        area = 0.5 * np.linalg.norm(np.cross(q - p, r - p))
        n = max(1, int(area / (CELL / 5) ** 2))
        k = np.arange(n) + 0.5
        u, w = np.sqrt(k / n), (k * 0.6180339887498949) % 1
        P.append((1 - u)[:, None] * p + (u * (1 - w))[:, None] * q + (u * w)[:, None] * r)
        N.append(np.tile(eq[:3], (n, 1)))
        A.append(np.full(n, area / n))
    return np.concatenate(P), np.concatenate(N), np.concatenate(A)


def inside(m, d, g, x):
    """Which of the world points ``x`` lie inside geom ``g``."""
    y = (x - d.geom_xpos[g]) @ d.geom_xmat[g].reshape(3, 3)
    t, s = m.geom_type[g], m.geom_size[g]
    if t == G.mjGEOM_SPHERE:
        return np.linalg.norm(y, axis=1) < s[0] - 1e-4
    if t == G.mjGEOM_CAPSULE:
        y[:, 2] -= np.clip(y[:, 2], -s[1], s[1])
        return np.linalg.norm(y, axis=1) < s[0] - 1e-4
    if t == G.mjGEOM_ELLIPSOID:
        return np.linalg.norm(y / s[:3], axis=1) < 1 - 1e-3
    i = m.geom_dataid[g]
    v = m.mesh_vert[m.mesh_vertadr[i]:m.mesh_vertadr[i] + m.mesh_vertnum[i]].astype(float)
    eq = ConvexHull(v).equations
    return (y @ eq[:, :3].T + eq[:, 3] < -1e-4).all(axis=1)


try:
    from numba import njit                                             # about eight times as fast; without it the same lines run as plain Python
except ImportError:
    def njit(**_):
        return lambda f: f


@njit(cache=True)
def _move(xpos, xmat, body, at, out, x, nrm):
    for i in range(len(body)):
        b = body[i]
        for r in range(3):
            x[i, r] = xpos[b, r] + xmat[b, 3 * r] * at[i, 0] + xmat[b, 3 * r + 1] * at[i, 1] + xmat[b, 3 * r + 2] * at[i, 2]
            nrm[i, r] = xmat[b, 3 * r] * out[i, 0] + xmat[b, 3 * r + 1] * out[i, 1] + xmat[b, 3 * r + 2] * out[i, 2]


@njit(cache=True)
def _push(xfrc, xipos, b, x, f0, f1, f2):
    r0, r1, r2 = x[0] - xipos[b, 0], x[1] - xipos[b, 1], x[2] - xipos[b, 2]
    xfrc[b, 0] += f0
    xfrc[b, 1] += f1
    xfrc[b, 2] += f2
    xfrc[b, 3] += r1 * f2 - r2 * f1
    xfrc[b, 4] += r2 * f0 - r0 * f2
    xfrc[b, 5] += r0 * f1 - r1 * f0


@njit(cache=True)
def _height(kind, q, x, y):
    """How high the foam's surface is at (x, y), in its own frame; -1e9: no foam there."""
    if kind == 0:                                                      # flat: half width, half length, height
        return q[2] if abs(x) < q[0] and abs(y) < q[1] else -1e9
    if kind == 1:                                                      # a pillow: middle x, y, half sizes x, y, foot, height
        a, b = ((x - q[0]) / q[2]) ** 2, ((y - q[1]) / q[3]) ** 2
        u = (1 - a * a) * (1 - b * b) if a < 1 and b < 1 else 0.0
        return q[4] + q[5] * math.sqrt(u) if u > 0 else -1e9
    a, b = max(0.0, (abs(x) if kind == 2 else x) - q[0] + q[3]), max(0.0, abs(y) - q[1] + q[3])
    if kind == 2:                                                      # a pad with rounded rims: half sizes x, y, height, radius of the rim
        return q[2] - (a * a + b * b) / (2 * q[3]) if abs(x) < q[0] and abs(y) < q[1] else -1e9
    return q[2] - (a * a + b * b) / (2 * q[3]) if 0 < x < q[0] and abs(y) < q[1] else -1e9                 # 3: a slope that begins at x = 0


@njit(cache=True)
def _act(kind, q, k, mu, thick, lag, hold, dt, o, R, cvel_of, com_of, of, first, x, nrm, area, body, cvel, com, xipos, xfrc, slip, p_out, f_out, total):
    total[:] = 0.0
    y, v, n = np.zeros(3), np.zeros(3), np.zeros(3)
    for i in range(first[0], first[1]):
        p_out[i] = 0.0
        nz = R[0, 2] * nrm[i, 0] + R[1, 2] * nrm[i, 1] + R[2, 2] * nrm[i, 2]
        if nz > -0.02:                                                 # it looks away from the foam
            slip[i, 0] = slip[i, 1] = 0.0
            continue
        dx0, dx1, dx2 = x[i, 0] - o[0], x[i, 1] - o[1], x[i, 2] - o[2]
        for r in range(3):
            y[r] = R[0, r] * dx0 + R[1, r] * dx1 + R[2, r] * dx2
        c = _height(kind, q, y[0], y[1]) - y[2]
        if c <= 0 or c > 1.5 * thick:
            slip[i, 0] = slip[i, 1] = 0.0
            continue
        b = body[i]
        r0, r1, r2 = x[i, 0] - com[b, 0], x[i, 1] - com[b, 1], x[i, 2] - com[b, 2]
        w0 = cvel[b, 3] + cvel[b, 1] * r2 - cvel[b, 2] * r1
        w1 = cvel[b, 4] + cvel[b, 2] * r0 - cvel[b, 0] * r2
        w2 = cvel[b, 5] + cvel[b, 0] * r1 - cvel[b, 1] * r0
        if of >= 0:                                                    # relative to the moving foam
            r0, r1, r2 = x[i, 0] - com_of[0], x[i, 1] - com_of[1], x[i, 2] - com_of[2]
            w0 -= cvel_of[3] + cvel_of[1] * r2 - cvel_of[2] * r1
            w1 -= cvel_of[4] + cvel_of[2] * r0 - cvel_of[0] * r2
            w2 -= cvel_of[5] + cvel_of[0] * r1 - cvel_of[1] * r0
        for r in range(3):
            v[r] = R[0, r] * w0 + R[1, r] * w1 + R[2, r] * w2
        firm = k * min(1.0, max(0.05, y[0] * q[4])) if kind == 3 else k
        p = firm * c / max(1 - c / thick, 0.15) * min(2.0, max(0.0, 1 - lag * v[2]))
        s0, s1 = slip[i, 0] + v[0] * dt, slip[i, 1] + v[1] * dt         # how far it is held away from where it stuck
        t0, t1 = hold * (s0 + 0.01 * v[0]), hold * (s1 + 0.01 * v[1])   # with a little drag, so that it does not swing
        size = math.sqrt(t0 * t0 + t1 * t1)
        if size > mu * p:                                              # it slips
            g = mu * p / max(size, 1e-12)
            t0, t1 = t0 * g, t1 * g
            s0, s1 = t0 / hold, t1 / hold
        slip[i, 0], slip[i, 1] = s0, s1
        a = area[i] * -nz                                              # the patch as large as the foam sees it
        f0, f1, f2 = -t0 * a, -t1 * a, p * a
        g0 = R[0, 0] * f0 + R[0, 1] * f1 + R[0, 2] * f2
        g1 = R[1, 0] * f0 + R[1, 1] * f1 + R[1, 2] * f2
        g2 = R[2, 0] * f0 + R[2, 1] * f1 + R[2, 2] * f2
        p_out[i] = p
        f_out[i, 0], f_out[i, 1], f_out[i, 2] = g0, g1, g2
        total[0] += g0
        total[1] += g1
        total[2] += g2
        _push(xfrc, xipos, b, x[i], g0, g1, g2)
        if of >= 0:                                                    # and back on the body that carries the foam
            _push(xfrc, xipos, of, x[i], -g0, -g1, -g2)


class Patches:
    """Patches of any body, given one by one: used for the wedge's underside."""

    def __init__(self, m, body, at, out, area):
        n = len(at)
        self.finish(m, np.full(n, body), np.asarray(at, float), np.tile(np.asarray(out, float), (n, 1)), np.full(n, float(area)))

    def finish(self, m, body, at, out, area):
        self.body, self.at, self.out, self.area = body.astype(np.int64), np.ascontiguousarray(at), np.ascontiguousarray(out), area
        self.n, self.root = len(body), m.body_rootid.copy()
        self.x, self.nrm = np.zeros((self.n, 3)), np.zeros((self.n, 3))

    def move(self, d):
        """Where the patches are now, and which way they look."""
        _move(d.xpos, d.xmat, self.body, self.at, self.out, self.x, self.nrm)
        return self.x

    def speed(self, d, i):
        """Velocity of the patches ``i`` (``move`` first). MuJoCo's cvel is given at the middle of the body's whole tree."""
        b = self.body[i]
        w, v, r = d.cvel[b, :3], d.cvel[b, 3:], self.x[i] - d.subtree_com[self.root[b]]
        return v + np.cross(w, r)

    def push(self, d, i, f):
        """Give the forces ``f`` on the patches ``i`` to MuJoCo. Adds to ``xfrc_applied``."""
        for k, g in zip(i, f):
            _push(d.xfrc_applied, d.xipos, self.body[k], self.x[k], g[0], g[1], g[2])


class Skin(Patches):
    """All patches: ``body`` (MuJoCo body), ``geom``, ``at`` and ``out`` (place and outward direction in the body's frame), ``area``."""

    def __init__(self, m, d, geoms, near=lambda a, b: True, cell=CELL):
        """``near(a, b)``: whether skin of geom a that lies inside geom b is no skin (two parts that grow together)."""
        B, Gm, P, N, A = [], [], [], [], []
        for g in geoms:
            p, n, a = dense(m, g)
            R = d.geom_xmat[g].reshape(3, 3)
            x, n = d.geom_xpos[g] + p @ R.T, n @ R.T
            keep = np.ones(len(x), bool)
            for h in geoms:
                if h != g and near(g, h):
                    keep &= ~inside(m, d, h, x)
            x, n, a = x[keep], n[keep], a[keep]
            if not len(x):
                continue
            key = np.floor(x / cell + 0.5).astype(int)                 # one patch for each little cube the surface passes through
            _, k = np.unique(key, axis=0, return_inverse=True)
            k = k.ravel()
            c = np.bincount(k)
            mid = np.c_[[np.bincount(k, x[:, i] * a) for i in range(3)]].T / np.bincount(k, a)[:, None]
            nn = np.c_[[np.bincount(k, n[:, i] * a) for i in range(3)]].T
            order = np.lexsort((np.linalg.norm(x - mid[k], axis=1), k))
            first = order[np.r_[0, np.cumsum(c)[:-1]]]                 # the real surface point nearest to the middle
            b = m.geom_bodyid[g]
            Rb = d.xmat[b].reshape(3, 3)
            B.append(np.full(len(c), b))
            Gm.append(np.full(len(c), g))
            P.append((x[first] - d.xpos[b]) @ Rb)
            N.append(nn / np.linalg.norm(nn, axis=1)[:, None] @ Rb)
            A.append(np.bincount(k, a))
        self.geom = np.concatenate(Gm)
        self.finish(m, np.concatenate(B), np.concatenate(P), np.concatenate(N), np.concatenate(A))


# ----------------------------------------------------------------- foams
KINDS = dict(flat=0, pillow=1, pad=2, slope=3)


class Foam:
    """A piece of foam with a front surface. It may sit on a moving body ``of`` (its frame: front towards +z) or be fixed (``of`` None: the world's frame).

    ``kind``, ``q``: its shape, see ``_height``. Pressure on a patch pressed in by ``c`` metres: ``k c / (1 - c / thick)`` (it gets hard when it is squeezed flat), a little more
    while it is pressed in and less while it comes back (``lag``, s/m). ``mu``: friction. ``hold``: N/m3, how stiff it holds sideways before it slips."""

    def __init__(self, kind, q, k, mu, thick, hold=None, lag=3.0, of=None):
        self.kind, self.q, self.k, self.mu, self.thick, self.lag, self.of = KINDS[kind], np.array(q, float), float(k), float(mu), float(thick), float(lag), of
        self.hold = float(hold or k)                                   # sideways as stiff as downwards, unless given
        self.total = np.zeros(3)                                       # N, on whatever touches it, in the last step
        self.kept = None

    def act(self, m, d, skin, first=None):
        """The forces between this foam and the patches of ``skin`` (``first``: only those from .. to). Returns the whole force on them."""
        if self.kept is None:
            self.kept = np.zeros((skin.n, 2)), np.zeros(skin.n), np.zeros((skin.n, 3))
            self.skin, self.first = skin, np.array(first or (0, skin.n))
        slip, self.p, self.f = self.kept
        i = self.of
        o, R = (np.zeros(3), np.eye(3)) if i is None else (d.xpos[i].copy(), d.xmat[i].reshape(3, 3).copy())
        cv, co = (np.zeros(6), np.zeros(3)) if i is None else (d.cvel[i].copy(), d.subtree_com[m.body_rootid[i]].copy())
        _act(self.kind, self.q, self.k, self.mu, self.thick, self.lag, self.hold, m.opt.timestep, o, R, cv, co, -1 if i is None else i, self.first,
             skin.x, skin.nrm, skin.area, skin.body, d.cvel, d.subtree_com[skin.root], d.xipos, d.xfrc_applied, slip, self.p, self.f, self.total)
        return self.total

    def on(self, which):
        """The force (N, a vector) on the patches ``which`` (a mask)."""
        return self.f[which & (self.p > 0)].sum(axis=0)
