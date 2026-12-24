"""Which sides of the arm get washed: python sides.py lying 730000 20 [procs]

A patch's side is where it looked while the arm lay on the bed, before anybody touched it: up, down (the underside), out (away from the trunk) or in (towards it).
"""
import json
import os
import sys
from multiprocessing import Pool

import numpy as np

import run_test
import scene

SIDES = 'up', 'out', 'in', 'down'


def one(job):
    way, person = job
    b = run_test.make(way)[0](scene.draw(person))
    read, look = b.read, []

    def first(k):
        if not look and b.stage != 'the arm lies':
            d, flat = b.d, b.skin * [1, 1, 0]
            n = np.where(b.part[:, None] == 0, flat @ d.geom_xmat[b.gu].reshape(3, 3).T, flat @ d.geom_xmat[b.gf].reshape(3, 3).T)
            n /= np.linalg.norm(n, axis=1)[:, None]
            steep = np.sqrt(0.5)
            look.append(np.where(n[:, 2] > steep, 0, np.where(n[:, 2] < -steep, 3, np.where(n[:, 0] < 0, 1, 2))))
        read(k)
    b.read = first
    r = b.go()
    clean = b.wipes >= scene.WIPES
    return dict(way=way, person=person, washed=r['washed'], **{s: round(100 * float(clean[look[0] == i].mean()), 1) for i, s in enumerate(SIDES)})


if __name__ == '__main__':
    way, start, count = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
    with Pool(int(sys.argv[4]) if len(sys.argv) > 4 else 4, maxtasksperchild=1) as pool:
        R = pool.map(one, [(way, p) for p in range(start, start + count)], 1)
    folder = os.path.join(run_test.HERE, 'results', 'sides')
    os.makedirs(folder, exist_ok=True)
    with open(os.path.join(folder, way + '.jsonl'), 'w') as f:
        f.writelines(json.dumps(r) + '\n' for r in R)
    print(way, ', '.join('%s %.0f %%' % (s, np.mean([r[s] for r in R])) for s in ('washed', *SIDES)))
