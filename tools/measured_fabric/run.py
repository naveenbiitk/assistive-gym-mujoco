"""Sleeve on and sleeve off with a sleeve of measured fabric, the scripts unchanged (hub card #408).

    python -m tools.measured_fabric.run --task ideal --sleeves 'usual;cotton' --people 446000-446029 --out folder
    python -m tools.measured_fabric.run --table folder

Tasks: 'ideal' (no robot, the arm known exactly), 'on' and 'off' as in the one command of card #389, 'on395' and 'off395' with the people and scenes of card #395.
Sleeves: ``ASSISTIVE_SLEEVE`` (sleeve.py). One file per task and sleeve; people that are in it already are not run again.
"""
import argparse
import csv
import glob
import math
import multiprocessing as mp
import os
import time

os.environ.setdefault('OMP_NUM_THREADS', '1')

FIELDS = ('task', 'sleeve', 'method', 'person', 'robot', 'cond', 'counted', 'good', 'up', 'peak_n', 'cloth_n', 'robot_n', 'steps', 'at', 'gender', 'arm_mm', 'error', 'seconds')
LOCKED = range(500000, 500300)
KINDS = ('usual', 'narrow', 'wide', 'long', 'slippery', 'rough', 'stiff', 'heavy')
ON395 = 'hand|thread=0.08|by_length=1|look=12|fit=0.08|thick=1|climb=0.04|on=0.1|ring=1|shift=0.15|room=0.08|hold=8|longer=100|sway=0.03'


