"""Why does the robot find no starting posture? (card 368)

    python -m tools.dressing_path.no_start look --people 443000-443199 --workers 4 --out FOLDER      # people.csv and attempts.csv
    python -m tools.dressing_path.no_start show --out FOLDER
    python -m tools.dressing_path.no_start gap --people 443000-443199 --out ROWS.csv                      # room to the person at the check and when the pull begins
    python -m tools.dressing_path.no_start marks --out ROWS.csv [ROWS2.csv]                              # NO_START_PLAN.md

For every person the set-up of ``|thick=1`` (card 358), and the scene's own search for a posture, attempt by attempt. Nothing is changed.
"""
import argparse
import csv
import multiprocessing as mp
import os
from collections import Counter

os.environ.setdefault('OMP_NUM_THREADS', '1')

import mujoco                                                                                            # noqa: E402
import numpy as np                                                                                       # noqa: E402

from tools.tuned_script import run as script                                                             # noqa: E402

PEOPLE = ('robot', 'cond', 'setup', 'person', 'gender', 'found', 'attempts', 'others', 'grip_mm', 'grip_link', 'grip_on', 'hand_top', 'x', 'y', 'z')
GAP = ('robot', 'cond', 'person', 'gender', 'climbed', 'check_mm', 'check_link', 'check_on', 'pull_mm', 'pull_link', 'pull_on', 'hand_moved_mm', 'hand_up_mm', 'gripper_moved_mm', 'error')
TRIES = ('robot', 'cond', 'setup', 'person', 'gender', 'attempt', 'reached', 'why', 'mm', 'link', 'on', 'arm_mm', 'arm_link', 'arm_on')
SETUPS = {'before': '', 'rule': '|thick=1'}
WAY = 'hand|thread=0.08|by_length=1|look=12|fit=0.08|thick=1|climb=0.04'


def nearest(u, A, B, most=0.3):
    """(distance m, robot's body, other body) of the closest pair."""
    m, d, seg, best = u.sim.model, u.sim.data, np.zeros(6), (most, '', '')
    for a in A:
        for b in B:
            x = mujoco.mj_geomDistance(m, d, int(a), int(b), best[0], seg)
            if x < best[0]:
                best = (x, m.body(m.geom_bodyid[a]).name.split('/')[-1], m.body(m.geom_bodyid[b]).name.split('/')[-1])
    return best


def in_hand(u):
    """The robot's geoms that stay where the hand is told to be, whatever the arm does: those of the hand's body and all that hangs from it."""
    m, last = u.sim.model, u.sim.model.site_bodyid[u.ee_site]
    last = m.body_weldid[last]
    out = []
    for g in list(u.robot_moving_geoms) + list(u.tool_geoms):
        b = m.geom_bodyid[g]
        while b and m.body_weldid[b] != last:
            b = m.body_parentid[b]
        if b:
            out.append(g)
    return out


