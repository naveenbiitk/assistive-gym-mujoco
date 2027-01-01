"""Other kinds of people with the scripts of the five cloth tasks, unchanged (card 396).

    export ASSISTIVE_FRICTION=true ASSISTIVE_BODY=tubes          # real for bib, blanket and towel
    python -m tools.other_people.run --task "sleeve on" --people 446000-446007 --workers 4 --out rows.csv      # goes on where it stopped
    python -m tools.other_people.table rows.csv ...

Every person comes once in every group: the same robot, posture and measuring error (2 cm), and one thing about the person changed. ``usual`` is the group to compare with.
Sleeves: ``usual`` has a healthy arm; elsewhere in this repository the scene draws weak, stiff and trembling arms at random.
"""
import argparse
import csv
import multiprocessing as mp
import os
import time

os.environ.setdefault('OMP_NUM_THREADS', '1')

import numpy as np                                                                                       # noqa: E402

from assistive_mujoco import closed                                                                     # noqa: E402

ARM = {'usual': 'healthy=1', 'weak arm': 'weak=0.25', 'limited movement': 'limits=0.5', 'tremor': 'tremor=1', 'strong tremor': 'tremor=2', 'sudden movement': 'healthy=1',
       '1.3 times thicker': 'healthy=1', '1.6 times thicker': 'healthy=1'}
SIZE = {'1.3 times thicker': dict(thick=1.3), '1.6 times thicker': dict(thick=1.6), 'tall': dict(tall=1.11), 'short': dict(tall=0.89)}      # as in cards 329 and 358
GROUPS = {'sleeve on': tuple(ARM), 'sleeve off': tuple(ARM), 'blanket': ('usual', 'on the front', *SIZE), 'towel': ('usual', 'on the front', *SIZE), 'bib': ('usual', '1.3 times thicker', '1.6 times thicker', 'head not still')}
BODY = {'sleeve on': 'tubes', 'sleeve off': 'tubes', 'blanket': 'real', 'towel': 'real', 'bib': 'real'}
FIELDS = ('task', 'group', 'person', 'robot', 'scene', 'good', 'share', 'peak_n', 'cloth_n', 'robot_n', 'steps', 'at', 'good_own_limit', 'why', 'start', 'moved_mm', 'gender', 'size_mm', 'seconds', 'error')
LOCKED = frozenset(p for lo, hi in closed.PEOPLE for p in range(lo, hi + 1))
WRONG = 0.02
_BUSY = {}


# ---------------------------------------------------------------- a sudden movement of the arm
JERK = dict(j_left_shoulder_x=12.0, j_left_elbow=20.0)                  # degrees, there in 0.3 s, held for 0.4 s, back in 0.3 s; the direction of each joint is drawn


def jerk(u, person, first, last):
    """From now on the arm makes one sudden movement, at a step drawn between ``first`` and ``last``. The joints are driven as fast as those of a person with tremor."""
    rng, h, n = np.random.default_rng([396, person]), u.human, [0]
    at, m = int(rng.integers(first, last + 1)), u.sim.model
    delta = np.radians([JERK.get(j, 0.0) * s for j, s in zip(h.live_joints, rng.choice([-1, 1], len(h.live_joints)))])
    lo, hi = np.where(m.jnt_limited[h.joint_ids].astype(bool), m.jnt_range[h.joint_ids].T, [[-np.inf], [np.inf]])
    usual = u.human_servo_settings(u.human_draws['strength'])

    def targets():
        k, n[0] = n[0] - at, n[0] + 1
        if k == 0:
            u.set_servo_gains(u.human_actuators, 5 * usual[0], usual[1])
        if 0 <= k <= 11:
            u.sim.data.ctrl[h.actuators] = np.clip(h.target_angles + np.interp(k, (0, 3, 7, 10), (0, 1, 1, 0)) * delta, lo, hi)
        if k == 11:
            u.set_servo_gains(u.human_actuators, *usual)
    u.update_human_targets = targets
    return at


# ---------------------------------------------------------------- the five tasks
def error_of(person):
    e = np.random.default_rng([341, person]).normal(size=3)
    return WRONG * e / np.linalg.norm(e)


