"""Sleeve off thick arms, with the sleeve put on by today's script instead of the one from before (card 418). Goes on where it stopped.

    ASSISTIVE_FRICTION=true ASSISTIVE_BODY=tubes python -m tools.thick_bodies.off --people 446000-446019 --bodies "usual;1.6;real" --ways "old|;new|" --out rows.csv

A way: who puts the sleeve on ('old': the script of card 317, as card 396 used it; 'new': the common script with the repair of card 411; 'new2': the same, and the garment
holds the shoulder end where it is, see TIED_AT_THE_POINT in tools/sleeve_off/grip.py; 'new3': the same, put on by the script of card 434, told the arm exactly; with ' ideal' behind it an ideal hand takes it off, told the arm exactly), and after | what changes in the way of taking it off.
In all of them the robot takes the arm to be 2 cm from where it is, as in card 396. Bodies: 'usual', so many times thicker, 'real': the arm of card 411's draw from the CDC's table
(the whole person grows with it), 'real all': every part from its own table, with ASSISTIVE_BODY=real.
"""
import argparse
import csv
import multiprocessing as mp
import os
import time

os.environ.setdefault('OMP_NUM_THREADS', '1')

import numpy as np                                                                                       # noqa: E402

from tools.blanket_cover.run import people_of                                                            # noqa: E402
from tools.thick_bodies.run import LOCKED, NEW                                                           # noqa: E402

FIELDS = ('body', 'way', 'person', 'good', 'good15', 'start', 'why', 'rings_left', 'off_n', 'off_cloth_n', 'off_robot_n', 'down_n', 'reach_n', 'pull_n', 'on_up', 'up_moved', 'before_n', 'on_n', 'off_steps', 'miss', 'bend', 'raised', 'robot', 'arm', 'gender', 'size_mm', 'round_cm', 'seconds', 'error',
          'moved_n', 'rings_on', 'prep_n', 'start_mm', 'start_why')


HEEL = "heel={'drop':0.18,'behind':1.0,'ahead':0.10}"                    # the repair; 'after' stands for it


def group_of(name, person):
    """The scene's name for this body."""
    from tools.dressing_path.run import CONDS
    from tools.thick_arms.real_sizes import size
    if name == 'real all':                                              # each part of the body from its own table, not only the arm (needs ASSISTIVE_BODY=real)
        from assistive_mujoco.envs.human_creation import BodySize
        from tools.generalization import variants
        from tools.thick_bodies.sizes import body
        g = 'real all %d' % person
        CONDS[g] = (g, 1.0, 1.0 + 1e-6 * (person % 1000 + 1), {})       # a scene of its own
        variants._GenderSizedHuman._size = lambda self, gender: BodySize(shape='real', **dict(zip(('arms', 'trunk', 'legs', 'neck', 'shoulders'), body(person, gender))))
        return g
    k = 1.0 if name == 'usual' else size(person)[0] if name == 'real' else float(name)
    if k == 1:
        return 'nominal'
    g = '%g times thicker' % k
    CONDS.setdefault(g, (g, 1.0, k, {}))
    return g


def scene_new(robot, cond):
    from tools.thick_arms.hand import two_grips
    return two_grips(robot, cond).unwrapped


def teller(person):
    from tools.other_people.run import error_of
    return error_of(person)