def look(job):
    robot, cond, setup, person = job
    env = script.env_of(robot, cond)
    u, tries = env.unwrapped, []
    script.see_person(env, person)
    way = 'hand' + (script.for_thickness(u) if setup == 'rule' else '')
    more = dict((k, float(v)) for k, v in (m.split('=') for m in way.split('|')[1:]))
    script.other_mount(u, more)
    own, seen = u._initial_pose, {}

    def search(place, quat):
        real, hand = u._initial_pose_clearance, set(in_hand(u))
        arm = [g for g in list(u.robot_moving_geoms) + list(u.tool_geoms) if g not in hand]
        seen['place'] = there = np.add(place, [0, -more.get('ahead', 0.0), 0])         # where the hand really has to go

        def check(q):
            x = real(q)
            h, a = nearest(u, hand, u.human_geoms), nearest(u, arm, u.human_geoms)
            f = nearest(u, u.robot_geoms, u.furniture_geoms, 1e-3)
            why = 'fine' if x is not None else 'hand near person' if h[0] < u.human_clearance else 'arm near person' if a[0] < u.human_clearance else 'chair' if f[0] <= 0 else 'itself'
            near = h if why == 'hand near person' else a if why == 'arm near person' else f if why == 'chair' else (0, '', '')
            err = np.linalg.norm(u.sim.data.site_xpos[u.ee_site] - there)
            tries.append([int(err < 0.01), why, round(1000 * near[0], 1), *near[1:], round(1000 * a[0], 1), *a[1:]])
            if err < 0.01 and h[0] < seen.get('grip', (9,))[0]:
                seen['grip'] = h
            return x
        u._initial_pose_clearance = check
        try:
            out = own(place, quat)
            seen['first'] = len(tries)
            if out[1] is None:                                          # does another draw of 100 find one? (12 draws, as the look ahead would take)
                keep, u.np_random, n = u.np_random, None, 0
                u._initial_pose_clearance = real
                for k in range(1, 13):
                    u.np_random = np.random.default_rng([350, person, k])
                    n += own(place, quat)[1] is not None
                u.np_random, seen['others'] = keep, n
            return out
        finally:
            del u._initial_pose_clearance
    u._initial_pose = search
    try:
        env.reset(seed=person)
        found = 1
    except script_errors():
        found = 0
    d, m = u.sim.data, u.sim.model
    hand = next(g for g in u.human_geoms if m.body(m.geom_bodyid[g]).name.endswith('left_hand'))
    top = float(d.geom_xpos[hand][2] + m.geom_size[hand][0])
    g = seen.get('grip', (9.0, '', ''))
    row = (robot, cond, setup, person, u.gender, found, seen['first'], seen.get('others', ''), round(1000 * g[0], 1), *g[1:], round(top, 3), *seen['place'].round(3))
    return row, [] if found else [(robot, cond, setup, person, u.gender, k + 1, *t) for k, t in enumerate(tries[:seen['first']])]


class Ready(BaseException):
    """The set-up is done and the pull would begin. Not an Exception: ``episode`` must not catch it."""


def gap(job):
    """The closest moving link to the person at the check of the posture and after the second in which the sleeve settles, and how far hand and gripper moved in it.
    The set-up is the one of the runs (``tuned_script.run.episode``) with the fitted mount and the chosen posture; it stops where the pull would begin."""
    robot, cond, person, way = job
    u, seen = script.env_of(robot, cond).unwrapped, {}
    hold, teacher = u.hold_initial_pose, script.teacher_with

    def now():                                                          # men and women are two models, known only after the reset
        m, d = u.sim.model, u.sim.data
        hand = next(g for g in u.human_geoms if m.body(m.geom_bodyid[g]).name.endswith('left_hand'))
        return nearest(u, list(u.robot_moving_geoms) + list(u.tool_geoms), u.human_geoms), d.geom_xpos[hand].copy(), d.site_xpos[u.ee_site].copy()

    def at_check():
        u.sim.kinematics()
        seen['check'] = now()
        hold()

    def stop(*a, **kw):
        raise Ready
    u.hold_initial_pose, script.teacher_with = at_check, stop
    try:
        error = script.episode((robot, cond, way, person, tuple(script.HAND)))[7]
        return robot, cond, person, '', '', *[''] * 9, error
    except Ready:
        pass
    finally:
        script.teacher_with = teacher
        u.__dict__.pop('hold_initial_pose', None)
    (a, h, g), (b, h2, g2) = seen['check'], now()
    mm = lambda x: round(1000 * float(x), 1)                                                             # noqa: E731
    return robot, cond, person, u.gender, getattr(u, 'climbed', 0.0), mm(a[0]), *a[1:], mm(b[0]), *b[1:], mm(np.linalg.norm(h2 - h)), mm(h2[2] - h[2]), mm(np.linalg.norm(g2 - g)), ''


