"""How hard the body model presses the person's own parts together at the start of the sleeve tasks, before the robot does anything (N). Card 425 found arms held forward that real US sizes push into the chest with thousands of N,
a fault of the model; card 453 repairs it. Here it is only counted.

    ASSISTIVE_FRICTION=true python -m tools.moist_skin.own_arm --people 598600-598649 --sizes real --out own_arm.csv
"""
import argparse
import csv
import multiprocessing as mp
import os

import mujoco
import numpy as np


def press(u):
    """The hardest contact between two of the person's own parts, and which."""
    m, d, f, most = u.sim.model, u.sim.data, np.zeros(6), (0.0, '')
    human = {m.geom_bodyid[g] for g in u.human.geoms}
    for i in range(d.ncon):
        b = [m.geom_bodyid[k] for k in d.contact[i].geom if k >= 0]
        if len(b) == 2 and all(k in human for k in b):
            mujoco.mj_contactForce(m, d, i, f)
            most = max(most, (float(np.linalg.norm(f[:3])), ' on '.join(sorted(m.body(k).name.split('/')[-1] for k in b))))
    return most


def one(x):
    from tools.compare import sizes, sleeve
    from tools.compare.run import ROBOTS, SIX
    from tools.tuned_script import run as script
    size, task, p = x
    sizes.choose('sleeve on', size)
    sizes.finer('0.005')
    robot, cond = ROBOTS[p % 5], SIX[p // 5 % 6] if task == 'sleeve on' else 'nominal'
    try:
        env, _, _ = sleeve.start(robot, cond, p, 'way')
        u, n, what = env.unwrapped, 0.0, ''
        for _ in range(10):                                             # one second, the robot stands still
            env.step(np.zeros(env.action_space.shape, np.float32))
            n, what = press(u)
        r = dict(own_n=round(n, 1), what=what, arm_cm=round(200 * np.pi * script.arm_radius(u), 1), error='')
    except Exception as e:                                                                               # noqa: BLE001
        r = dict(own_n='', what='', arm_cm='', error='%s: %s' % (type(e).__name__, str(e)[:90]))
    script._ENVS.clear()
    return dict(task=task, sizes=size, person=p, robot=robot, cond=cond, **r)


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('--people', required=True)
    a.add_argument('--sizes', default='real')
    a.add_argument('--workers', type=int, default=4)
    a.add_argument('--out', required=True)
    a = a.parse_args()
    assert os.environ.get('ASSISTIVE_FRICTION') == 'true', 'ASSISTIVE_FRICTION=true'
    from tools.compare.run import LOCKED
    lo, hi = map(int, a.people.split('-'))
    J = [(a.sizes, t, p) for t in ('sleeve on', 'sleeve off') for p in range(lo, hi + 1)]
    assert not LOCKED & {p for *_, p in J}
    with mp.get_context('spawn').Pool(a.workers, maxtasksperchild=4) as pool, open(a.out, 'w', newline='') as f:
        w = None
        for r in pool.imap_unordered(one, J):
            w = w or csv.DictWriter(f, list(r), lineterminator='\n')
            if not f.tell():
                w.writeheader()
            w.writerow(r)
            f.flush()


if __name__ == '__main__':
    main()