def sleeve_on(group, person, watch=None):
    from tools.compare.sleeve import OURS
    from tools.dressing_path.ring import ring_up
    from tools.dressing_path.run import ROBOTS
    from tools.tuned_script import run as script
    robot, cond = ROBOTS[person % 5], group if group in SIZE else 'nominal'
    row = dict(robot=robot, scene=cond)
    script.env_of(robot, cond).unwrapped.__dict__.pop('update_human_targets', None)
    env, way, _ = script.begin(robot, cond, OURS + '|' + ARM[group], person, script.HAND)
    u, most, peak, steps, at, moved = env.unwrapped, np.zeros(2), 0.0, 0, 0, 0.0
    if group == 'sudden movement':
        row['start'] = jerk(u, person, 20, 180)
    m, wrist = script.teacher_with(u, script.HAND, way, person), u.sim.data.xpos[u.wrist_id].copy()
    try:
        while True:
            _, _, term, trunc, info = env.step(np.clip(m.action(), -1, 1))
            steps += 1
            if info['total_force_on_human_newtons'] > peak:
                peak, at = info['total_force_on_human_newtons'], steps
            most = np.maximum(most, (info['cloth_force_on_human_newtons'], u.robot_force_newtons))
            moved = max(moved, 1000 * float(np.linalg.norm(u.sim.data.xpos[u.wrist_id] - wrist)))
            if watch:
                watch(u, steps, peak)
            if term or trunc:
                break
    finally:
        u.__dict__.pop('update_human_targets', None)
    up, peak = round(float(ring_up(u)[0]), 3), round(peak, 2)
    why = [] if up >= script.UP else ['not up']
    why += [] if peak <= 10 else ['own arm over 10 N'] if most[1] > 10 else ['cloth over 10 N'] if most[0] > 10 else ['both together over 10 N']
    return dict(row, good=int(script.good(up, peak)), share=up, peak_n=peak, cloth_n=most[0], robot_n=most[1], steps=steps, at=at, why=', '.join(why), moved_mm=round(moved, 1), gender=u.gender, size_mm=round(1000 * script.arm_radius(u), 1))


