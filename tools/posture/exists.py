"""For how many people does another posture of the arm exist at all? Joints only, no cloth, before the pull begins (card 413).

    python tools/friction/friction.py cone=1,impratio=100 tools.posture.exists --people 511000-511299 --out rows.csv

For every person: the smallest room (cm) of the robot's links from the person on the rest of the script's path, as the script's arm would go; where that is under 3 cm, also with a chain of postures
that starts where the arm is (the hand held still, then drawn along the path: ``own``), with a chain of any postures found from its end at the shoulder (``any``), and with the best such chain that the
arm can reach through the air (``reach``). The person is where the robot is told, 2 cm wrong.
"""
import argparse
import csv
import multiprocessing as mp
import os
import time

os.environ.setdefault('OMP_NUM_THREADS', '1')

import numpy as np                                                                                       # noqa: E402

FIELDS = ('robot', 'cond', 'person', 'now', 'script', 'own', 'any', 'reach', 'seconds', 'error')


def one(job):
    from tools.compare import sleeve
    from tools.foresee.moves import told
    from tools.posture.method import Posture, path_ahead
    from tools.tuned_script import run as script
    robot, cond, _, person = job
    row, t0, least = dict(robot=robot, cond=cond, person=person, error=''), time.time(), lambda R: round(100 * float(np.min([r[:-2].min() for r in R])), 1)        # noqa: E731
    try:
        env, way, _ = sleeve.start(robot, cond, person)
        u = env.unwrapped
        m = Posture('plan', u, way, person)
        t, arm, P, q = m.t, m.arm, m.planner, u.sim.data.qpos[u.robot_qadr].copy()
        arm.see()
        H, G, _, now = path_ahead(u, t, arm)
        H = H[G > 0.5]
        row.update(now=least(now[:1]), script=least(now))
        if row['script'] < 3:
            Q = P.search(q, H)[0][2]
            row['own'] = least(P.relax(Q, H)[1]) if len(Q) == len(H) else ''
            P.keep = int(m.v['back'])
            some = [P.relax(way, H[::-1])[1] for _, _, way, _ in P.search(q, H[::-1], anywhere=True, many=3) if len(way) == len(H)]
            row['any'] = max(map(least, some), default='')
            _, e, w = told(u, t.wrong)
            found = P.from_the_end(q, H, w - e)
            row['reach'] = least(found[3]) if found else ''
    except Exception as err:                                                                             # noqa: BLE001
        script._ENVS.clear()
        row['error'] = '%s: %s' % (type(err).__name__, str(err)[:90])
    row['seconds'] = round(time.time() - t0)
    return row


def main():
    from tools.compare.run import LOCKED, jobs_of
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('--people', required=True)
    a.add_argument('--workers', type=int, default=4)
    a.add_argument('--out', required=True)
    a = a.parse_args()
    people = [p for t in a.people.split(',') for p in range(int(t.split('-')[0]), int(t.split('-')[-1]) + 1)]
    assert not set(people) & set(LOCKED)
    R = []
    with open(a.out, 'w', newline='') as f, mp.get_context('spawn').Pool(a.workers, maxtasksperchild=20) as pool:
        w = csv.DictWriter(f, FIELDS, restval='')
        w.writeheader()
        for r in pool.imap_unordered(one, [j for g in jobs_of('sleeve on', ['x'], people) for j in g]):
            w.writerow(r), f.flush()
            R.append(r)
    ran = [r for r in R if not r['error']]
    near = [r for r in ran if r['script'] < 2]
    ok = lambda k, r: r.get(k, '') != '' and r[k] >= 2                                                   # noqa: E731
    print('%d people, %d with a start; the script\'s arm would come closer than 2 cm to %d; of these at least 2 cm with a chain from where the arm is: %d, with any chain: %d, with one it can reach: %d, with one or the other: %d' % (
        len(R), len(ran), len(near), sum(ok('own', r) for r in near), sum(ok('any', r) for r in near), sum(ok('reach', r) for r in near), sum(ok('own', r) or ok('reach', r) for r in near)))


if __name__ == '__main__':
    main()
