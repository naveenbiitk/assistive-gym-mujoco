"""A robot takes one sleeve off a sitting person (card 339). The sleeve is first put on by our own script; the robot keeps its hold on
the sleeve's shoulder end and pulls it down the arm.

    python -m tools.sleeve_off.run --people 185100-185139 --conds nominal,posture- --ways back --workers 4 --out rows.csv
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

FIELDS = ('robot', 'cond', 'way', 'person', 'on_up', 'on_n', 'on_steps', 'rings_on', 'rings_left', 'least_left', 'off_n', 'off_cloth_n', 'off_robot_n', 'off_steps', 'miss', 'seconds', 'error')
ON = 'ML up fit'                                                        # the script that puts it on (card 317)
WAYS = {
    'back': dict(),                                                     # the hand goes back the way it came
    'back slow': dict(speed=0.6),
    'along': dict(own=True),                                            # a path of its own along the arm, round the outside of the elbow
    'along slow': dict(own=True, speed=0.6),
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


class Off:
    """Moves the hand along a list of points, a given distance per step."""

    def __init__(self, u, teacher, trail, own=False, speed=1.0, step=0.012, past=0.10, lift=0.05, out=0.0):
        self.u, self.t = u, teacher
        s, e, w, tip = arm_line(u)
        along = (tip - e) / np.linalg.norm(tip - e)
        if own:                                                         # the same distance from the arm as when the sleeve hung in front of the hand
            up = teacher.offset
            pts = [trail[-1], (s + e) / 2 + up + [0, 0, lift], e - past * along + up + [0, 0, lift], tip + up + [0, 0, out]]
        else:
            pts = trail[::-1]
        pts = np.array(list(pts) + [np.asarray(pts[-1]) + BEYOND * along])
        far = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))])
        keep = np.concatenate([[True], np.diff(far) > 1e-9])
        self.pts, self.far, self.at, self.step = pts[keep], far[keep], 0.0, step * speed

    def action(self):
        u, d, t = self.u, self.u.sim.data, self.t
        ee = d.site_xpos[u.ee_site].copy()
        goal = np.array([np.interp(self.at, self.far, self.pts[:, k]) for k in range(3)])
        self.miss = float(np.linalg.norm(goal - ee))
        if self.miss < 0.06:                                            # it waits when the arm cannot follow
            self.at = min(self.at + self.step, self.far[-1])
        if t.mobile:
            return t.stretch.action_toward(goal)
        from tools.rl_teachers import _damped_pos_ik
        mujoco.mj_jacSite(u.sim.model, d, t.jpos, t.jrot, u.ee_site)
        return _damped_pos_ik(t.jpos[:, u.robot_dofadr], 2.5 * (goal - ee), u.ACTION_REPEAT * u.ACTION_SCALE * u.action_scale()).astype(np.float32)

    @property
    def done(self):
        return self.at >= self.far[-1] and self.miss < 0.03


def episode(job, watch=None):
    from tools.dressing_path.ring import ring_up
    from tools.dressing_path.teacher import PATHS, PathTeacher, up_the_arm
    from tools.generalization import variants
    robot, cond, way, person = job
    t0, row = time.time(), dict(robot=robot, cond=cond, way=way, person=person, error='')
    try:
        env = variants.make('assistive_mujoco/Dressing%s-v0' % robot, *CONDS[cond][1:])
        env.reset(seed=person)
        u = env.unwrapped
        teacher, trail, peak = PathTeacher(u, **PATHS[ON]), [], 0.0
        for k in range(200):
            _, _, _, _, info = u.step(np.clip(teacher.action(), -1, 1))
            trail.append(u.sim.data.site_xpos[u.ee_site].copy())
            peak = max(peak, info['total_force_on_human_newtons'])
            if watch:
                watch(u)
            if up_the_arm(u.sleeve_state) >= teacher.up:
                break
        row.update(on_up=round(ring_up(u)[0], 3), on_n=round(peak, 2), on_steps=k + 1, rings_on=rings(u))
        off, most, least = Off(u, teacher, trail, **way_of(way)), np.zeros(3), 9
        for k in range(STEPS):
            _, _, _, _, info = u.step(np.clip(off.action(), -1, 1))
            most = np.maximum(most, (info['total_force_on_human_newtons'], info['cloth_force_on_human_newtons'], u.robot_force_newtons))
            if watch:
                watch(u)
            if k % 5 == 0:
                least = min(least, rings(u))
            if off.done:
                break
        row.update(rings_left=rings(u), least_left=least, off_n=round(most[0], 2), off_cloth_n=round(most[1], 2), off_robot_n=round(most[2], 2), off_steps=k + 1, miss=round(off.miss, 3))
        env.close()
    except Exception as x:                                                                               # noqa: BLE001
        row['error'] = '%s: %s' % (type(x).__name__, str(x)[:120])
    row['seconds'] = round(time.time() - t0)
    return row


def was_on(r):
    """The start counts: the sleeve's middle is at least half way up the upper arm."""
    return not (r['error'] and r['on_up'] == '') and float(r['on_up']) >= 0.5


def good(r, force=10.0):
    return not r['error'] and int(r['rings_left']) == 0 and float(r['off_n']) <= force


def summarize(path):
    with open(path) as f:
        rows = list(csv.DictReader(f))
    print('%d runs, %d errors, sleeve on at the start in %d' % (len(rows), sum(bool(r['error']) for r in rows), sum(map(was_on, rows))))
    for way in dict.fromkeys(r['way'] for r in rows):
        for cond in dict.fromkeys(r['cond'] for r in rows):
            v = [r for r in rows if r['way'] == way and r['cond'] == cond and was_on(r)]
            z = [r for r in v if not r['error']]
            if not z:
                continue
            a = lambda k: np.array([float(r[k]) for r in z])                                             # noqa: E731
            print('%-22s %-9s good %3.0f %% (%d of %d) | off %d | over 10 N %d | median %.1f, most %.0f N | rings left %.1f | steps %.0f | hand behind %d | %s' % (
                way, cond, 100 * np.mean([good(r) for r in v]), sum(map(good, v)), len(v), (a('rings_left') == 0).sum(), (a('off_n') > 10).sum(), np.median(a('off_n')), a('off_n').max(), a('rings_left').mean(), a('off_steps').mean(),
                (a('miss') > 0.05).sum(), ', '.join('%s %d of %d' % (b, sum(good(r) for r in v if r['robot'] == b), sum(r['robot'] == b for r in v)) for b in dict.fromkeys(r['robot'] for r in v))))


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('--people')
    a.add_argument('--robots', default=','.join(ROBOTS))
    a.add_argument('--conds', default='nominal,posture-')
    a.add_argument('--ways', default='back')
    a.add_argument('--workers', type=int, default=1)
    a.add_argument('--out')
    a.add_argument('--summarize')
    a = a.parse_args()
    if a.summarize:
        return summarize(a.summarize)
    low, high = map(int, a.people.split('-'))
    jobs = [(r, c, w, p) for p in range(low, high + 1) for r in a.robots.split(',') for c in a.conds.split(',') for w in a.ways.split(';')]
    with open(a.out, 'x', newline='') as f, mp.get_context('spawn').Pool(a.workers, maxtasksperchild=20) as pool:
        w = csv.DictWriter(f, FIELDS)
        w.writeheader()
        for r in pool.imap_unordered(episode, jobs):
            w.writerow(r)
            f.flush()
    summarize(a.out)


if __name__ == '__main__':
    main()
