"""The sleeve without a person, and its cloth round a body, on every mesh and step (hub card #518).

    python -m tools.sleeve_mesh.alone OUT.csv

open   the middle ring is pulled outwards, evenly round it (N in all): its radius (mm)
drawn  the wrist's end is drawn away from the held edge (N in all): the sleeve's length (mm)
fold   the held edge is pushed 6 cm towards the wrist's end, which stands still, slowly: the push (N) at the end. How easily the sleeve crumples
strap  card #513's strip over a 5 cm arm with its measured contact, unyielding edges: pull as a part of a rope's, and how much it trembles
"""
import csv
import sys

import mujoco
import numpy as np

from assistive_mujoco.core import contact, scene
from assistive_mujoco.envs.agents.sleeve import Sleeve
from tools.skin_contact import plain
from tools.sleeve_mesh import mesh


def sleeve_alone(n, step, kind, load):
    s, sleeve = scene.new_world(step, (0, 0, 0), name='cloth'), Sleeve()
    sleeve.add_to_scene(s, [])
    W = np.concatenate([np.eye(len(sleeve.vertices)), mesh.cut(s, n)]) if n > 1 else np.eye(len(sleeve.vertices))
    m = s.compile()
    contact.apply(m)
    d = mujoco.MjData(m)
    mujoco.mj_forward(m, d)
    along = sleeve.vertices[-sleeve.N_AROUND:].mean(0) - sleeve.vertices[:sleeve.N_AROUND].mean(0)
    share = W.reshape(len(W), sleeve.N_ALONG, sleeve.N_AROUND).sum(axis=2)
    ring = lambda i: np.flatnonzero(share[:, i] > 1 - 1e-9)                                               # noqa: E731
    first, middle, last, u = ring(0), ring(4), ring(sleeve.N_ALONG - 1), along / np.linalg.norm(along)
    body, x0 = m.flex_vertbodyid, d.flexvert_xpos.copy()
    for e in range(m.neq):                                                # the hand lets go: here the whole edge is held or free
        if '/hold' in m.equality(e).name:
            d.eq_active[e] = 0
    dof = lambda r: (m.body_dofadr[body[r]][:, None] + np.arange(3)).ravel()                              # noqa: E731
    qpos = lambda r: (m.jnt_qposadr[m.body_jntadr[body[r]]][:, None] + np.arange(3)).ravel()              # noqa: E731
    out = lambda r: (lambda v: v - np.outer(v @ u, u))(d.flexvert_xpos[r] - d.flexvert_xpos[r].mean(0))   # noqa: E731
    seconds, push = 3.0, []
    for i in range(int(seconds / step)):
        if kind == 'open':
            v = out(middle)
            d.xfrc_applied[body[middle], :3] = v / np.linalg.norm(v, axis=1)[:, None] * load / len(middle)
        elif kind == 'drawn':
            d.xfrc_applied[body[last], :3], d.xfrc_applied[body[first], :3] = u * load / len(last), -u * load / len(first)
        elif kind == 'fold':
            at = 0.06 * min(1.0, i * step / 2.5)
            for r, move in ((first, at * u), (last, 0 * u)):
                d.qpos[qpos(r)], d.qvel[dof(r)] = (np.tile(move, (len(r), 1)) + m.qpos0[qpos(r)].reshape(-1, 3)).ravel(), 0
        mujoco.mj_step(m, d)
        if kind == 'fold' and i * step > 2.5:                              # what the edges and the bending springs do to the held edge
            push.append((d.qfrc_constraint + d.qfrc_passive)[dof(first)].reshape(-1, 3).sum(0) @ u)
        if kind != 'fold':
            d.qvel[:] *= 1 - 3 * step
    if kind == 'fold':
        return dict(value=-np.mean(push), unit='N')
    return dict(value=1000 * (np.linalg.norm(out(middle), axis=1).mean() if kind == 'open' else (d.flexvert_xpos[last].mean(0) - d.flexvert_xpos[first].mean(0)) @ u), unit='mm')


def main():
    J = [('sleeve', n, 0.0025, k, x) for k, x in (('open', 2.0), ('open', 6.0), ('drawn', 5.0), ('drawn', 15.0), ('fold', 0.0)) for n in (1, 2, 3)]
    J += [('strap', n, step, 'strap', load) for load in (5.0, 25.0) for n, step in ((1, 0.005), (1, 0.0025), (1, 0.00125), (2, 0.0025), (2, 0.00125), (2, 0.000625), (3, 0.0025), (3, 0.00125))]
    with open(sys.argv[1], 'w', newline='') as f:
        w = csv.DictWriter(f, ('what', 'mesh', 'step_ms', 'test', 'load', 'value', 'unit', 'trembles'))
        w.writeheader()
        for what, n, step, kind, load in J:
            if what == 'sleeve':
                r = sleeve_alone(n, step, kind, load)
            else:
                _, q = plain.strap('sleeve', n, 'arm', step / 0.005, load)
                r = dict(value=q['pull'] / q['by_hand'], unit='of a rope', trembles=round(q['trembles'], 3))
            r = dict(r, what=what, mesh=n, step_ms=1000 * step, test=kind, load=load, value=round(float(r['value']), 3))
            w.writerow(r)
            f.flush()
            print(r, flush=True)


if __name__ == '__main__':
    main()
