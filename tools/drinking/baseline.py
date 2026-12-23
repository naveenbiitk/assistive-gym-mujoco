"""Doing nothing and the old scripted teacher (``tools/rl_teachers.py``) on practice people."""
import argparse, csv, sys
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from tools.drinking.episode import make_env, run

ENVS = {}


def one(job):
    robot, method, seed = job
    from tools.rl_teachers import DrinkingTeacher
    env = ENVS.get(robot) or ENVS.setdefault(robot, make_env(robot))
    make = (lambda e: (lambda: np.zeros(e.action_robot_len))) if method == 'nothing' else (lambda e: DrinkingTeacher(e).action)
    return dict(robot=robot, method=method, **run(env, seed, make))


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--robots', default='Jaco,Sawyer'); p.add_argument('--methods', default='nothing,teacher')
    p.add_argument('--first', type=int, default=600000); p.add_argument('--n', type=int, default=20)
    p.add_argument('--out', required=True)
    a = p.parse_args()
    jobs = [(r, m, s) for r in a.robots.split(',') for m in a.methods.split(',') for s in range(a.first, a.first + a.n)]
    with ProcessPoolExecutor(4) as pool:
        rows = list(pool.map(one, jobs, chunksize=2))
    with open(a.out, 'w', newline='') as f:
        w = csv.DictWriter(f, rows[0].keys()); w.writeheader(); w.writerows(rows)
