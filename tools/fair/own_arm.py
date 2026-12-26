"""How hard the body model presses a sleeve person's own arm and trunk together at the start, before the robot does anything (N). Card 425 found arms held forward that run into a thick chest.

    ASSISTIVE_FRICTION=true python -m tools.fair.own_arm real 562000-562149 > own_arm.csv
"""
import os
import sys

if __name__ == '__main__':
    os.environ.update(ASSISTIVE_BODY='real' if sys.argv[1] == 'real' else 'tubes', ASSISTIVE_SIZES=sys.argv[1], ASSISTIVE_STEP='0.005')

import mujoco                                                                                            # noqa: E402
import numpy as np                                                                                       # noqa: E402

ARM, REST = ('upperarm', 'forearm', 'hand'), ('chest', 'waist', 'hip', 'thigh', 'neck', 'head', 'pecs')


def one(p):
    from tools.compare import sizes, sleeve
    from tools.dressing_path.run import ROBOTS, SIX
    sizes.finer('0.005')
    robot, cond = ROBOTS[p % 5], SIX[p // 5 % 6]
    try:
        u = sleeve.start(robot, cond, p)[0].unwrapped
    except Exception as x:                                                                               # noqa: BLE001
        return p, robot, cond, '', '', type(x).__name__, ''
    m, d, f, human = u.sim.model, u.sim.data, np.zeros(6), set(int(g) for g in u.human_geoms)
    name, most, what = lambda g: m.body(m.geom_bodyid[g]).name.split('/')[-1], [], ''                    # noqa: E731
    for k in range(10):                                                 # a second: the robot stands still
        u.step(np.zeros(u.action_robot_len, np.float32))
        now = 0.0
        for i in range(d.ncon):
            a, b = (int(g) for g in d.contact[i].geom)
            if a in human and b in human and any(x in name(a) + name(b) for x in ARM):
                mujoco.mj_contactForce(m, d, i, f)
                if np.linalg.norm(f[:3]) > now:
                    now, what = float(np.linalg.norm(f[:3])), name(a) + ' on ' + name(b)
        most.append(now)
    return p, robot, cond, u.gender, sizes.about(p, u.gender).get('arm_cm', ''), round(float(np.median(most[5:]))), what


if __name__ == '__main__':
    from multiprocessing import get_context
    lo, hi = map(int, sys.argv[2].split('-'))
    print('person,robot,posture,gender,arm_cm,own_n,what')
    with get_context('spawn').Pool(int(os.environ.get('WORKERS', 2)), maxtasksperchild=8) as pool:
        for r in pool.imap(one, range(lo, hi + 1)):
            print(*r, sep=',', flush=True)