def sleeve_off(group, person, watch=None):
    from tools.compare.others import ARMS, OFF
    from tools.dressing_path.run import ROBOTS
    from tools.sleeve_off import run as off
    from tools.tuned_script import run as script                        # also puts the other bodies into CONDS
    robot, cond, arm = ROBOTS[person % 5], group if group in SIZE else 'nominal', ARMS[person // 5 % 4]
    u, row = off.scene(robot, cond), dict(robot=robot, scene=arm)
    true_line, true_rings, undress, usual_reset, wrong = off.arm_line, off.rings, off.undress, type(u).reset, error_of(person)
    more = dict([(lambda k, v: (k, float(v)))(*ARM[group].split('='))])
    moved = [0.0]

    def reset(*, seed=None, options=None):
        return usual_reset(u, seed=seed, options=script.other_arm(u, person, more))

    def rings(u):                                                       # what is counted goes by the real arm
        told, off.arm_line = off.arm_line, true_line
        try:
            return true_rings(u)
        finally:
            off.arm_line = told

    def taking_off(u, t, go, **kw):                                     # the robot takes the arm to be 2 cm from where it is, as in the other tasks
        off.rings, off.arm_line, wrist = rings, lambda u: tuple(x + wrong for x in true_line(u)), u.sim.data.xpos[u.wrist_id].copy()
        if group == 'sudden movement':
            row['start'] = jerk(u, person, 20, 140)

        def step(action):
            go(action)
            moved[0] = max(moved[0], 1000 * float(np.linalg.norm(u.sim.data.xpos[u.wrist_id] - wrist)))
        return undress(u, t, step, **kw)
    u.__dict__.pop('update_human_targets', None)
    u.reset, off.undress = reset, taking_off
    try:
        r = off.episode((robot, cond, arm, OFF, person), watch)
    finally:
        off.undress, off.arm_line, off.rings = undress, true_line, true_rings
        u.__dict__.pop('reset', None), u.__dict__.pop('update_human_targets', None)
    row.update(error=r['error'], gender=u.gender, size_mm=round(1000 * script.arm_radius(u), 1), moved_mm=round(moved[0], 1))
    if 'up_moved' not in r or not off.was_on(r):
        return dict(row, start='was not on', good=0, why='was not on')
    if r['error']:
        return dict(row, good=0, why='stopped')
    why = [] if int(r['rings_left']) == 0 else ['not off']
    why += [] if r['off_n'] <= 10 else ['own arm over 10 N'] if r['off_robot_n'] > 10 else ['cloth over 10 N']
    return dict(row, good=int(off.good(r)), share=r['rings_left'], peak_n=r['off_n'], cloth_n=r['off_cloth_n'], robot_n=r['off_robot_n'], steps=r['off_steps'], why=', '.join(why))


def on_the_front(seed):
    """The same person (gender, size, place) lying on the front: legs straight, feet stretched, arms beside the body as they come to rest, the head turned to one side."""
    from dataclasses import replace
    p, rng = _BUSY['person'](seed), np.random.default_rng([396, seed])
    side = rng.choice([-1, 1])
    angles = dict(right_hip_x=0, left_hip_x=0, right_knee=10, left_knee=10, head_z=60 * side, right_ankle_x=40, left_ankle_x=40)
    return replace(p, pose='on the front', roll=180 + float(rng.uniform(-8, 8)), angles=tuple((j, a + float(rng.uniform(-8, 8))) for j, a in angles.items()))


def in_bed(task, group, person, watch=None, target=None):
    from tools.blanket_cover import scene
    from tools.compare.others import TASKS
    way = TASKS[task]['methods']['script'] + ''.join('|%s=%s' % kv for kv in SIZE.get(group, {}).items())
    _BUSY.setdefault('person', scene.person)
    scene.person = on_the_front if group == 'on the front' else _BUSY['person']
    try:
        if task == 'towel':
            from tools.towel import run
            r = run.episode((person, target, way), watch)
        else:
            from tools.blanket_cover import run
            r = run.episode((person, way), watch)
    finally:
        scene.person = _BUSY['person']
    share = r.get('target_min' if task == 'towel' else 'cover_min', '')
    row = dict(robot='Stretch', scene=target or '', share=share, peak_n=r.get('cloth_n', ''), cloth_n=r.get('cloth_n', ''), robot_n=r.get('robot_person_n', ''), gender=r['gender'], size_mm=round(1000 * r['radius']), start=r['pose'] if group != 'on the front' else 'on the front', error=r['error'])
    if r['error']:
        return dict(row, good=0, good_own_limit=0, why='stopped')
    why = [w for w, x in (('too little covered', share < 0.9), ('head covered', r['head_max'] > 0.10 or r['head_after'] > 0.02), ('cloth over 10 N', r['cloth_n'] > 10), ('robot on the person', r['robot_person_n'] > 1), ('robot on the bed', r['robot_bed_n'] > 5), ('robots touch', r['robots_n'] > 1)) if x]
    return dict(row, good=int(run.good(r, force=10.0)), good_own_limit=int(run.good(r)), why=', '.join(why), steps=round(10 * r['seconds_task']))


HEAD = ('j_head_x', 'j_head_y', 'j_head_z')
TURNS = np.radians([12.0, 8.0, 30.0])                                   # nod, tilt, turn: this far to either side, each back and forth once in 3 to 5 s


def moving_head(scene):
    """The bib's scene with a person who nods and turns the head all the time. The robots know the head as it was at the start."""
    class Restless(scene.Seated):
        def __init__(self, size):
            super().__init__(size)
            self.live_joints = HEAD

        def sit(self, p):
            super().sit(p)
            self.middle = self.poser.ref_data.qpos[self.poser.ref.jnt_qposadr[self.poser.live_ref_ids]].copy()
            self.sim.data.qpos[self.qadr] = self.sim.data.ctrl[self.actuators] = self.middle

    class Bib(scene.Bib):
        def _build(self):
            usual, scene.Seated = scene.Seated, Restless
            try:
                super()._build()
            finally:
                scene.Seated = usual
            h, sim, rng, step = self.human, self.sim, np.random.default_rng([396, self.person.seed]), self.sim.step
            sim.set_servos(h.actuators, 20.0, 5.0)
            speed, start = 2 * np.pi / rng.uniform(3, 5, 3), sim.data.time
            sign, box = rng.choice([-1, 1], 3), sim.model.jnt_range[h.joint_ids].T
            head = [g for g in h.geoms if sim.model.body(sim.model.geom_bodyid[g]).name == 'human/head']

            def move():
                sim.data.ctrl[h.actuators] = np.clip(h.middle + sign * TURNS * np.sin(speed * (sim.data.time - start)), *box)
                step()
                if not sim.data.eq_active[self.grips].any() and hasattr(self, 'view'):      # after letting go: is the face free where it is now?
                    self.view.see_head(head)
            sim.step = move

    class View(scene.View):
        def see_head(self, head):
            if not hasattr(self, 'behind'):
                self.behind = np.where(self.face, -9.0, self.front)
            at = self.bib.sim.data.geom_xpos[head[0]]
            now = np.full_like(self.front, -9.0)
            for i in np.flatnonzero(abs(self.x - at[0]) <= 0.2):
                for j in np.flatnonzero(abs(self.z - at[2]) <= 0.2):
                    t = max(self.ray(g, np.array([self.x[i], -2.0, self.z[j]]), np.array([0, 1.0, 0])) for g in head)
                    now[i, j] = 2.0 - t if t >= 0 else -9.0
            self.face, self.front = (now > self.behind) & ~self.chest, np.maximum(self.behind, now)
    return Bib, View


def bib(group, person, watch=None):
    from tools.bib_place import run, scene
    from tools.compare.others import TASKS
    way, usual = TASKS['bib']['methods']['script'] + ''.join('|%s=%s' % kv for kv in SIZE.get(group, {}).items()), (scene.Bib, scene.View)
    if group == 'head not still':
        scene.Bib, scene.View = moving_head(scene)
    try:
        r = run.episode((person, way), watch)
    finally:
        scene.Bib, scene.View = usual
    row = dict(robot='Stretch', scene=r['posture'], share=r.get('cover_min', ''), peak_n=r.get('cloth_n', ''), cloth_n=r.get('cloth_n', ''), robot_n=r.get('robot_person_n', ''), gender=r['gender'], size_mm=round(1000 * r['radius']), error=r['error'])
    if r['error']:
        return dict(row, good=0, good_own_limit=0, why='stopped')
    why = [w for w, x in (('too little covered', r['cover_min'] < 0.9), ('face covered', r['face_max'] > 0.02), ('over 2 N on the neck', r['neck_n'] > 2), ('cloth over 10 N', r['cloth_n'] > 10), ('robot on the person', r['robot_person_n'] > 1), ('robot on the chair', r['robot_chair_n'] > 5), ('robots touch', r['robots_n'] > 1)) if x]
    if r.get('magnet', 2) < 2:
        why.append('magnets did not hold')
    return dict(row, good=int(run.good(r, force=10.0)), good_own_limit=int(run.good(r)), why=', '.join(why), steps=round(10 * r['seconds_task']))


def episode(job, watch=None):
    task, group, person, target = job
    t = time.time()
    try:
        r = {'sleeve on': sleeve_on, 'sleeve off': sleeve_off, 'bib': bib}[task](group, person, watch) if task in ('sleeve on', 'sleeve off', 'bib') else in_bed(task, group, person, watch, target or None)
    except Exception as x:                                                                               # noqa: BLE001
        from tools.tuned_script import run as script
        script._ENVS.clear()
        r = dict(good=0, error='%s: %s' % (type(x).__name__, str(x)[:120]), why='no starting posture' if 'pose' in str(x) else 'stopped')
    r = {k: round(float(v), 3) if isinstance(v, float) else v for k, v in r.items()}
    return dict(dict(scene=target), **r, task=task, group=group, person=person, seconds=round(time.time() - t))


def several(jobs):
    return [episode(j) for j in jobs]


def jobs_of(task, people, groups):
    targets = ('chest', 'middle', 'lower legs') if task == 'towel' else ('',)
    J = {}
    for p in people:
        for g in groups:
            J.setdefault((p % 5, g in SIZE and g) if 'sleeve' in task else p, []).extend((task, g, p, t) for t in targets)
    return J


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('--task', required=True)
    a.add_argument('--people', required=True)
    a.add_argument('--groups', help='only these, ; between')
    a.add_argument('--workers', type=int, default=4)
    a.add_argument('--out', required=True)
    a.add_argument('--minutes', type=float, default=1e9, help='start nothing new after so long')
    a = a.parse_args()
    assert os.environ.get('ASSISTIVE_FRICTION') == 'true' and os.environ.get('ASSISTIVE_BODY') == BODY[a.task], 'set ASSISTIVE_FRICTION=true ASSISTIVE_BODY=%s' % BODY[a.task]
    lo, hi = map(int, (a.people.split('-') * 2)[:2])
    assert not any(lo <= x <= hi for x in LOCKED), 'these people are locked for the final test'
    groups = a.groups.split(';') if a.groups else GROUPS[a.task]
    assert all(g in GROUPS[a.task] for g in groups), groups
    done, new = set(), not os.path.exists(a.out)
    if not new:
        with open(a.out) as f:
            done = {(r['task'], r['group'], int(r['person']), r['scene'] if a.task == 'towel' else '') for r in csv.DictReader(f)}
    jobs, end = [], time.time() + 60 * a.minutes
    for v in jobs_of(a.task, range(lo, hi + 1), groups).values():
        v = [j for j in v if j not in done]
        jobs += [v[i:i + 6] for i in range(0, len(v), 6)]
    print('%d runs to do, %d done' % (sum(map(len, jobs)), len(done)), flush=True)

    def given():
        for j in jobs:
            if time.time() < end:
                yield j
    with open(a.out, 'a', newline='') as f, mp.get_context('spawn').Pool(a.workers, maxtasksperchild=6) as pool:
        w = csv.DictWriter(f, FIELDS, restval='')
        if new:
            w.writeheader()
        for rows in pool.imap_unordered(several, given()):
            w.writerows(rows)
            f.flush()


if __name__ == '__main__':
    main()
