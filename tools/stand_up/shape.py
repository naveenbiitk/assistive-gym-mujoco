"""Outlines of the person's parts, for both bodies of the gym: the tubes, and the real legs, feet and buttocks of card 375 (``ASSISTIVE_BODY=real``). A mesh has no radius, so nobody
should read ``geom_size`` of a leg; ask here."""
import mujoco
import numpy as np

T = mujoco.mjtGeom
CAPSULE, SPHERE, ELLIPSOID, MESH = (int(x) for x in (T.mjGEOM_CAPSULE, T.mjGEOM_SPHERE, T.mjGEOM_ELLIPSOID, T.mjGEOM_MESH))
AROUND = np.linspace(0, 2 * np.pi, 49)[:-1]


def corners(m, g):
    k = m.geom_dataid[g]
    return m.mesh_vert[m.mesh_vertadr[k]:m.mesh_vertadr[k] + m.mesh_vertnum[k]]


def tubes(m, g, n=3):
    """One part as capsules around it, in its own frame: [(middle, direction, radius, half the length)]. ``n``: how many for a leg's mesh."""
    t, size, z = int(m.geom_type[g]), m.geom_size[g], np.array([0, 0, 1.0])
    if t == CAPSULE:
        return [(np.zeros(3), z, float(size[0]), float(size[1]))]
    if t == SPHERE:
        return [(np.zeros(3), z, float(size[0]), 0.0)]
    if t == ELLIPSOID:
        k = int(np.argmax(size))
        r = float(np.delete(size, k).max())
        return [(np.zeros(3), np.eye(3)[k], r, float(size[k] - r))]
    if not any(k in m.geom(g).name for k in ('thigh', 'shin', 'foot')):
        return [(np.zeros(3), z, 0.8 * float(m.geom_rbound[g]), 0.0)]   # the head
    p = corners(m, g)
    k = int(np.argmax(np.ptp(p, axis=0)))
    a, side, out = p[:, k], np.delete(np.arange(3), k), []
    cut = np.linspace(a.min(), a.max(), n + 1)
    for i in range(n):
        q = p[(a >= cut[i] - 0.01) & (a <= cut[i + 1] + 0.01)][:, side]
        c = np.zeros(3)
        c[side] = (q.min(axis=0) + q.max(axis=0)) / 2
        r = float(np.linalg.norm(q - c[side], axis=1).max())
        lo, hi = cut[i] + (0.7 * r if i == 0 else 0), cut[i + 1] - (0.7 * r if i == n - 1 else 0)
        c[k] = (lo + hi) / 2
        out.append((c, np.eye(3)[k], r, max(hi - lo, 0.0) / 2))
    return out


def rods(m, d, geoms, n=3):
    """These parts as capsules in the world: ends a, b, radii."""
    a, b, r = [], [], []
    for g in geoms:
        R = d.geom_xmat[g].reshape(3, 3)
        for c, u, k, h in tubes(m, g, n):
            c, u = d.geom_xpos[g] + R @ c, R @ u
            a.append(c - h * u)
            b.append(c + h * u)
            r.append(k)
    return np.array(a), np.array(b), np.array(r)


class Person:
    """The same for many times: the parts are measured once."""

    def __init__(self, m, geoms, n=2):
        part = [(g, *x) for g in geoms for x in tubes(m, g, n)]
        self.g = np.array([p[0] for p in part])
        self.c, self.u, self.r, self.h = (np.array([p[k] for p in part]) for k in (1, 2, 3, 4))

    def __call__(self, d):
        R, x = d.geom_xmat[self.g].reshape(-1, 3, 3), d.geom_xpos[self.g]
        c, u = x + np.einsum('kij,kj->ki', R, self.c), np.einsum('kij,kj->ki', R, self.u) * self.h[:, None]
        return c - u, c + u, self.r


def slices(m, g, c, R, z):
    """Points on the outline of a part (middle ``c``, turn ``R``) that is cut level at height ``z``; empty when it does not reach there. For the parts of the trunk."""
    t, size = int(m.geom_type[g]), m.geom_size[g]
    if t == CAPSULE:
        out = []
        for s in np.linspace(-size[1], size[1], 9):
            p = c + s * R[:, 2]
            if abs(z - p[2]) < size[0]:
                q = np.sqrt(size[0] ** 2 - (z - p[2]) ** 2)
                out.append(np.c_[p[0] + q * np.cos(AROUND), p[1] + q * np.sin(AROUND)])
        return np.vstack(out) if out else np.zeros((0, 2))
    A, dz = R @ np.diag(size ** -2.0) @ R.T, z - c[2]                  # an ellipsoid
    u = -np.linalg.solve(A[:2, :2], A[:2, 2]) * dz
    left = 1 - A[2, 2] * dz * dz + u @ A[:2, :2] @ u
    if left <= 0:
        return np.zeros((0, 2))
    return c[:2] + u + np.sqrt(left) * np.linalg.solve(np.linalg.cholesky(A[:2, :2]).T, np.array([np.cos(AROUND), np.sin(AROUND)])).T


def lowest(m, g, c, R):
    """Height of a part's lowest point."""
    t, size = int(m.geom_type[g]), m.geom_size[g]
    if t == CAPSULE:
        return c[2] - abs(R[2, 2]) * size[1] - size[0]
    if t == ELLIPSOID:
        return c[2] - np.linalg.norm(R[2] * size)
    return c[2] + (corners(m, g) @ R[2]).min()


def under(m, g, at):
    """How far below its bone a hanging leg part's flesh reaches when the leg lies level: at ``at`` m from the joint, soles away from the front. The person stands at the zero pose in ``m``."""
    if int(m.geom_type[g]) != MESH:
        return float(m.geom_size[g][0])
    R = np.zeros(9)
    mujoco.mju_quat2Mat(R, m.geom_quat[g])
    p = m.geom_pos[g] + corners(m, g) @ R.reshape(3, 3).T
    z = np.unique(np.round(p[:, 2], 4))
    back = [p[np.abs(p[:, 2] - h) < 2e-4][:, 1].max() for h in z]
    return float(np.interp(-at, z, back))


def narrowest(z, around, real):
    """The height where a belt goes round least. A man's waist is a tube with the same girth over some centimetres: there the middle of it (with the old body the first best height, as card 367 had it)."""
    around = np.array(around)
    return float(z[around <= around.min() + 0.003].mean() if real else z[int(np.argmin(around))])
