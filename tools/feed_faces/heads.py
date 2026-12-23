"""How every person holds the head at the start (degrees down, turned, leaned): ``python -m tools.feed_faces.heads 1210000 300 out.csv``"""
import csv
import os
import sys
from concurrent.futures import ProcessPoolExecutor

os.environ.setdefault('ASSISTIVE_BODY', 'real')

import numpy as np


def one(seed):
    from assistive_mujoco.envs.feeding_envs import FeedingJacoEnv
    from tools.feed_faces.person import with_mouths
    from tools.feed_faces.spoons import with_spoon
    env = with_mouths(with_spoon(FeedingJacoEnv, 'flat'))()
    env.reset(seed=seed)
    R = env.sim.data.xmat[env.head_id].reshape(3, 3)
    out = -R[:, 1]
    deg = lambda x: round(float(np.degrees(x)), 1)
    row = dict(seed=seed, down=deg(-np.arcsin(out[2])), turned=deg(np.arctan2(out[0], -out[1])), leaned=deg(np.arcsin(R[2, 0])),
               gap_mm=round(1000 * env.way['gap'], 1), width_mm=round(1000 * env.face.width, 1))
    env.close()
    return row


if __name__ == '__main__':
    first, n = int(sys.argv[1]), int(sys.argv[2])
    with ProcessPoolExecutor(4) as pool:
        rows = list(pool.map(one, range(first, first + n)))
    with open(sys.argv[3], 'w', newline='') as f:
        w = csv.DictWriter(f, list(rows[0]), lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
