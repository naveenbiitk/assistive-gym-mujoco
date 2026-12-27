"""How deep the edge of the sleeve that the robot holds goes into the person, at every physics step (hub card #512).

    ASSISTIVE_FRICTION=true python -m tools.firm_contacts.edge --people 446000-446029 --methods "follows|slow=0.03;way, by the elbow" --workers 2 --out rows.csv

The held points of the sleeve's wide end are where the fingers are. ``held_mm``: the deepest that one of them has the cloth's lower side (5 mm under the point) inside the person
(0: never).
"""
import argparse
import csv
import multiprocessing as mp
import os

os.environ.setdefault('OMP_NUM_THREADS', '1')

import mujoco                                                              # noqa: E402
import numpy as np                                                         # noqa: E402

from tools.compare import sizes, sleeve                                    # noqa: E402
from tools.compare.run import LOCKED, jobs_of                              # noqa: E402
from tools.firm_contacts.contact import METER, NAME, install               # noqa: E402

install()
CAPSULE, SPHERE = int(mujoco.mjtGeom.mjGEOM_CAPSULE), int(mujoco.mjtGeom.mjGEOM_SPHERE)
FIELDS = ('contact', 'step', 'robot', 'cond', 'method', 'person', 'good', 'good15', 'up', 'peak_n', 'at', 'held_mm', 'held_at', 'held_on', 'held_n', 'sink_most_mm', 'error')


def one(job):
    from assistive_mujoco.envs.dressing import DressingEnv
    DressingEnv.EVERY_PHYSICS_STEP = True
    sizes.finer(os.environ['STEP'])
    best, count = dict(held_mm=0.0, held_at='', held_on='', held_n=''), [0]
    old = METER.read

    def read(sim):
        old(sim)
        u = seen[0] if seen else None
        if u is None or u.sim is not sim:
            return
        m, d = sim.model, sim.data
        p = d.xpos[held[0]]
        for g in geoms[0]:
            if int(m.geom_type[g]) in (CAPSULE, SPHERE):
                half = m.geom_size[g, 1] if int(m.geom_type[g]) == CAPSULE else 0.0
                x = (p - d.geom_xpos[g]) @ d.geom_xmat[g].reshape(3, 3)
                x[:, 2] -= np.clip(x[:, 2], -half, half)
                deep = 1000 * (m.geom_size[g, 0] + u.sleeve.RADIUS - np.linalg.norm(x, axis=1).min())
                if deep > best['held_mm']:
                    k = np.flatnonzero((d.contact.flex >= 0).any(axis=1) & (d.contact.efc_address >= 0) & (d.contact.geom.max(axis=1) == g)) if d.ncon else []
                    best.update(held_mm=round(float(deep), 1), held_at=count[0], held_on=m.body(int(m.geom_bodyid[g])).name.split('/')[-1], held_n=round(float(d.efc_force[d.contact.efc_address[k]].sum()), 1) if len(k) else 0.0)
    seen, held, geoms = [], [], []

    def watch(u):
        count[0] += 1
        if not seen:
            seen.append(u)
            held.append([u.sleeve.name2id(mujoco.mjtObj.mjOBJ_BODY, 'v%d' % k) for k in u.sleeve.held])
            geoms.append([g for g in u.human.geoms if u.sim.model.geom_contype[g]])
    METER.clear()
    METER.read = read
    try:
        r = sleeve.episode(job, watch=watch)
    finally:
        METER.read = old
    r = {**r, **best, **METER.row()}
    return {k: r.get(k, '') for k in FIELDS} | dict(contact=os.environ.get(NAME) or 'today', step=os.environ['STEP'])


def main():
    a = argparse.ArgumentParser()
    for x in ('people', 'methods', 'out'):
        a.add_argument('--' + x, required=True)
    a.add_argument('--workers', type=int, default=1)
    a.add_argument('--step', default='0.005')
    a = a.parse_args()
    os.environ['STEP'] = a.step
    lo, hi = map(int, a.people.split('-'))
    assert not {*range(lo, hi + 1)} & LOCKED
    J = [j for some in jobs_of('sleeve on', a.methods.split(';'), range(lo, hi + 1)) for j in some]
    with open(a.out, 'w', newline='') as f, mp.get_context('spawn').Pool(a.workers, maxtasksperchild=20) as pool:
        w = csv.DictWriter(f, FIELDS)
        w.writeheader()
        for r in pool.imap(one, J):
            w.writerow(r)
            f.flush()


if __name__ == '__main__':
    main()
