"""A robot takes one sleeve off a sitting person (card 339). The sleeve is first put on by our own script; the robot keeps its hold on
the sleeve's shoulder end and pulls it down the arm, or lets go and pulls at the cuff.

    python -m tools.sleeve_off.run --people 185100-185139 --arms same,bent --ways back --workers 4 --out rows.csv
    python -m tools.sleeve_off.run --summarize rows.csv
"""
import argparse
import csv
import multiprocessing as mp
import os
import time

os.environ.setdefault('OMP_NUM_THREADS', '1')

import mujoco                                                                                            # noqa: E402
import numpy as np                                                                                       # noqa: E402

from tools.dressing_path.run import CONDS, ROBOTS                                                        # noqa: E402

FIELDS = ('robot', 'cond', 'arm', 'way', 'person', 'on_up', 'on_n', 'on_steps', 'bend', 'raised', 'moved_n', 'up_moved', 'rings_on', 'rings_left', 'least_left', 'off_n', 'off_cloth_n', 'off_robot_n', 'off_steps', 'miss', 'seconds', 'error')
ON = 'ML up fit'                                                        # the script that puts it on (card 317)
WAYS = {
    'back': dict(),                                                     # the hand goes back the way it came
    'back slow': dict(speed=0.6),
    'along': dict(own=True),                                            # a path of its own along the arm, round the outside of the elbow
    'cuff': dict(cuff=True),                                            # let go, take the cuff's edge and pull it along the forearm and off the hand
    'cuff slow': dict(cuff=True, speed=0.6),
}
ARMS = {                                                                # what the person does with the arm between putting on and taking off, degrees
    'same': {},
    'bent': dict(elbow=-30),
    'low': dict(shoulder_x=25),
    'bent and low': dict(elbow=-30, shoulder_x=25),
}
STEPS, BEYOND = 240, 0.30                                               # most steps for taking off (0.1 s each); how far past the finger tips the hand goes, m


def way_of(name):
    """'back' or a change of it: 'back|speed=0.8'."""
    import ast
    base, *more = name.split('|')
    return dict(WAYS[base], **{k: ast.literal_eval(v) for k, v in (m.split('=') for m in more)})


def arm_line(u):
    from assistive_mujoco.envs.human_params import human_params
    s, e, w = (u.sim.data.xpos[i].copy() for i in (u.shoulder_id, u.elbow_id, u.wrist_id))
    return s, e, w, w + (w - e) / np.linalg.norm(w - e) * 2 * human_params(u.gender).hand_radius


def rings(u):
    """How many of the sleeve's rings still have the arm in them."""
    from tools.dressing_path.ring import through
    s, line = u.sleeve, np.array(arm_line(u))
    p = s.positions().reshape(-1, 3)
    return sum(bool(through(p[k * s.N_AROUND:(k + 1) * s.N_AROUND], line)[1]) for k in range(s.N_ALONG))


def line_of(t, arm, phase, past, lift, u):
    """Where PathTeacher wants the middle of the sleeve: phase 0 at the hand, 1 at the elbow's corner, 2 at the shoulder."""
    from assistive_mujoco.envs.human_params import human_params
    from tools.dressing_path.teacher import PATHS, bend, raised
    from tools.rl_teachers import _unit
    b, r = bend(*arm), raised(*arm[:2])
    away = 1.0 - (float(np.interp(b, t.ramp, (0, 1))) * float(np.interp(r, t.low, (0, 1))) if t.fit else 0.0)
    shoulder, elbow, wrist = (x + away * t.margin for x in arm)
    s, w = max(float(np.interp(b, t.ramp, (0, 1))), float(np.interp(r, t.low, (1, 0)))), PATHS['wide slow']
    along, high = _unit(wrist - elbow), np.array([0, 0, s * w['lift'] + lift])
    hand = wrist + (2.0 * human_params(u.gender).hand_radius + t.lead) * along
    corner = elbow - (s * w['past'] + past) * along + high
    return hand + (corner - hand) * phase if phase <= 1 else corner + (shoulder + high - corner) * (phase - 1) * t.pull


def move_arm(u, delta, share):
    """The person's arm joints go to ``share`` (0 to 1) of the change ``delta`` (degrees) from where the task holds them."""
    h = u.human
    h.target_angles = h.before + share * np.radians([delta.get(j.replace('j_left_', ''), 0.0) for j in h.live_joints])
    m = u.sim.model
    lo, hi = m.jnt_range[h.joint_ids].T
    u.sim.data.ctrl[h.actuators] = np.where(m.jnt_limited[h.joint_ids], np.clip(h.target_angles, lo, hi), h.target_angles)


def toward(u, t, goal):
    """The action that takes the hand to ``goal``."""
    if t.mobile:
        return t.stretch.action_toward(goal)
    from tools.rl_teachers import _damped_pos_ik
    d = u.sim.data
    mujoco.mj_jacSite(u.sim.model, d, t.jpos, t.jrot, u.ee_site)
    return _damped_pos_ik(t.jpos[:, u.robot_dofadr], 2.5 * (goal - d.site_xpos[u.ee_site]), u.ACTION_REPEAT * u.ACTION_SCALE * u.action_scale()).astype(np.float32)