def script_errors():
    from assistive_mujoco.envs.agents.robot import InitialPoseError
    return InitialPoseError


def show(folder):
    R = list(csv.DictReader(open(os.path.join(folder, 'people.csv'))))
    T = list(csv.DictReader(open(os.path.join(folder, 'attempts.csv'))))
    for s in SETUPS:
        for b in ('Panda', 'Jaco'):
            q = [r for r in R if r['setup'] == s and r['robot'] == b]
            if not q:
                continue
            no = [r for r in q if r['found'] == '0']
            t = [r for r in T if r['setup'] == s and r['robot'] == b]
            print('\n%s, %s: no start %d of %d (men %d of %d); of these another draw of 100 finds one for %d' % (s, b, len(no), len(q), sum(r['gender'] == 'male' for r in no), sum(r['gender'] == 'male' for r in q), sum(int(r['others'] or 0) > 0 for r in no)))
            print('  why the attempts of these people are rejected:', dict(Counter(r['why'] for r in t).most_common()))
            for w in ('hand near person', 'arm near person', 'chair'):
                print('    %-17s closest: %s' % (w, Counter((r['link'], r['on']) for r in t if r['why'] == w).most_common(5)))
            print('  the only reason of all attempts:', dict(Counter('+'.join(sorted({x['why'] for x in t if x['person'] == r['person']})) for r in no).most_common()))
            for name, z in (('no start', no), ('start', [r for r in q if r['found'] == '1'])):
                if z:
                    g = np.array([float(r['grip_mm']) for r in z])
                    print('  %-8s hand of the robot to person at the start place: middle %.0f mm, %.0f to %.0f; start height over the top of the hand: middle %.0f mm' % (name, np.median(g), g.min(), g.max(), 1000 * np.median([float(r['z']) - float(r['hand_top']) for r in z])))


