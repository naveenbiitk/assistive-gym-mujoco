"""How hard is one corner of the sleeve's cloth that a hand presses into a round arm and draws along it? (hub card #518)

    ASSISTIVE_FRICTION=true python -m tools.skin_contact.corner

A piece of the sleeve's cloth is moved as a whole, its edge's middle point ahead, 5 mm into an arm of 5 cm radius. Printed: the contacts and their force over the depth, against what the point's length of edge should give
(skin.py). ``arm`` is card #513's contact, ``arm, shared`` the same with spots.py. The even edge and flat cloth: plain.py.
"""
import math
import os

os.environ.setdefault('OMP_NUM_THREADS', '1')

import mujoco                                                              # noqa: E402
import numpy as np                                                         # noqa: E402

from assistive_mujoco.core import contact                                  # noqa: E402
from tools.skin_contact import plain, skin, spots                          # noqa: E402

ARM, DEPTH = 0.05, 0.005                                                   # m


def corner(kind, tilt, n=1, speed=0.0):
    """(contacts, N per m, what the point should have)"""
    c = plain.CLOTHS['sleeve']
    middle, turn = 2 * c['across'], np.zeros(4)
    mujoco.mju_quatZ2Vec(turn, np.array([0.0, 1.0, 0.0]))

    def start(x, y):
        return x * math.cos(tilt), y - middle, ARM + c['radius'] - DEPTH + x * math.sin(tilt) + abs(y - middle) * math.tan(0.35)

    def set_contact(m, kind):
        contact.apply(m)
        skin.like_skin(m, *skin.BODIES[kind])
    old, plain.set_contact = plain.set_contact, set_contact
    try:
        p = plain.Piece('sleeve', 2, 4, n, kind, start, (mujoco.mjtGeom.mjGEOM_CAPSULE, [ARM, 3.0, 0], [0, 0, 0], turn), 0.5 / n)
    finally:
        plain.set_contact = old
    m, d = p.m, p.d
    m.opt.gravity[:] = 0
    known, q, F, dt = spots.points(m, *skin.BODIES[kind][:2]), d.qpos.copy(), [], m.opt.timestep
    m.dof_armature[:] = 1e4                                                # nothing pushes it off its way
    for i in range(round(0.3 / dt)):
        d.qpos[:], d.qvel[:] = q, 0
        d.qpos[1::3] += speed * (i + 1) * dt
        d.qvel[1::3] = speed
        mujoco.mj_step1(m, d)
        if 'shared' in kind:
            spots.share(m, d, known)
        mujoco.mj_step2(m, d)
        k = np.flatnonzero(d.contact.efc_address[:d.ncon] >= 0)
        F.append((len(k), d.efc_force[d.contact.efc_address[k]].sum()))
    contacts, force = np.array(F)[-20:].mean(axis=0)
    return contacts, force / DEPTH, known[3][p.grid[0, p.ny // 2]]


if __name__ == '__main__':
    for tilt in (0.2, 0.9):
        for n in (1, 2):
            for speed in (0.0, 0.2):
                R = [corner(kind, tilt, n, speed) for kind in ('arm', 'arm, shared')]
                print('tilt %.1f, mesh %d, %.1f m/s, should be %.0f N/m:' % (tilt, n, speed, R[0][2]), ' | '.join('%s %.0f contacts, %.0f N/m, %.1f times' % (kind, c, k, k / want) for kind, (c, k, want) in zip(('arm', 'arm, shared'), R)))