def take_cuff(u, t, go, side=(0, 0, 1), ahead=0.08, above=0.07, rise=0.08):
    """The hand lets go of the shoulder end, rises, goes over the cuff, down to it and takes hold; returns where it is then."""
    ee = lambda: u.sim.data.site_xpos[u.ee_site].copy()                                                  # noqa: E731
    u.sleeve.release()
    goal = ee() + [0, 0, rise]
    for _ in range(12):
        go(toward(u, t, goal))
    points = u.sleeve.cuff_points(side)
    _, e, w, _ = arm_line(u)
    away = ahead * (w - e) / np.linalg.norm(w - e) + [0, 0, above]     # the hand is over the forearm, on the side of the person's hand, not over the elbow
    for high, steps in ((0.06, 60), (0.0, 25)):
        for _ in range(steps):
            goal = u.sleeve.positions()[points[1]] + away + [0, 0, high]
            go(toward(u, t, goal))
            if np.linalg.norm(goal - ee()) < 0.015:
                break
    u.sleeve.hold_cuff(points, ee())
    return [ee()]


class Off:
    """Moves the hand along a list of points, a given distance per step."""

    def __init__(self, u, teacher, trail, own=False, speed=1.0, step=0.012, past=0.0, lift=0.0, up=0.0, cuff_line=False):
        self.u, self.t = u, teacher
        s, e, w, tip = arm_line(u)
        along = (tip - e) / np.linalg.norm(tip - e)
        if cuff_line:                                                   # the cuff's middle goes along the arm: round the elbow if it is above it, then along the forearm
            c = u.sleeve.positions()[-u.sleeve.N_AROUND:].mean(axis=0)
            above = np.linalg.norm(c - s) < np.linalg.norm(e - s) and (c - e) @ along < 0
            pts = [trail[-1]] + ([e - past * along + [0, 0, lift] + trail[-1] - c] if above else []) + [tip + trail[-1] - c + [0, 0, up]]
        elif own:                                                         # the dressing script's own line for the arm as it is now, backwards
            pts = [trail[-1]] + [line_of(teacher, (s, e, w), g, past, lift, u) + teacher.offset + [0, 0, up] for g in np.linspace(1.6, 0, 33)]
        else:
            pts = trail[::-1]
        pts = np.array(list(pts) + [np.asarray(pts[-1]) + BEYOND * along])
        far = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))])
        keep = np.concatenate([[True], np.diff(far) > 1e-9])
        self.pts, self.far, self.at, self.step = pts[keep], far[keep], 0.0, step * speed

    def action(self):
        u, t = self.u, self.t
        ee = u.sim.data.site_xpos[u.ee_site].copy()
        goal = np.array([np.interp(self.at, self.far, self.pts[:, k]) for k in range(3)])
        self.miss = float(np.linalg.norm(goal - ee))
        if self.miss < 0.06:                                            # it waits when the arm cannot follow
            self.at = min(self.at + self.step, self.far[-1])
        return toward(u, t, goal)

    @property
    def done(self):
        return self.at >= self.far[-1] and self.miss < 0.03


_SCENES = {}


def scene(robot, cond):
    from tools.generalization import variants
    from tools.sleeve_off.grip import TwoGripSleeve
    if (robot, cond) not in _SCENES:
        base = variants.variant_class('assistive_mujoco/Dressing%s-v0' % robot, *CONDS[cond][1:])
        _SCENES[robot, cond] = type(base.__name__ + '_two_grips', (base,), dict(sleeve_class=TwoGripSleeve, __module__=__name__))()
    return _SCENES[robot, cond]


