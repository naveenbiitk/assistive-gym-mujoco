"""Other starting postures for the robot in the same scene (card 350).

    python -m tools.dressing_path.starts ceiling --scenes FILE.csv --tries 12 --workers 4 --out rows.csv

The scene takes the first posture that reaches the start and is clear of the person. It does not look at the path that follows.
"""
import argparse
import csv
import multiprocessing as mp
import os

os.environ.setdefault('OMP_NUM_THREADS', '1')

import numpy as np                                                                                       # noqa: E402

from tools.tuned_script import run as script                                                             # noqa: E402

WAY = 'hand|thread=0.08|by_length=1'
FIELDS = ('robot', 'cond', 'person', 'start', 'up', 'peak_n', 'cloth_n', 'robot_n', 'steps', 'error', 'joints')


def other_start(u, person, number):
    """From now on this scene starts with its ``number``-th other posture (0: the scene's own). The person and everything else stay the
    same: the scene's own draw is made first, so its random numbers go on as before."""
    if not hasattr(u, 'own_init_robot_pose'):
        u.own_init_robot_pose = u.init_robot_pose

    def init(*a, **k):
        u.own_init_robot_pose(*a, **k)
        if number:
            own, u.np_random = u.np_random, np.random.default_rng([350, person, number])
            try:
                u.own_init_robot_pose(*a, **k)
            finally:
                u.np_random = own
        u.started_at = u.sim.data.qpos[u.robot_qadr].copy()
    u.init_robot_pose = init


def one(job):
    robot, cond, person, number = job
    u = script.env_of(robot, cond).unwrapped
    other_start(u, person, number)
    r = script.episode((robot, cond, WAY, person, script.HAND))
    up, peak, steps, error, cloth, own = r[4:10]
    return robot, cond, person, number, up, peak, cloth, own, steps, error, ' '.join('%.2f' % q for q in getattr(u, 'started_at', ()))


def several(jobs):
    return [one(j) for j in jobs]


def ceiling(a):
    with open(a.scenes) as f:
        scenes = [(r['robot'], r['cond'], int(r['person'])) for r in csv.DictReader(f) if r['way'] == 'hand|thread=0.08' and float(r['robot_n']) > 10]
    jobs = [[(*s, k) for k in range(i, min(i + 5, a.tries + 1))] for i in range(0, a.tries + 1, 5) for s in scenes]
    with open(a.out, 'x', newline='') as f, mp.get_context('spawn').Pool(a.workers, maxtasksperchild=6) as pool:
        w = csv.writer(f)
        w.writerow(FIELDS)
        for rows in pool.imap_unordered(several, jobs):
            w.writerows(rows)
            f.flush()
    summarize(a.out)


def good(r):
    return not r['error'] and script.good(float(r['up']), float(r['peak_n']))


def summarize(path):
    with open(path) as f:
        R = list(csv.DictReader(f))
    S = {}
    for r in R:
        S.setdefault((r['robot'], r['person'], r['cond']), []).append(r)
    for s, v in sorted(S.items()):
        own, other = [r for r in v if r['start'] == '0'], [r for r in v if r['start'] != '0']
        print('%-7s %s %-15s own start: %s | others good %d of %d, own arm presses in %d, not up in %d' % (
            *s, 'good' if own and good(own[0]) else 'bad', sum(map(good, other)), len(other), sum(float(r['robot_n']) > 10 for r in other), sum(float(r['up']) < 0.6 for r in other)))
    print('scenes with a start that works: %d of %d' % (sum(any(map(good, v)) for v in S.values()), len(S)))


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('what', choices=('ceiling', 'summarize'))
    p.add_argument('--scenes')
    p.add_argument('--tries', type=int, default=12)
    p.add_argument('--workers', type=int, default=4)
    p.add_argument('--out', required=True)
    a = p.parse_args()
    ceiling(a) if a.what == 'ceiling' else summarize(a.out)


if __name__ == '__main__':
    main()
