"""Could the robot do it with a plain sponge? python reach.py 730000 40 [procs]

The arm is lifted by the first robot. Then, for each of the six lines round it, the washing robot looks for a posture from which a flat sponge at its wrist can follow that
line without coming near the person, the bed or the other robot. It may start every line afresh, in both directions and with three lengths of stem, which is more than it could
do in one go. Only geometry, no contact. One line per person: the share of each line that it reaches.
"""
import json
import math
import os
import sys
from multiprocessing import Pool

import mujoco
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.dirname(os.path.dirname(HERE))]

import hands  # noqa: E402
import pad  # noqa: E402
import robots  # noqa: E402
import scene  # noqa: E402

STEMS = 0.053, 0.12, 0.20                                              # m


def one(number):
    who = scene.draw(number)
    b, c = robots.RobotHook(who), pad.Pad(who)
    b.run('the arm lies', scene.SETTLE)
    b.lift()
    c.d.qpos[c.adr] = b.d.qpos[b.adr]
    mujoco.mj_forward(c.m, c.d)
    body, rods, h = robots.person(b, b.washes), robots.limb(b), b.holds
    h.k.fk(b.d.qpos[h.adr])
    other = h.k.d.geom_xpos @ h.B.T + h.base, h.k.m.geom_size[:, 0].copy()
    S, E, W = c.seen()
    s = np.arange(c.FROM, np.linalg.norm(E - W) + 0.03 + np.linalg.norm(S - E) - c.armpit, 0.01)
    best = np.zeros((pad.LINES, len(s)), bool)
    for stem in STEMS:
        w = b.stand
        r = robots.Robot('washer', w['base'], stem, robots.UPRIGHT @ hands.about(np.array([0, 1.0, 0]), w['clock']), w['rest'])
        for n in range(pad.LINES):
            way = [(0.1, *c.place(x, 0.0, n * 2 * math.pi / pad.LINES), True, None, None) for x in s]
            for step in (1, -1):
                o = robots.think(r, way[::step], body, rods, other)
                if o[1] is not None:
                    best[n] |= (o[4] < 0.3)[::step]
    return dict(person=number, group=who['group'], lines=[round(100 * float(x)) for x in best.mean(1)], reached=round(100 * float(best.mean()), 1))


def main():
    first, n = int(sys.argv[1]), int(sys.argv[2])
    path = os.path.join(HERE, 'results', 'practice' if first < 710000 else 'test', 'reach.json')
    with Pool(int(sys.argv[3]) if len(sys.argv) > 3 else 4, maxtasksperchild=1) as p:
        R = p.map(one, range(first, first + n), 1)
    with open(path, 'w') as f:
        f.write('[\n' + ',\n'.join(map(json.dumps, R)) + '\n]\n')
    print('reached %.1f %% on average, by line' % np.mean([r['reached'] for r in R]), np.mean([r['lines'] for r in R], 0).round())


if __name__ == '__main__':
    main()
