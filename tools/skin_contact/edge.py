"""A straight edge of the sleeve's cloth, pressed across a round arm to a fixed depth, at rest: the force on three meshes, against the same press by hand (spacing.py). (hub card #518, asked for by the review)

    ASSISTIVE_FRICTION=true python -m tools.skin_contact.edge

The edge is shifted along itself through one side of today's mesh, so its points come to lie everywhere on the arm. One physics step for all three meshes. ``arm`` is card #513's contact, ``arm, shared`` the same with
spots.py. The cloth goes up steeply behind the edge, so nothing else touches.
"""
import math
import os

os.environ.setdefault('OMP_NUM_THREADS', '1')

import mujoco                                                              # noqa: E402
import numpy as np                                                         # noqa: E402

from assistive_mujoco.core import contact                                  # noqa: E402
from tools.skin_contact import plain, skin, spacing, spots                 # noqa: E402

ARM, STEP = 0.05, 0.0025 / 3


def edge(kind, n, depth, off, tilt=0.9):
    """The force across the arm's top, N: straight up."""
    c = plain.CLOTHS['sleeve']
    middle, turn = 2 * c['across'], np.zeros(4)
    mujoco.mju_quatZ2Vec(turn, np.array([1.0, 0.0, 0.0]))

    def start(x, y):
        return x * math.cos(tilt), y - middle + off, ARM + c['radius'] - depth + x * math.sin(tilt)

    def set_contact(m, kind):
        contact.apply(m)
        skin.like_skin(m, *skin.BODIES[kind])
    old, plain.set_contact = plain.set_contact, set_contact
    try:
        p = plain.Piece('sleeve', 2, 4, n, kind, start, (mujoco.mjtGeom.mjGEOM_CAPSULE, [ARM, 3.0, 0], [0, 0, 0], turn), 1.0)
    finally:
        plain.set_contact = old
    m, d = p.m, p.d
    m.opt.gravity[:], m.opt.timestep = 0, STEP
    known, q = spots.points(m, *skin.BODIES[kind][:2]), d.qpos.copy()
    m.dof_armature[:] = 1e4                                                # nothing pushes it off its way
    F, up = [], 0.0
    for i in range(round(0.1 / STEP)):
        d.qpos[:], d.qvel[:] = q, 0
        mujoco.mj_step1(m, d)
        if 'shared' in kind:
            spots.share(m, d, known)
        mujoco.mj_step2(m, d)
        k = np.flatnonzero(d.contact.efc_address[:d.ncon] >= 0)
        up = float((np.abs(d.contact.frame[k].reshape(-1, 9)[:, 2]) * d.efc_force[d.contact.efc_address[k]]).sum())
        F.append(up)
    return np.mean(F[-20:])


if __name__ == '__main__':
    side = plain.CLOTHS['sleeve']['across']
    print('sides of %.0f mm on today\'s mesh, arm radius %.0f mm' % (1000 * side, 1000 * ARM))
    for depth in (0.005, 0.010):
        by_hand = spacing.exact(1000 * depth, 1000 * ARM)
        for kind in ('arm', 'arm, shared'):
            for n in (1, 2, 3):
                R = np.array([edge(kind, n, depth, o) for o in np.linspace(-side / 2, side / 2, 13)[:-1]]) / by_hand
                print('%2.0f mm deep, by hand %.1f N | %-11s | mesh %d: middle %.2f, mean %.2f, %.2f to %.2f times' % (1000 * depth, by_hand, kind, n, np.median(R), R.mean(), R.min(), R.max()), flush=True)
