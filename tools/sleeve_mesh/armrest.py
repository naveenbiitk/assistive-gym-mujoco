"""Does the wheelchair's armrest hold the sleeve in sleeve on? (hub card #518; in sleeve off it does, card #516): python -m tools.sleeve_mesh.armrest 446000-446029 OUT.csv

room_mm   the least room between forearm or upper arm and the wheelchair during the run
chair_n   the hardest press of the sleeve on the wheelchair, and at the end of the run, N
"""
import csv
import os
import sys

os.environ.setdefault('OMP_NUM_THREADS', '1')

import mujoco                                                             # noqa: E402
import numpy as np                                                        # noqa: E402

from tools.compare import sizes, sleeve                                   # noqa: E402
from tools.compare.run import ROBOTS, SIX, skin                           # noqa: E402
from tools.sleeve_mesh import run                                         # noqa: E402,F401


def main(people, out):
    from assistive_mujoco.envs.dressing import DressingEnv
    DressingEnv.EVERY_PHYSICS_STEP = True
    sizes.finer('0.0025')
    skin('sleeve on')
    lo, hi = map(int, people.split('-'))
    with open(out, 'w', newline='') as f:
        w = csv.DictWriter(f, ('person', 'good', 'up', 'peak_n', 'room_mm', 'nearest', 'chair_most_n', 'chair_end_n'))
        w.writeheader()
        for p in range(lo, hi + 1):
            room, chair = [1.0, ''], []

            def watch(u):
                m, d = u.sim.model, u.sim.data
                name = lambda g: m.body(int(m.geom_bodyid[g])).name                                      # noqa: E731
                if not hasattr(watch, 'arm'):
                    arm = {u.elbow_id, u.wrist_id, u.shoulder_id}
                    watch.arm = [g for g in range(m.ngeom) if m.geom_bodyid[g] in arm and m.geom_contype[g]]
                    watch.chair = [g for g in range(m.ngeom) if 'wheelchair' in name(g) and (m.geom_contype[g] or m.geom_conaffinity[g])]
                for a in watch.arm:
                    for c in watch.chair:
                        x = mujoco.mj_geomDistance(m, d, a, c, 1.0, None)
                        if x < room[0]:
                            room[:] = x, '%s, %s' % (name(a), m.geom(c).name)
                chair.append(sum(float(np.linalg.norm(q)) for _, _, q, _ in u.sleeve.contacts(watch.chair)))
            r = sleeve.episode((ROBOTS[p % 5], SIX[p // 5 % 6], 'way, by the elbow', p), watch=watch)
            row = dict(person=p, good=r['good'], up=r['up'], peak_n=r['peak_n'], room_mm=round(1000 * room[0]), nearest=room[1], chair_most_n=round(max(chair), 2), chair_end_n=round(chair[-1], 2))
            w.writerow(row)
            f.flush()
            print(row, r['error'], flush=True)


if __name__ == '__main__':
    main(*sys.argv[1:])
