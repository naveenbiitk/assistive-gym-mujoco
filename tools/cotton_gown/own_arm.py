"""How hard the model presses a person's own arms and trunk together, before any gown or robot is there (N).

    python -m tools.cotton_gown.own_arm real 557000-557039 > own_arm.csv
"""
import os
import sys

import mujoco
import numpy as np


def own_press(number, kind, pose='level', seconds=2.0):
    """The hardest contact between two of the person's own parts, and which."""
    from tools.cotton_gown.people import HUMAN, Alone
    e = type('Alone_%d_%s_%s' % (number, kind, pose), (Alone,), dict(WHO=(number, kind, pose), __module__='tools.cotton_gown.people'))()
    e.reset(seed=number)
    for _ in range(round(10 * seconds)):
        e.update_human_targets()
        e.sim.step()
    m, d, f, most = e.sim.model, e.sim.data, np.zeros(6), (0.0, '')
    for i in range(d.ncon):
        g = d.contact[i].geom
        names = [m.body(m.geom_bodyid[k]).name for k in g if k >= 0]
        if len(names) == 2 and all(n.startswith(HUMAN) for n in names):
            mujoco.mj_contactForce(m, d, i, f)
            most = max(most, (float(np.linalg.norm(f[:3])), ' on '.join(n.split('/')[-1] for n in reversed(names))))
    return most


if __name__ == '__main__':
    from tools.cotton_gown.run import people
    os.environ.update(ASSISTIVE_FRICTION='true', ASSISTIVE_BODY='real')
    print('kind,person,own_n,what')
    for n in people(sys.argv[2]):
        print('%s,%d,%.0f,%s' % (sys.argv[1], n, *own_press(n, sys.argv[1])), flush=True)