def scene(task, p):
    from tools.dressing_path.run import ROBOTS, SIX
    arms = ('same', 'low', 'bent', 'bent and low')
    return {'ideal': (ROBOTS[p % 5], SIX[p // 5 % 6]), 'on': (ROBOTS[p % 5], SIX[p // 5 % 6]), 'off': (ROBOTS[p % 5], arms[p // 5 % 4]),
            'on395': (('Panda', 'Jaco')[p % 2], '%s sleeve' % KINDS[p // 2 % 8]), 'off395': (('Baxter', 'Jaco', 'PR2', 'Panda', 'Sawyer')[p % 5], arms[p % 4])}[task]


def around(u, name, person=None):
    """'around|corner=0.05': the path of ``around.py`` with other numbers. With ``person`` it is told the arm 2 cm wrong, as every method of card #389."""
    import numpy as np
    from tools.measured_fabric.around import Around
    t = Around(u, room=0.08 if person is not None else None, **{k: float(x) for k, x in (m.split('=') for m in name.split('|')[1:])})
    if person is not None:
        e = np.random.default_rng([341, person]).normal(size=3)
        t.wrong = 0.02 * e / np.linalg.norm(e)
    return t


def undress(robot, arm, way, person, on=''):
    """The episode of sleeve off. ``on``: a way of ``around.py`` that puts the sleeve on first, by an ideal hand that knows the arm; with a bow, the bow is then taken away and
    the same 11 cm of the edge stay with the upper arm as with the usual sleeve."""
    from tools.dressing_path import teacher
    from tools.sleeve_off import run as s
    from tools.sleeve_off.grip import TwoGripSleeve
    if not on:
        return s.episode((robot, 'nominal', arm, way, person))
    import numpy as np
    import tools.measured_fabric.around                                # noqa: F401 before the teacher is replaced
    from tools.measured_fabric.ideal import Ideal
    usual, by_garment, walk, hands = teacher.PathTeacher, TwoGripSleeve.held_by_garment, s.Walk, []

    def first(u, **k):                                                  # the script's own teacher, but an ideal hand acts until the sleeve is on
        t = usual(u, **k)
        t.offset = u.sim.data.site_xpos[u.ee_site] - np.concatenate(u.sleeve.triangle_points()).mean(axis=0)
        hands.append(Ideal(u, around(u, on)))
        t.action = hands[-1].action
        return t

    def held_by_garment(sleeve, place):
        hands[-1].hand.restore()                                        # from here on the robot, which has not moved
        hands[-1].hand.u.sim.forward()
        extra = [i for i, k in enumerate(sleeve.held) if min(k, sleeve.N_AROUND - k) > sleeve.NEAR]
        sleeve.sim.data.eq_active[[sleeve.top_eq[i] for i in extra]] = False
        if extra:
            sleeve._weigh([sleeve.held[i] for i in extra], sleeve.N_AROUND * sleeve.RING)
        by_garment(sleeve, place)

        def stay(u, t, pts, *a, **k):
            s.Walk = walk
            return walk(u, t, [u.sim.data.site_xpos[u.ee_site].copy()], *a, **k)
        s.Walk = stay
    teacher.PathTeacher, TwoGripSleeve.held_by_garment = first, held_by_garment
    try:
        return s.episode((robot, 'nominal', arm, way, person))
    finally:
        teacher.PathTeacher, TwoGripSleeve.held_by_garment, s.Walk = usual, by_garment, walk
        for h in hands:
            h.hand.restore()


def ideal(robot, cond, method, person, watch=None):
    """As ``tools.compare.sleeve.episode``, with an ideal hand."""
    import numpy as np
    from tools.compare import sleeve
    make = sleeve.method
    hands = []

    def with_hand(name, u, way, p):
        from tools.measured_fabric.ideal import Ideal
        hands.append(Ideal(u, around(u, name) if name.startswith('around') else make(name, u, way + '|wrong=0', p)))
        return hands[-1]
    sleeve.method = with_hand
    try:
        return sleeve.episode((robot, cond, method, person), watch)
    finally:
        sleeve.method = make
        for h in hands:
            h.hand.restore()
        np.seterr(all='warn')


def one(job):
    task, name, method, person = job
    t, (robot, cond) = time.time(), scene(task, person)
    row = dict(task=task, sleeve=name, method=method, person=person, robot=robot, cond=cond, counted=1)
    if task == 'ideal':
        r = ideal(robot, cond, method, person)
    elif task == 'on':
        from tools.compare import sleeve
        make = sleeve.method
        sleeve.method = lambda name, u, way, p: around(u, name, p) if name.startswith('around') else make(name, u, way, p)
        r = sleeve.episode((robot, cond, method, person))
        sleeve.method = make
    elif task == 'on395':
        from tools.tuned_script import run as s
        r = dict(zip(s.FIELDS, s.episode((robot, cond, ON395, person, tuple(s.HAND)))))
        r['good'] = int(not r['error'] and s.good(r['up'], r['peak_n']))
    else:
        from tools.compare.others import TASKS
        from tools.sleeve_off import run as s
        off, _, on = method.partition('/')                              # 'script/around': taken off by the script, put on before that by ``around.py``
        o = undress(robot, cond, TASKS['sleeve off']['methods'].get(off, off) if task == 'off' else 'ours', person, on)
        r = dict(counted=int(s.was_on(dict(o, up_moved=o.get('up_moved', '')))), good=0, up=o.get('rings_left', ''), peak_n=o.get('off_n', ''), cloth_n=o.get('off_cloth_n', ''), robot_n=o.get('off_robot_n', ''), steps=o.get('off_steps', ''), at=o.get('up_moved', ''), error=o['error'])
        r['good'] = int('off_n' in o and s.good(o))
    row.update({k: v for k, v in r.items() if k in FIELDS and k not in ('robot', 'cond', 'method', 'person')}, seconds=round(time.time() - t, 1))
    return row


def sign(b, w):
    n = b + w
    return min(1.0, 2 * sum(math.comb(n, i) for i in range(min(b, w) + 1)) / 2 ** n) if n else 1.0


def table(folder, against='usual'):
    rows = [r for p in sorted(glob.glob(os.path.join(folder, '*.csv'))) for r in csv.DictReader(open(p))]
    for task in dict.fromkeys(r['task'] for r in rows):
        print('\n%s\n| Sleeve | Method | Good | On at the start | Not up / not off | Over 10 N | Errors | Median N | Better / worse than %s | p |\n%s' % (task, against, '|---' * 10 + '|'))
        T = [r for r in rows if r['task'] == task]
        base = {r['person']: r for r in T if r['sleeve'] == against and r['method'] == 'script'}
        for s, m in dict.fromkeys((r['sleeve'], r['method']) for r in T):
            S = [r for r in T if (r['sleeve'], r['method']) == (s, m)]
            q = [r for r in S if r['counted'] == '1']
            n = sum(int(r['good']) for r in q)
            pairs = [(int(r['good']) and r['counted'] == '1', int(base[r['person']]['good']) and base[r['person']]['counted'] == '1') for r in S if r['person'] in base]
            b, w = sum(x > y for x, y in pairs), sum(x < y for x, y in pairs)
            f = sorted(float(r['peak_n']) for r in q if r['peak_n'] and not r['error'])
            bad = sum(float(r['up'] or 0) > 0 if task.startswith('off') else float(r['up'] or 0) < 0.6 for r in q if not r['error'])
            print('| %s | %s | %.0f %% (%d of %d) | %d of %d | %d | %d | %d | %.1f | %d / %d | %.2g |' % (s, m, 100 * n / max(1, len(q)), n, len(q), len(q), len(S), bad, sum(x > 10 for x in f), sum(bool(r['error']) for r in S), f[len(f) // 2] if f else 0, b, w, sign(b, w)))


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('--task', default='ideal')
    a.add_argument('--sleeves', default='usual;cotton')
    a.add_argument('--methods', default='script')
    a.add_argument('--people')
    a.add_argument('--workers', type=int, default=4)
    a.add_argument('--out')
    a.add_argument('--table')
    a = a.parse_args()
    if a.table:
        return table(a.table)
    os.environ['ASSISTIVE_FRICTION'] = 'true'
    people = [p for x in a.people.split(',') for p in range(int(x.split('-')[0]), int(x.split('-')[-1]) + 1)]
    assert not set(people) & set(LOCKED), 'these people are locked for the final test'
    os.makedirs(a.out, exist_ok=True)
    for name in a.sleeves.split(';'):
        os.environ['ASSISTIVE_SLEEVE'] = name                           # read by the workers, which start afresh for each sleeve
        path = os.path.join(a.out, '%s.%s.csv' % (a.task, name.replace(' ', '_').replace(',', '.').replace('=', '')))
        old = {(r['method'], int(r['person'])) for r in csv.DictReader(open(path))} if os.path.exists(path) else set()
        jobs = [(a.task, name, m, p) for p in people for m in a.methods.split(';') if (m, p) not in old]
        jobs.sort(key=lambda j: scene(a.task, j[3]))                    # the same robot after itself: its scene is built once
        with open(path, 'a', newline='') as f, mp.get_context('spawn').Pool(a.workers, maxtasksperchild=40) as pool:
            w = csv.DictWriter(f, FIELDS, restval='')
            if not old:
                w.writeheader()
            for r in pool.imap_unordered(one, jobs):
                w.writerow(r)
                f.flush()
    table(a.out)


if __name__ == '__main__':
    main()
