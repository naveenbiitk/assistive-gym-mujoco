"""How hard the model presses a person's own arms and trunk together in the gown's scene, before any gown or robot is there (hub card #453).

    ASSISTIVE_CHEST=measured python -m tools.own_arm.seated real 557000-557039 > rows.csv

``ASSISTIVE_CHEST`` trunk (as before) or measured; ``ASSISTIVE_ARMPIT`` true or false takes only one half of the repair, for the ablation. A minute for 80 people.
Columns: overlap and press at the start, the hardest press in the two seconds after it and at their end (N), how far the arm that moved most went (mm), degrees each arm was opened.
"""
import os
import sys

os.environ.update(ASSISTIVE_FRICTION='true', ASSISTIVE_BODY='real')

import mujoco                                                                                            # noqa: E402
import numpy as np                                                                                       # noqa: E402

COLUMNS = 'person,gender,impairment,arm_cm,waist_cm,overlap_mm,start_n,most_n,end_n,elbow_mm,shoulder_mm,opened_left,opened_right'


def own(sim):
    """(hardest contact between two parts of the person, N; how deep the deepest is, mm)."""
    m, d, f, n, deep = sim.model, sim.data, np.zeros(6), 0.0, 0.0
    for i in range(d.ncon):
        names = [m.body(m.geom_bodyid[g]).name for g in d.contact[i].geom if g >= 0]
        if len(names) == 2 and all(x.startswith('human/') for x in names):
            mujoco.mj_contactForce(m, d, i, f)
            n, deep = max(n, float(np.linalg.norm(f[:3]))), max(deep, -1000 * float(d.contact[i].dist))
    return n, deep


def one(number, kind, pose='level'):
    from assistive_mujoco.envs.human_creation import body_name
    from tools.cotton_gown.people import Alone, arm_radius
    from tools.hoop_off import sizes
    e = type('Alone_%d_%s_%s' % (number, kind, pose), (Alone,), dict(WHO=(number, kind, pose), __module__='tools.cotton_gown.people'))()
    e.reset(seed=number)
    m, d = e.sim.model, e.sim.data
    at = lambda j: np.array([d.xpos[m.body(body_name('%s_%s' % (s, j))).id] for s in ('left', 'right')])         # noqa: E731
    (start, deep), elbows, shoulders, press = own(e.sim), at('elbow'), at('shoulder'), []
    for _ in range(20):
        e.update_human_targets()
        e.sim.step()
        press.append(own(e.sim)[0])
    went = lambda a, b: 1000 * np.linalg.norm(a - b, axis=1).max()                                               # noqa: E731
    opened = getattr(e.human, 'opened', {})
    waist = sizes.waist(sizes.body(number, e.gender)[1], e.gender) if kind == 'real' else float('nan')
    return (number, e.gender, e.impairment, '%.1f' % (200 * np.pi * arm_radius(number, kind, e.gender)), '%.1f' % waist, *('%.0f' % v for v in (deep, start, max(press), press[-1], went(at('elbow'), elbows), went(at('shoulder'), shoulders))),
            opened.get('left', 0.0), opened.get('right', 0.0))


if __name__ == '__main__':
    from tools.cotton_gown.run import people
    print(COLUMNS)
    for n in people(sys.argv[2]):
        print(*one(n, sys.argv[1]), sep=',', flush=True)
