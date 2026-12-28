"""Which pair of robots can follow both paths at once? A check without cloth and without physics, on development people.

python -m tools.two_robot_sleeves.reach --bases bases.csv      every robot, both sides, a grid of places
python -m tools.two_robot_sleeves.reach --pairs pairs.csv --from bases.csv      every pair, the two best places per side

The rule:
- A robot at one place *follows* a person's path if the end effector stays within 3 cm of it from step 30 on, and no part of the
  robot touches the person, the chair or itself. The controller and joint speeds are the episode's; up to 6 starts are tried.
- It must also stay within 3 cm of the same path moved 8 cm away from its base. (Added after the first 30 development people:
  without it the Panda was placed at the end of its reach and fell up to 7 cm behind at the more bent elbows.)
- Per robot and side the two places with the most people followed go on; ties by the mean smallest distance from the person.
  A robot that follows nobody goes no further.
- A pair *works* for a person if both follow and the robots stay 2 cm apart. The pair that works for the most of 12 scenes (people
  3000 to 3005, usual and more bent elbows) is taken; ties by the mean smallest distance (person, chair, robots; up to 10 cm).
The path is computed for the person sitting still and a sleeve that hangs as in the ideal-hand runs.
"""
import argparse
import csv
import itertools
import json
import multiprocessing as mp
import os

os.environ.setdefault('OMP_NUM_THREADS', '1')

import numpy as np

from tools.two_robot_sleeves.scene import BASES, ROBOTS, SIDES, TwoRobots

PI = np.pi
GRID = {                                  # the left side; x, y, z, yaw of the base frame
    'jaco': list(itertools.product((.35, .45, .55, .7, .85), (-.5, -.3, -.1, .1, .3, .5), (.36, .6, .9, 1.1), (PI / 2,))),
    'panda': list(itertools.product((.35, .45, .55, .7, .85), (-.5, -.3, -.1, .1, .3, .5), (.26, .6, .9, 1.1), (PI / 2, PI))),
    'sawyer': list(itertools.product((.65, .8, .95, 1.1, 1.25), (-.6, -.3, 0., .3, .6), (.975,), (PI - .5, PI, PI + .5))),
    # the Stretch is parked: its arm comes from the front, from the side or from behind
    'stretch': list(itertools.product((.2, .35, .5, .65), (-1.1, -.95, -.8, -.65), (.09,), (PI - .4, PI, PI + .4)))
    + list(itertools.product((.7, .85, 1., 1.15), (-.4, -.2, 0., .2), (.09,), (-PI / 2 - .4, -PI / 2, -PI / 2 + .4)))
    + list(itertools.product((.2, .35, .5, .65), (.9, 1.05, 1.2, 1.35), (.09,), (-.4, 0., .4))),
}


def mirrored(robot, base):
    """The same place at the person's right. The Stretch's arm points to its own right, the others' forward."""
    x, y, z, yaw = base
    return -x, y, z, (2 if robot == 'stretch' else 1) * PI - yaw


def scene(left, right, person, bent, bases):
    g = TwoRobots(left, right, bent, person, bases=bases, cloth=False)
    g.env.reset(seed=person)
    g.start_hands()
    g.classify()
    return g


def places(job):
    robot, person, bent = job
    g, rows = scene(robot, robot, person, bent, {}), []
    for i, base in enumerate(GRID[robot]):
        for s in SIDES:
            g.arms[s].place(base if s == 'left' else mirrored(robot, base))
        for s in SIDES:
            room = g.base_room(s) if not g.env.robot.mobile else 0.1
            t = g.tries(s, np.random.default_rng([person, i]), 6) if room > 0.01 else []
            err, near = (t[0][1], t[0][2]) if t else (9.0, np.full(4, -1.0))
            ok, far = err < 0.03 and (near[:3] > 0).all(), 9.0
            if ok:
                goals = g.planned(s)
                away = goals.mean(axis=0)[:2] - g.arms[s].robot.base_pose()[0][:2]
                far = g.follow(s, goals + 0.08 * np.r_[away / np.linalg.norm(away), 0.0], t[0][3][0], every=1000)[0]          # only the reach: what it would touch there does not matter
            rows.append((robot, s, i, person, bent, int(ok and far < 0.03), round(err, 4), round(far, 4), round(near[0], 4), round(near[1], 4), round(room, 4)))
    return rows


