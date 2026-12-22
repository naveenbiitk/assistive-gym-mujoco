"""The poses of PLAN.md with the five robots: old script, new script and the learned policy on the same people.

    python -m tools.arm_pose.robots --people 5200-5205 --ckpt best.pt --out dev.csv --workers 8
    python -m tools.arm_pose.robots --summarize dev.csv
"""
import argparse
import csv
import multiprocessing as mp
import os
import time

os.environ.setdefault('OMP_NUM_THREADS', '1')

import numpy as np

from tools.dressing_path.run import LIMITS, ROBOTS, sign_test

POSES = '90/30,75/30,90/45,90/60,105/30,105/45'
WHO = 'old,adaptive,policy'
FIELDS = ('robot', 'elbow', 'shoulder', 'who', 'person', 'dressed', 'peak_n', 'limit_n', 'steps', 'elbow_real', 'shoulder_real', 'gender', 'impairment', 'error')


def episode(job):
    """One person, one pose, one robot; every controller starts from the same reset."""
    robot, elbow, shoulder, who, person, sway, ckpt = job
    import assistive_mujoco  # noqa: F401
    from tools.dressing_path.teacher import PATHS, PathTeacher, bend
    from tools.generalization import variants
    from tools.rl_wrappers import HistoryObsWrapper
    pair, out = 'Dressing' + robot, []
    rng = np.random.default_rng([person, 31])                   # size and sway as in hand.py
    size = float(rng.uniform(0.92, 1.08))
    rng.uniform(-0.05, 0.05, 3)
    e, s = np.array([elbow, shoulder]) + rng.uniform(-sway, sway, 2)
    env = HistoryObsWrapper(variants.make('assistive_mujoco/%s-v0' % pair, size, size, {'j_left_elbow': -np.radians(e - 90.0), 'j_left_shoulder_x': -np.radians(s - 45.0)}))
    for w in who.split(','):
        row = [robot, elbow, shoulder, w, person]
        try:
            obs, _ = env.reset(seed=person)
            u = env.unwrapped
            x = [u.sim.data.xpos[i].copy() for i in (u.shoulder_id, u.elbow_id, u.wrist_id)]
            real = bend(*x), float(np.degrees(np.arccos((x[0] - x[1])[2] / np.linalg.norm(x[0] - x[1]))))
            if w == 'policy':
                from tools import distill_dagger as dd
                student = dd._policy(ckpt)
                act = lambda o: student.act(pair, o)                                              # noqa: E731
            else:
                teacher = PathTeacher(u, **PATHS[w])
                act = lambda o: np.clip(teacher.action(), -1, 1)                                  # noqa: E731
            peak, n = 0.0, 0
            while True:
                obs, _, term, trunc, info = env.step(act(obs))
                peak, n = max(peak, float(info['total_force_on_human_newtons'])), n + 1
                if term or trunc:
                    break
            out.append(row + [int(info['task_success']), round(peak, 3), LIMITS[pair], n, round(real[0], 1), round(real[1], 1), u.gender, u.impairment, ''])
        except Exception as x:
            out.append(row + [0, '', LIMITS[pair], 0, '', '', '', '', '%s: %s' % (type(x).__name__, str(x)[:70])])
    env.close()
    return out


def ok(r):
    return int(r['dressed'])


def within(r):
    return int(ok(r) and float(r['peak_n']) <= float(r['limit_n']))


def cells(path):
    c = {}
    with open(path) as f:
        for r in csv.DictReader(f):
            c.setdefault((r['elbow'] + '/' + r['shoulder'], r['who']), {})[r['robot'], r['person']] = r
    return c


def summarize(path):
    c = cells(path)
    who = list(dict.fromkeys(k[1] for k in c))
    print('| elbow/raised | ' + ' | '.join('%s: dressed / within limit / median peak N' % w for w in who) + ' |\n|---|' + '---:|' * len(who))
    for p in dict.fromkeys(k[0] for k in c):
        print('| %s | ' % p + ' | '.join('%d / %d of %d / %.1f' % (sum(map(ok, v)), sum(map(within, v)), len(v), np.median([float(r['peak_n'] or 99) for r in v]))
                                         for v in (list(c[p, w].values()) for w in who)) + ' |')
    err = [r['error'] for v in c.values() for r in v.values() if r['error']]
    print('episodes', sum(map(len, c.values())), 'errors', len(err), sorted(set(e[:60] for e in err))[:3])


def better(c, a, b, g):
    d = [g(c[a][k]) - g(c[b][k]) for k in c[a] if k in c[b]]
    return d.count(1), d.count(-1), sign_test(d.count(1), d.count(-1))


def main():
    a = argparse.ArgumentParser()
    a.add_argument('--people', default='5200-5205')
    a.add_argument('--poses', default=POSES)
    a.add_argument('--who', default=WHO)
    a.add_argument('--sway', type=float, default=5.0)
    a.add_argument('--ckpt')
    a.add_argument('--workers', type=int, default=8)
    a.add_argument('--out')
    a.add_argument('--summarize')
    a = a.parse_args()
    if a.summarize:
        return summarize(a.summarize)
    lo, _, hi = a.people.partition('-')
    jobs = [(r, *map(int, p.split('/')), a.who, s, a.sway, a.ckpt) for s in range(int(lo), int(hi or lo) + 1) for p in a.poses.split(',') for r in ROBOTS]
    t = time.time()
    with open(a.out, 'x', newline='') as f, mp.Pool(a.workers, maxtasksperchild=8) as pool:
        w = csv.writer(f)
        w.writerow(FIELDS)
        for rows in pool.imap_unordered(episode, jobs):
            w.writerows(rows)
            f.flush()
    print('%d scenes, %.0f s' % (len(jobs), time.time() - t))
    summarize(a.out)


if __name__ == '__main__':
    main()