def episode(job, watch=None):
    from tools.dressing_path.ring import ring_up
    from tools.dressing_path.teacher import PATHS, PathTeacher, bend, raised, up_the_arm
    robot, cond, arm, way, person = job
    t0, row = time.time(), dict(robot=robot, cond=cond, arm=arm, way=way, person=person, error='')
    try:
        u = scene(robot, cond)
        if getattr(u.sleeve, 'top_eq', None):                           # undo what the last person left behind
            u.sleeve.hold_again()
        u.reset(seed=person)
        u.human.before = np.array(u.human.target_angles, float)
        teacher, trail, peak = PathTeacher(u, **PATHS[ON]), [], 0.0
        for k in range(200):
            _, _, _, _, info = u.step(np.clip(teacher.action(), -1, 1))
            trail.append(u.sim.data.site_xpos[u.ee_site].copy())
            peak = max(peak, info['total_force_on_human_newtons'])
            if watch:
                watch(u)
            if up_the_arm(u.sleeve_state) >= teacher.up:
                break
        row.update(on_up=round(ring_up(u)[0], 3), on_n=round(peak, 2), on_steps=k + 1)
        place = lambda: (lambda s, e, *_: e + 0.65 * (s - e))(*arm_line(u))                              # noqa: E731
        start, there, peak = u.sim.data.site_xpos[u.ee_site].copy(), place(), 0.0
        for k in range(50 if ARMS[arm] else 0):                         # 3 s to move, 2 s to rest; the hand goes along with the upper arm
            move_arm(u, ARMS[arm], 0.5 - 0.5 * np.cos(np.pi * min(1, (k + 1) / 30)))
            _, _, _, _, info = u.step(np.clip(toward(u, teacher, start + place() - there), -1, 1))
            peak = max(peak, info['total_force_on_human_newtons'])
            if watch:
                watch(u)
        trail.append(u.sim.data.site_xpos[u.ee_site].copy())
        s, e, w, _ = arm_line(u)
        row.update(bend=round(bend(s, e, w)), raised=round(raised(s, e)), moved_n=round(peak, 2), up_moved=round(ring_up(u)[0], 3), rings_on=rings(u))
        most, least, steps, w = np.zeros(3), 9, 0, way_of(way)

        def go(action):
            nonlocal most, least, steps
            _, _, _, _, info = u.step(np.clip(action, -1, 1))
            most, steps = np.maximum(most, (info['total_force_on_human_newtons'], info['cloth_force_on_human_newtons'], u.robot_force_newtons)), steps + 1
            if watch:
                watch(u)
            if steps % 5 == 0:
                least = min(least, rings(u))

        if w.pop('cuff', False):
            trail = take_cuff(u, teacher, go, **{k: w.pop(k) for k in ('side', 'ahead', 'above', 'rise') if k in w})
            w['cuff_line'] = True
        off = Off(u, teacher, trail, **w)
        for k in range(STEPS):
            go(off.action())
            if off.done:
                break
        row.update(rings_left=rings(u), least_left=least, off_n=round(most[0], 2), off_cloth_n=round(most[1], 2), off_robot_n=round(most[2], 2), off_steps=steps, miss=round(off.miss, 3))
    except Exception as x:                                                                               # noqa: BLE001
        row['error'] = '%s: %s' % (type(x).__name__, str(x)[:120])
    row['seconds'] = round(time.time() - t0)
    return row


def was_on(r):
    """The start counts: the sleeve's middle is at least 40 % up the upper arm after the arm has moved."""
    return r['up_moved'] != '' and float(r['up_moved']) >= 0.4


def good(r, force=10.0):
    return not r['error'] and int(r['rings_left']) == 0 and float(r['off_n']) <= force


def summarize(path):
    with open(path) as f:
        rows = list(csv.DictReader(f))
    print('%d runs, %d errors, sleeve on at the start in %d' % (len(rows), sum(bool(r['error']) for r in rows), sum(map(was_on, rows))))
    for way in dict.fromkeys(r['way'] for r in rows):
        for cond in dict.fromkeys(r['arm'] for r in rows):
            v = [r for r in rows if r['way'] == way and r['arm'] == cond and was_on(r)]
            z = [r for r in v if not r['error']]
            if not z:
                continue
            a = lambda k: np.array([float(r[k]) for r in z])                                             # noqa: E731
            print('%-26s %-12s good %3.0f %% (%d of %d) | off %d | over 10 N %d | median %.1f, most %.0f N | rings left %.1f | steps %.0f | hand behind %d | %s' % (
                way, cond, 100 * np.mean([good(r) for r in v]), sum(map(good, v)), len(v), (a('rings_left') == 0).sum(), (a('off_n') > 10).sum(), np.median(a('off_n')), a('off_n').max(), a('rings_left').mean(), a('off_steps').mean(),
                (a('miss') > 0.05).sum(), ', '.join('%s %d of %d' % (b, sum(good(r) for r in v if r['robot'] == b), sum(r['robot'] == b for r in v)) for b in dict.fromkeys(r['robot'] for r in v))))


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('--people')
    a.add_argument('--robots', default=','.join(ROBOTS))
    a.add_argument('--conds', default='nominal')
    a.add_argument('--arms', default=','.join(ARMS))
    a.add_argument('--ways', default='back')
    a.add_argument('--workers', type=int, default=1)
    a.add_argument('--out')
    a.add_argument('--summarize')
    a = a.parse_args()
    if a.summarize:
        return summarize(a.summarize)
    low, high = map(int, a.people.split('-'))
    jobs = [(r, c, m, w, p) for p in range(low, high + 1) for r in a.robots.split(',') for c in a.conds.split(',') for m in a.arms.split(',') for w in a.ways.split(';')]
    with open(a.out, 'x', newline='') as f, mp.get_context('spawn').Pool(a.workers, maxtasksperchild=20) as pool:
        w = csv.DictWriter(f, FIELDS)
        w.writeheader()
        for r in pool.imap_unordered(episode, jobs):
            w.writerow(r)
            f.flush()
    summarize(a.out)


if __name__ == '__main__':
    main()
