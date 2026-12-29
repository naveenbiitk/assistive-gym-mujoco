"""A cloth point presses with its own stiffness, once, however many triangles touch the body there and however fast it slides (hub card #518).

skin.py gives every cloth point the stiffness that the body has under its share of the cloth. In our scenes the force at one point still came out up to eight times that, for two reasons in MuJoCo:

1. A contact belongs to a triangle. Where a corner of the cloth presses, each triangle that meets there makes its own contact, some make two, all within a millimetre, and each one pushes back with the
   point's full stiffness.
2. A contact also resists speed, like a damper: with a time constant T the damper stands for a depth of 2 T v. When cloth slides, the friction cone turns that into extra pressure, friction x 2 T x speed.
   At T = 0.02 s, 0.2 m/s and friction 0.39 that is 3 mm more than the cloth is really in.

ASSISTIVE_CLOTH_SKIN='arm, shared': the contacts between one body part and the cloth share every point's stiffness between them, and T is 0.005 s, the least that a step of 0.0025 s allows. Bib, blanket
and towel keep their time constant: with a shorter one they tremble twice as much. Nothing else
changes: the stiffness of a point is skin.py's, measured on arms.

3. Two shapes of the body that lie in each other (forearm and hand, upper arm and forearm at the elbow) each pressed the same point back, up to twice the force (card #531). They share it now as well: a point
   counts another shape's contacts as far as they press the same way (the cosine between the two directions) and by depth (``DEEPER``), so that the deeper shape, whose surface is the body's there, does the
   pressing. Shapes that press from different sides, as in a fold, keep their own.
4. The triangles of bib, blanket and towel are 5 to 10 cm wide. Round an arm they dip far in between their corners (27 mm on a radius of 5 cm), and the contacts at the corners, 0.3 mm deep, took a third of the
   stiffness away from those. A shape 0.5 mm smaller, which the corners no longer touch, so pressed 1.48 times as hard, and lying inside the first it added up to 38 % (card #531, round 2). For these three
   cloths every contact counts by itself in the rule of 3, whether they are on one shape or on two. The sleeve's triangles are small; it keeps the rule by shape, and its results.

The new numbers go in after MuJoCo has set up its constraints and before it solves them.
"""
import numpy as np

from assistive_mujoco.core.sim import Simulator
from tools.skin_contact import skin

QUICK = 0.005                                                              # s
DEEPER = 4                                                                 # two shapes, one half as deep in the cloth as the other: it gets a 16th of the stiffness
skin.BODIES['arm, shared'] = (*skin.BODIES['arm'], QUICK)


def points(m, bed, line):
    """The person's geoms, the cloth's triangles and first point, every point's stiffness (N per m), and whether the cloth has wide triangles (bib, blanket, towel)."""
    import mujoco
    e0, a, n = m.flex_elemdataadr[0], m.flex_vertadr[0], m.flex_vertnum[0]
    T = m.flex_elem[e0:e0 + 3 * m.flex_elemnum[0]].reshape(-1, 3)
    d = mujoco.MjData(m)
    mujoco.mj_kinematics(m, d)
    mujoco.mj_flex(m, d)
    area, edge = skin.shares(np.array(d.flexvert_xpos[a:a + n]), T)
    human = np.array([m.geom(g).name.startswith('human/') or m.body(int(b)).name.startswith('human/') for g, b in enumerate(m.geom_bodyid)])
    return human, T, a, np.where(edge > 0, line * edge, bed * area), mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_FLEX, 0) in skin.TIMES


def weights(X, T, pos):
    """Whose points carry a triangle's contact: the shares of its three corners at the place."""
    A, u, v = X[T[:, 0]], X[T[:, 1]] - X[T[:, 0]], X[T[:, 2]] - X[T[:, 0]]
    w = pos - A
    uu, uv, vv, wu, wv = ((p * q).sum(axis=1) for p, q in ((u, u), (u, v), (v, v), (w, u), (w, v)))
    det = np.maximum(uu * vv - uv ** 2, 1e-30)
    s, t = (vv * wu - uv * wv) / det, (uu * wv - uv * wu) / det
    W = np.clip(np.stack([1 - s - t, s, t], axis=1), 0, 1)
    return W / W.sum(axis=1, keepdims=True)


def across(keys, count, points, depth, way):
    """How many contacts each point is in, for every key (shape x points + point, or the point of one contact), those of other shapes at the same point included: as far as they press the same way, and less the shallower they are."""
    v = keys % points
    order = np.argsort(v, kind='stable')
    v, n, z, u = v[order], count[order], depth[order], way[order]
    out = n.copy()
    for by in range(1, len(v)):
        same = np.flatnonzero(v[by:] == v[:-by])
        if not len(same):
            break
        i, j = same, same + by
        alike = np.clip((u[i] * u[j]).sum(axis=1), 0, 1)
        r = np.clip(z[j] / z[i], 0.1, 10) ** DEEPER
        np.add.at(out, i, alike * r * n[j])
        np.add.at(out, j, alike / r * n[i])
    back = np.empty_like(out)
    back[order] = out
    return back


def by_shape(c, k, g, V, part, points):
    """How many contacts each corner of each contact is in, the contacts of one shape counted alike however deep they are."""
    where = g[:, None] * points + V
    names, at = np.unique(where, return_inverse=True)
    at = at.reshape(where.shape)
    n = np.bincount(at.ravel(), part.ravel(), len(names))                  # how many contacts each point is in: 1 for a contact right at it, on a side of its or in a triangle of its
    if len(np.unique(names % points)) < len(names):                    # points that more than one shape presses
        deep = np.maximum(c.includemargin[k] - c.dist[k], 1e-6)[:, None]
        z = np.bincount(at.ravel(), (part * deep).ravel(), len(names)) / np.maximum(n, 1e-12)
        way = np.stack([np.bincount(at.ravel(), (part * c.frame[k, j][:, None]).ravel(), len(names)) for j in range(3)], axis=1)
        n = across(names, n, points, np.maximum(z, 1e-6), way / np.maximum(np.linalg.norm(way, axis=1), 1e-12)[:, None])
    return n[at]


def stiffness(d, known):
    """The cloth's contacts with the person and the stiffness that each should have (N per m)."""
    human, T, a, stiff, broad = known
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
    part = W / (W ** 2).sum(axis=1, keepdims=True)
    if broad:
        deep = np.maximum(c.includemargin[k] - c.dist[k], 1e-6)
        i, j = np.nonzero(W > 0)
        n = np.zeros(W.shape)
        n[i, j] = across(V[i, j], part[i, j], len(stiff), deep[i], c.frame[k, :3][i])
    else:
        n = by_shape(c, k, g, V, part, len(stiff))
    return k, 1 / (W ** 2 * n / stiff[V]).sum(axis=1)                         # so an evenly pressed side, a pressed corner and flat cloth each get the stiffness of their points, once


def share(m, d, known):
    """Sets the softness of the cloth's contacts with the person. Returns the contacts and their stiffness."""
    k, want = stiffness(d, known)
    if not len(k):
        return k, want
    c = d.contact
    row = c.efc_address[k]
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