def put_on_new(robot, cond, told=False, by_way=False, hold=None):
    def put_on(u, person, watch=None):
        from tools.compare import sizes, sleeve
        from tools.compare.by_way import ByWay
        from tools.dressing_path.ring import ring_up
        from tools.dressing_path.teacher import PATHS, PathTeacher
        from tools.sleeve_off.room import Dresser, paper, wanted
        from tools.sleeve_off.run import ON
        from tools.tuned_script import run as script
        begin = lambda: sizes.begin(robot, cond, sleeve.OURS + '|healthy=1', person, script.HAND)            # noqa: E731
        env, way, _ = u.stand.start(begin) if getattr(u, 'stand', None) else begin()                        # card 441: the arm has room to come down
        assert env.unwrapped is u
        if told and not by_way:                                         # also the rule that keeps the robot's links away goes by the told place (card 422)
            u.told_wrong = teller(person)
        u.human.before = np.array(u.human.target_angles, float)
        later, m, trail, peak = PathTeacher(u, **PATHS[ON]), ByWay(u, person, 'wrong=0' + ('|hold=%g' % hold if hold else '')) if by_way else script.teacher_with(u, script.HAND, way, person), [], 0.0
        later.offset = u.sim.data.site_xpos[u.ee_site].copy() - np.concatenate(u.sleeve.triangle_points()).mean(axis=0)
        later.thread, later.room = 0.08, 0.06
        if paper():                                                     # card 531: an ideal hand puts it on, and there is no second try
            return later, *Dresser(u, person).dress(watch)
        for k in range(u.EPISODE_STEPS):
            a = np.clip(m.action(), -1, 1)
            if not a.any() and k > 40:                                  # the script stands still: the sleeve is up
                break
            _, _, _, _, info = u.step(a)
            trail.append(u.sim.data.site_xpos[u.ee_site].copy())
            peak = max(peak, info['total_force_on_human_newtons'])
            if watch:
                watch(u)
        if by_way and not hold and wanted('start') and ring_up(u)[0] < 0.4:      # card 522: at a thick elbow this script goes back from every force over 8 N until its time is over; once more, and it goes back only from 30 N
            return put_on_new(robot, cond, told, by_way, 30.0)(u, person, watch)
        return later, trail, peak, k
    return put_on