def marks(paths):
    """The people of stored runs with and without '|climb=0.04', and the marks of NO_START_PLAN.md."""
    from tools.dressing_path.run import sign_test
    from tools.dressing_path.thick import cause, ok
    P = {}
    for path in paths:
        with open(path) as f:
            for r in csv.DictReader(f):
                v = P.setdefault(r['person'], {})
                new = r['way'].endswith('|climb=0.04')
                assert new not in v, 'twice: %s' % r['person']
                v[new] = r
    assert all(len(v) == 2 for v in P.values()), 'a person without a partner run'
    P, none = [(v[False], v[True]) for v in P.values()], lambda r: r['error'].startswith('InitialPoseError')
    same = lambda a, b: all(a[k] == b[k] for k in a if k != 'way')                                       # noqa: E731
    print('| | People | Before | With a higher start | Better / worse | No start before / now | Of these good now | The others run the same |\n|---|---:|---:|---:|---:|---:|---:|---:|')
    for name, q in [('All', P)] + [(b, [p for p in P if p[0]['robot'] == b]) for b in ('Panda', 'Jaco')] + ([] if len({p[0]['cond'] for p in P}) == 1 else [(c, [p for p in P if p[0]['cond'] == c]) for c in dict.fromkeys(p[0]['cond'] for p in P)]):
        a, b, had = sum(ok(x) for x, _ in q), sum(ok(y) for _, y in q), [p for p in q if none(p[0])]
        rest = [p for p in q if not none(p[0])]
        print('| %s | %d | %.0f %% (%d) | %.0f %% (%d) | %d / %d | %d / %d | %d | %d of %d |' % (name, len(q), 100 * a / len(q), a, 100 * b / len(q), b, sum(ok(y) and not ok(x) for x, y in q), sum(ok(x) and not ok(y) for x, y in q),
                                                                                        len(had), sum(none(y) for _, y in q), sum(ok(y) for _, y in had), sum(same(*p) for p in rest), len(rest)))
    for b in ('Panda', 'Jaco'):
        print('  %-5s before %s\n        now    %s' % (b, *(dict(Counter(cause(p[k]) for p in P if p[0]['robot'] == b).most_common()) for k in (0, 1))))
    n, had = len(P), [p for p in P if none(p[0])]
    a, b, w, l = sum(ok(x) for x, _ in P), sum(ok(y) for _, y in P), sum(ok(y) and not ok(x) for x, y in P), sum(ok(x) and not ok(y) for x, y in P)
    left, now, p = sum(none(y) for _, y in P), sum(ok(y) for _, y in had), sign_test(w, l)
    say = lambda x: 'pass' if x else 'MISSED'                                                            # noqa: E731
    print('mark 1: no start for %d of %d: %s' % (left, n, say(left <= 3)))
    print('mark 2: %d of the %d without a start good now, %.0f %%: %s' % (now, len(had), 100 * now / max(len(had), 1), say(now >= 0.6 * len(had))))
    print('mark 3: %+.1f points, p = %.2g, %d worse: %s' % (100 * (b - a) / n, p, l, say(100 * (b - a) >= 4 * n and p < 0.01 and l == 0)))
    print('mark 4: %.1f %% good: %s' % (100 * b / n, say(100 * b >= 80 * n)))


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('what', choices=('look', 'show', 'gap', 'marks'))
    a.add_argument('--people')
    a.add_argument('--conds', default='1.6 times thicker')
    a.add_argument('--way', default=WAY, help='gap: the way whose set-up is measured')
    a.add_argument('--workers', type=int, default=4)
    a.add_argument('--out', required=True, nargs='+')
    a = a.parse_args()
    if a.what == 'marks':
        return marks(a.out)
    a.out = a.out[0]
    if a.what == 'gap':
        lo, hi = map(int, a.people.split('-'))
        jobs = sorted((('Panda', 'Jaco')[p % 2], c, p, a.way) for c in a.conds.split('/') for p in range(lo, hi + 1))
        with open(a.out, 'x', newline='') as f, mp.get_context('spawn').Pool(a.workers) as pool:
            w = csv.writer(f)
            w.writerow(GAP)
            for row in pool.imap_unordered(gap, jobs, chunksize=5):
                w.writerow(row)
                f.flush()
        R = [r for r in csv.DictReader(open(a.out)) if not r['error']]
        for b in ('Panda', 'Jaco'):
            for name, q in (('start as before', [r for r in R if r['robot'] == b and float(r['climbed']) == 0]), ('higher start', [r for r in R if r['robot'] == b and float(r['climbed']) > 0])):
                if q:
                    x = {k: np.array([float(r[k]) for r in q]) for k in ('check_mm', 'pull_mm', 'hand_up_mm', 'gripper_moved_mm')}
                    print('%-5s %-15s %3d people | %s | under 1 cm when the pull begins %d' % (b, name, len(q), ', '.join('%s middle %.0f, %.0f to %.0f' % (k, np.median(v), v.min(), v.max()) for k, v in x.items()), (x['pull_mm'] < 10).sum()))
        return
    if a.what == 'look':
        lo, hi = map(int, a.people.split('-'))
        conds = a.conds.split('/')
        jobs = sorted((('Panda', 'Jaco')[p % 2], conds[p // 2 % len(conds)], s, p) for p in range(lo, hi + 1) for s in SETUPS)
        os.makedirs(a.out, exist_ok=True)
        with open(os.path.join(a.out, 'people.csv'), 'x', newline='') as f, open(os.path.join(a.out, 'attempts.csv'), 'x', newline='') as g, mp.get_context('spawn').Pool(a.workers) as pool:
            w, v = csv.writer(f), csv.writer(g)
            w.writerow(PEOPLE)
            v.writerow(TRIES)
            for row, tries in pool.imap_unordered(look, jobs, chunksize=5):
                w.writerow(row)
                v.writerows(tries)
                f.flush()
                g.flush()
    show(a.out)


if __name__ == '__main__':
    main()
