"""Is the closing bib's success real? python -m tools.bib_place.closure_check 2000-2011
How deep do the tabs go into the neck, the head or the chair, where do they lie at the end, and is the bib still on 30 s after letting go?"""
import sys
from multiprocessing import get_context

import mujoco
import numpy as np


def one(p):
    from tools.bib_place.run import people_of, way_of                   # noqa: F401
    from tools.bib_place.scene import DT, SUBSTEPS, Bib, Way
    b = Bib(p, Way(**way_of('shut|straps=0.2')))
    m, d = b.sim.model, b.sim.data
    solid = list(b.human.geoms) + b.chair_geoms
    near = dict.fromkeys(('neck', 'person', 'chair'), 9.0)

    def watch(_, phase):
        for t in b.tab_geoms:
            for g in solid:
                dist = mujoco.mj_geomDistance(m, d, t, g, 0.05, None)
                for k in (('neck', 'person') if g in b.neck_geoms else ('person',) if g not in b.chair_geoms else ('chair',)):
                    near[k] = min(near[k], dist)
    row = b.run(watch)
    for i in range(round(30 / DT / SUBSTEPS)):                          # nobody touches it any more
        b.sim.step()
        if i % 10 == 0:
            watch(b, 'wait')
    tips = b.tab_tips()
    return p, b.person.posture, row['cover_min'], b.view.look()[0], b.view.look()[1], bool(d.eq_active[b.magnet]), float(tips[:, 1].mean() - b.view.neck[1]), float(tips[:, 2].mean() - b.view.neck[2]), near


if __name__ == '__main__':
    from tools.bib_place.run import people_of
    with get_context('spawn').Pool(4) as pool:
        for r in pool.imap(one, people_of(sys.argv[1])):
            print('%d %-15s covered %.2f, 30 s later %.2f, face %.2f, magnet holds %s | tabs %.1f cm behind and %.1f cm above the base of the neck | deepest into neck %.1f, person %.1f, chair %.1f mm' % (
                *r[:6], 100 * r[6], 100 * r[7], *(min(0.0, 1000 * r[8][k]) for k in ('neck', 'person', 'chair'))), flush=True)