def episode(job, watch=None, cond=None, text=None):
    """``cond``, ``text``: the scene and the way of taking it off from the common command instead of the body's and the way's names (card 423)."""
    from tools.compare.others import ARMS, OFF
    from tools.dressing_path.run import ROBOTS
    from tools.other_people.run import error_of
    from tools.sleeve_off import run as off
    from tools.tuned_script import run as script
    name, way, person = job
    from tools.thick_arms.hand import IdealHand
    t0, (who, _, extra) = time.time(), way.replace('after', HEEL).partition('|')
    who, ideal = who.split(' ')[0], 'ideal' in who
    robot, cond, arm, wrong = ROBOTS[person % 5], cond or group_of(name, person), ARMS[person // 5 % 4], error_of(person)
    row = dict(body=name, way=way, person=person, robot=robot, arm=arm, error='')
    keep = off.scene, off.put_on, off.undress, off.arm_line, off.rings, off.toward
    u = hand = None
    try:
        u = off.scene(robot, cond) if who == 'old' else scene_new(robot, cond)
        u.sleeve.TIED_AT_THE_POINT = who in ('new2', 'new3')
        if who == 'old':
            usual = type(u).reset
            u.reset = lambda *, seed=None, options=None: usual(u, seed=seed, options=script.other_arm(u, person, dict(healthy=1.0)))
        else:
            off.put_on = put_on_new(robot, cond, bool(text), who == 'new3')
        off.scene = lambda *_: u

        def rings(u):                                                   # what is counted goes by the real arm
            told, off.arm_line = off.arm_line, keep[3]
            try:
                return keep[4](u)
            finally:
                off.arm_line = told

        def taking_off(u, t, go, **kw):
            nonlocal hand
            off.rings, off.arm_line = rings, lambda u: tuple(x + (0 if text else wrong) for x in keep[3](u))      # with a text of the common command the 2 cm come from there
            if ideal:                                                   # from here on a point in the air, told the arm exactly
                off.arm_line = keep[3]
                hand = IdealHand(u)
                off.toward = lambda u, t, goal: hand.toward(goal)
            return keep[2](u, t, go, **kw)
        off.undress = taking_off
        r = off.episode((robot, cond, arm, text or OFF + ('|' + extra if extra else ''), person), watch)
        row.update({k: v for k, v in r.items() if k in (*FIELDS, *off.FIELDS, *off.WATCHED, 'took') and k not in ('way', 'cond')}, gender=u.gender, size_mm=round(1000 * script.arm_radius(u), 1), round_cm=round(200 * np.pi * script.arm_radius(u), 1))
    except Exception as x:                                                                               # noqa: BLE001
        row['error'] = '%s: %s' % (type(x).__name__, str(x)[:100])
    finally:
        off.scene, off.put_on, off.undress, off.arm_line, off.rings, off.toward = keep
        if hand:
            hand.restore()
        if u is not None:
            u.__dict__.pop('reset', None)
    if row['error']:
        script._ENVS.clear(), off._SCENES.clear()
        start = 'stopped' if not row.get('up_moved') else ''            # before the taking off began
        return dict(row, good=0, good15=0, start=start, why='stopped', seconds=round(time.time() - t0))
    if not off.was_on(r):
        return dict(row, good=0, good15=0, start='was not on', why='was not on', seconds=round(time.time() - t0))
    why = [] if int(r['rings_left']) == 0 else ['not off']
    why += [] if r['off_n'] <= 10 else ['own arm over 10 N'] if r['off_robot_n'] > 10 else ['cloth over 10 N']
    return dict(row, good=int(off.good(r)), good15=int(off.good(r, force=15.0)), start='', why=', '.join(why), seconds=round(time.time() - t0))


def several(jobs):
    return [episode(j) for j in jobs]


def summarize(path, groups=('body', 'way')):
    """Of the people who had the sleeve on; a run that stopped counts as a miss, as the review of card 396 asks."""
    with open(path) as f:
        rows = list(csv.DictReader(f))
    for key in sorted(dict.fromkeys(tuple(r[k] for k in groups) for r in rows)):
        a = [r for r in rows if tuple(r[k] for k in groups) == key]
        v, n = [r for r in a if r['start'] != 'was not on'], {}
        for r in v:
            for w in r['why'].split(', '):
                if w:
                    n[w] = n.get(w, 0) + 1
        z = [float(r['off_n']) for r in v if not r['error']] or [0]
        print('%-40s was on %d of %d | good %3.0f %% (%d of %d), 15 N %d | force median %.1f, most %.1f | %s' % (' | '.join(key), sum(not r['start'] for r in a), len(a), 100 * np.mean([int(r['good']) for r in v] or [0]), sum(int(r['good']) for r in v), len(v), sum(int(r['good15']) for r in v),
              np.median(z), max(z), ', '.join('%s %d' % x for x in n.items())))


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('--people')
    a.add_argument('--bodies', default='usual;1.3;1.6;real')
    a.add_argument('--ways', default='new|')
    a.add_argument('--workers', type=int, default=4)
    a.add_argument('--test', action='store_true', help='the one test: only this may run people 545000 to 545499')
    a.add_argument('--out')
    a.add_argument('--summarize')
    a = a.parse_args()
    if a.summarize:
        return summarize(a.summarize)
    people = people_of(a.people)
    assert not set(people) & set(LOCKED), 'locked for the final test'
    assert a.test or not set(people) & set(NEW), 'new people are for the one test'
    assert os.environ.get('ASSISTIVE_BODY') == ('real' if a.bodies == 'real all' else 'tubes') and os.environ.get('ASSISTIVE_FRICTION') == 'true'
    done, new = set(), not os.path.exists(a.out)
    if not new:
        with open(a.out) as f:
            old = csv.DictReader(f)
            assert tuple(old.fieldnames or ()) == FIELDS, '%s has other columns: another file, please' % a.out
            done = {(r['body'], r['way'], int(r['person'])) for r in old}
    scenes = {}
    for p in people:
        for b in a.bodies.split(';'):
            for w in a.ways.split(';'):
                if (b, w, p) not in done:
                    scenes.setdefault((p % 5, w[:3], group_of(b, p), p if b.startswith('real') else 0), []).append((b, w, p))
    jobs = [v[i:i + 6] for v in scenes.values() for i in range(0, len(v), 6)]
    with open(a.out, 'a', newline='') as f, mp.get_context('spawn').Pool(a.workers, maxtasksperchild=4) as pool:
        w = csv.DictWriter(f, FIELDS, restval='', extrasaction='ignore')
        if new:
            w.writeheader()
        for rows in pool.imap_unordered(several, jobs):
            w.writerows(rows)
            f.flush()
    summarize(a.out)


if __name__ == '__main__':
    main()
