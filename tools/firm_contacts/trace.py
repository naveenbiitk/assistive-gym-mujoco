"""Where on the person the sleeve presses, step by step (hub card #512): python -m tools.firm_contacts.trace ROBOT COND METHOD PERSON [least N to print]"""
import sys
from collections import defaultdict

import numpy as np

from tools.compare import sizes, sleeve
from tools.firm_contacts import finer
from tools.firm_contacts.contact import METER, install

install()
finer.install()


def main():
    robot, cond, name, person, least = *sys.argv[1:4], int(sys.argv[4]), float(sys.argv[5]) if len(sys.argv) > 5 else 3.0
    from assistive_mujoco.envs.dressing import DressingEnv
    DressingEnv.EVERY_PHYSICS_STEP = True
    sizes.finer('0.0025')
    count = [0]

    def watch(u):
        count[0] += 1
        m, d = u.sim.model, u.sim.data
        by, deep, rings = defaultdict(float), 0.0, defaultdict(float)
        n = u.sleeve.N_AROUND
        for geom, point, force, dist in u.sleeve.contacts(u.human.geoms):
            force = float(np.linalg.norm(force))
            body = m.body(int(m.geom_bodyid[geom])).name
            by[body] += force
            deep = max(deep, -1000 * dist)
            rings[int(np.argmin(np.linalg.norm(u.sleeve.positions() - point, axis=1))) // n] += force
        if sum(by.values()) >= least:
            print('step %3d  %5.1f N  deepest %4.1f mm  ' % (count[0], sum(by.values()), deep), {k.split('/')[-1]: round(v, 1) for k, v in sorted(by.items(), key=lambda x: -x[1])[:4]}, ' ring', {k: round(v, 1) for k, v in sorted(rings.items(), key=lambda x: -x[1])[:3]})
    METER.clear()
    r = sleeve.episode((robot, cond, name, person), watch=watch)
    print({k: r.get(k) for k in ('good', 'up', 'peak_n', 'at', 'cloth_n', 'robot_n', 'error')}, METER.row())


if __name__ == '__main__':
    main()
