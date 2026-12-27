"""The task's sleeve by itself, usual and finer mesh (hub card #512): does the finer one stretch like the usual one? No person, no weight.

    python -m tools.firm_contacts.sleeve_alone

open   ring 4 is pulled outwards, evenly round it (N in all)
drawn  the wrist's end is drawn away from the held edge (N in all)
"""
import mujoco
import numpy as np

from assistive_mujoco.core import contact, scene
from assistive_mujoco.envs.agents.sleeve import Sleeve
from tools.firm_contacts import finer


def one(mesh, kind, newton, seconds=3.0):
    s = scene.new_world(0.0025 / mesh, (0, 0, 0), name='cloth')
    sleeve = Sleeve()
    sleeve.add_to_scene(s, [])
    old, of = len(sleeve.vertices), finer.halves(sleeve.elements)[1]
    if mesh == 2:
        finer.cut(s)
    m = s.compile()
    contact.apply(m)
    d = mujoco.MjData(m)
    mujoco.mj_forward(m, d)
    n, body = sleeve.N_AROUND, m.flex_vertbodyid

    def ring(i):
        return np.array([i * n + j for j in range(n)] + ([old + k for k, (p, q) in enumerate(of.tolist()) if p // n == i == q // n] if mesh == 2 else []))
    first, middle, last = ring(0), ring(4), ring(sleeve.N_ALONG - 1)
    along = d.flexvert_xpos[last].mean(0) - d.flexvert_xpos[first].mean(0)
    along /= np.linalg.norm(along)

    def out(r):
        u = d.flexvert_xpos[r] - d.flexvert_xpos[r].mean(0)
        return u - np.outer(u @ along, along)
    for _ in range(int(seconds / m.opt.timestep)):
        if kind == 'open':
            u = out(middle)
            d.xfrc_applied[body[middle], :3] = u / np.linalg.norm(u, axis=1)[:, None] * newton / len(middle)
        elif kind == 'drawn':
            d.xfrc_applied[body[last], :3] = along * newton / len(last)
        mujoco.mj_step(m, d)
    return dict(length_mm=1000 * (d.flexvert_xpos[last].mean(0) - d.flexvert_xpos[first].mean(0)) @ along, radius_mm=1000 * np.linalg.norm(out(middle), axis=1).mean(), points=len(body), kg=m.body_mass.sum())


if __name__ == '__main__':
    for mesh in (1, 2):
        for kind, newton in (('rest', 0.0), ('open', 2.0), ('open', 6.0), ('drawn', 5.0), ('drawn', 15.0)):
            print('mesh %d, %-5s %4.1f N: length %.0f mm, radius of ring 4 %.0f mm, %d points, %.4f kg' % (mesh, kind, newton, *one(mesh, kind, newton).values()), flush=True)
