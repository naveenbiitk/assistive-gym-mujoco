"""A cloth point presses with its own stiffness, once, however many triangles touch the body there and however fast it slides (hub card #518).

skin.py gives every cloth point the stiffness that the body has under its share of the cloth. In our scenes the force at one point still came out up to eight times that, for two reasons in MuJoCo:

1. A contact belongs to a triangle. Where a corner of the cloth presses, each triangle that meets there makes its own contact, some make two, all within a millimetre, and each one pushes back with the
   point's full stiffness.
2. A contact also resists speed, like a damper: with a time constant T the damper stands for a depth of 2 T v. When cloth slides, the friction cone turns that into extra pressure, friction x 2 T x speed.
   At T = 0.02 s, 0.2 m/s and friction 0.39 that is 3 mm more than the cloth is really in.

ASSISTIVE_CLOTH_SKIN='arm, shared': the contacts between one body part and the cloth share every point's stiffness between them, and T is 0.005 s, the least that a step of 0.0025 s allows. Bib, blanket
and towel keep their time constant: with a shorter one they tremble twice as much. Nothing else
changes: the stiffness of a point is skin.py's, measured on arms. The new numbers go in after MuJoCo has set up its constraints and before it solves them.
"""
import numpy as np

from assistive_mujoco.core.sim import Simulator
from tools.skin_contact import skin

QUICK = 0.005                                                              # s
skin.BODIES['arm, shared'] = (*skin.BODIES['arm'], QUICK)


def points(m, bed, line):
    """The person's geoms, the cloth's triangles and first point, and every point's stiffness (N per m)."""
    import mujoco
    e0, a, n = m.flex_elemdataadr[0], m.flex_vertadr[0], m.flex_vertnum[0]
    T = m.flex_elem[e0:e0 + 3 * m.flex_elemnum[0]].reshape(-1, 3)
    d = mujoco.MjData(m)
    mujoco.mj_kinematics(m, d)
    mujoco.mj_flex(m, d)
    area, edge = skin.shares(np.array(d.flexvert_xpos[a:a + n]), T)
    human = np.array([m.geom(g).name.startswith('human/') or m.body(int(b)).name.startswith('human/') for g, b in enumerate(m.geom_bodyid)])
    return human, T, a, np.where(edge > 0, line * edge, bed * area)


def weights(X, T, pos):
    """Whose points carry a triangle's contact: the shares of its three corners at the place."""
    A, u, v = X[T[:, 0]], X[T[:, 1]] - X[T[:, 0]], X[T[:, 2]] - X[T[:, 0]]
    w = pos - A
    uu, uv, vv, wu, wv = ((p * q).sum(axis=1) for p, q in ((u, u), (u, v), (v, v), (w, u), (w, v)))
    det = np.maximum(uu * vv - uv ** 2, 1e-30)
    s, t = (vv * wu - uv * wv) / det, (uu * wv - uv * wu) / det
    W = np.clip(np.stack([1 - s - t, s, t], axis=1), 0, 1)
    return W / W.sum(axis=1, keepdims=True)


def share(m, d, known):
    """Sets the softness of the cloth's contacts with the person. Returns the contacts and their stiffness."""
    human, T, a, stiff = known
    c = d.contact
    if not d.ncon:
        return np.zeros(0, int), np.zeros(0)
    geom, first = c.geom, c.efc_address
    k = np.flatnonzero((c.flex >= 0).any(axis=1) & (first >= 0) & (geom >= 0).any(axis=1))
    k = k[human[geom[k].max(axis=1)]]
    if not len(k):
        return k, np.zeros(0)
    g, tri, one = geom[k].max(axis=1), c.elem[k].max(axis=1), c.vert[k].max(axis=1)
    V = T[np.maximum(tri, 0)]
    W = weights(d.flexvert_xpos[a:a + len(stiff)], V, c.pos[k])
    lone = one >= 0                                                        # a contact of a single point
    V[lone], W[lone] = one[lone, None], (1.0, 0.0, 0.0)
    where = g[:, None] * len(stiff) + V
    names, at = np.unique(where, return_inverse=True)
    at = at.reshape(where.shape)
    two = (W ** 2).sum(axis=1, keepdims=True)
    n = np.bincount(at.ravel(), (W / two).ravel(), len(names))             # how many contacts each point is in: 1 for a contact right at it, on a side of its or in a triangle of its
    want = 1 / (W ** 2 * n[at] / stiff[V]).sum(axis=1)                     # so an evenly pressed side, a pressed corner and flat cloth each get the stiffness of their points, once
    row = first[k]
    law = np.asarray(d.efc_KBIP).reshape(-1, 4)[row]
    by = law[:, 0] * law[:, 2] / want / d.efc_R[row]
    for j in range(int(c.dim[k].max())):
        has = c.dim[k] > j
        r = row[has] + j
        d.efc_R[r] *= by[has]
        d.efc_D[r] /= by[has]
        if d.nisland:                                                      # with several islands the solver works on copies that were made with the constraints
            i = d.map_efc2iefc[r]
            d.iefc_R[i], d.iefc_D[i] = d.efc_R[r], d.efc_D[r]
    return k, want


def install():
    if getattr(Simulator, 'cloth_spots', None):
        return
    servo = Simulator._servo_reference

    def with_shares(self):
        if 'shared' in skin.chosen() and self.model.nflex:
            if getattr(self, '_spots', (None,))[0] is not self.model:
                self._spots = self.model, points(self.model, *skin.BODIES[skin.chosen()][:2])
            share(self.model, self.data, self._spots[1])
        servo(self)
    Simulator._servo_reference, Simulator.cloth_spots = with_shares, True