def best_places(path, keep=2):
    with open(path) as f:
        rows = list(csv.DictReader(f))
    out = {}
    for robot in ROBOTS:
        for s in SIDES:
            v = [r for r in rows if r['robot'] == robot and r['side'] == s]
            rank = sorted({r['place'] for r in v}, key=lambda i: tuple(-np.mean([(int(r['follows']), min(max(float(r['person_m']), -.1), .1), -float(r['error_m'])) for r in v if r['place'] == i], axis=0)))
            q = [r for r in v if r['place'] == rank[0]]
            out[robot, s] = [int(i) for i in rank[:keep]] if any(int(r['follows']) for r in q) else []
            print('| %s | %s | %s | %d/%d | %.3f | %.3f |' % (robot, s, tuple(round(x, 2) for x in (GRID[robot][int(rank[0])] if s == 'left' else mirrored(robot, GRID[robot][int(rank[0])]))), sum(int(r['follows']) for r in q), len(q),
                                                           np.median([float(r['error_m']) for r in q]), np.mean([float(r['person_m']) for r in q])))
    return out


def pair(job):
    left, right, person, bent, combos = job
    g, rows = scene(left, right, person, bent, {}), []
    for i, j in combos:
        g.bases = dict(left=GRID[left][i], right=mirrored(right, GRID[right][j]))
        b = g.choose(np.random.default_rng([person, 9]))
        if b is None:
            rows.append((left, right, i, j, person, bent, 0, 9, 9, -1, -1, -1))
            continue
        l, r = b['left'], b['right']
        near = min(l[2][:2].min(), r[2][:2].min())
        ok = l[1] < .03 and r[1] < .03 and (l[2][:3] > 0).all() and (r[2][:3] > 0).all() and b['gap'] > .02
        rows.append((left, right, i, j, person, bent, int(ok), round(l[1], 4), round(r[1], 4), round(min(l[2][0], r[2][0]), 4), round(near, 4), round(b['gap'], 4)))
    return rows


def summary(path):
    with open(path) as f:
        rows = list(csv.DictReader(f))
    n = lambda r, k: float(r[k])                                                                      # noqa: E731
    table = []
    for k in {(r['left'], r['right'], r['left_place'], r['right_place']) for r in rows}:
        v = [r for r in rows if (r['left'], r['right'], r['left_place'], r['right_place']) == k]
        table.append((sum(int(r['works']) for r in v), np.mean([max(min(n(r, 'near_m'), n(r, 'robots_m')), -.1) for r in v]), k, len(v),
                      sum(n(r, 'left_error_m') < .03 for r in v), sum(n(r, 'right_error_m') < .03 for r in v), sum(n(r, 'person_m') > 0 for r in v), sum(n(r, 'robots_m') > .02 for r in v)))
    table.sort(reverse=True)
    print('| Left + right | Works | Left within 3 cm | Right within 3 cm | Clear of the person | Robots 2 cm apart | Mean smallest distance, m |\n|---|---:|---:|---:|---:|---:|---:|')
    chosen, out = set(), {}
    for w, near, k, m, a, b, c, d in table:
        if k[:2] not in chosen:
            chosen.add(k[:2])
            print('| %s + %s | %d/%d | %d | %d | %d | %d | %.3f |' % (*k[:2], w, m, a, b, c, d, near))
            out['%s+%s' % k[:2]] = dict(left=GRID[k[0]][int(k[2])], right=mirrored(k[1], GRID[k[1]][int(k[3])]), works=w, of=m, near=round(float(near), 4))
    print('taken:', '%s + %s' % table[0][2][:2])
    return out


def main():
    a = argparse.ArgumentParser()
    a.add_argument('--bases')
    a.add_argument('--pairs')
    a.add_argument('--from', dest='src')
    a.add_argument('--summarize')
    a.add_argument('--workers', type=int, default=4)
    a = a.parse_args()
    if a.summarize:
        with open(BASES, 'w') as f:
            json.dump(summary(a.summarize), f, indent=1)
        return
    if a.bases:
        out, work, head = a.bases, places, 'robot side place person bend follows error_m error_far_m person_m chair_m base_m'
        jobs = [(r, p, b) for p in (3000, 3001, 3002) for b in (0., 1.) for r in ROBOTS]
    else:
        best = best_places(a.src)
        out, work, head = a.pairs, pair, 'left right left_place right_place person bend works left_error_m right_error_m person_m near_m robots_m'
        jobs = [(l, r, p, b, list(itertools.product(best[l, 'left'], best[r, 'right']))) for p in range(3000, 3006) for b in (0., 1.) for l in ROBOTS for r in ROBOTS
                if best[l, 'left'] and best[r, 'right']]
    with open(out, 'x', newline='') as f, mp.Pool(a.workers, maxtasksperchild=6) as pool:
        w = csv.writer(f)
        w.writerow(head.split())
        for rows in pool.imap_unordered(work, jobs):
            w.writerows(rows)
            f.flush()
    if a.bases:
        best_places(a.bases)
    else:
        summary(a.pairs)


if __name__ == '__main__':
    main()
