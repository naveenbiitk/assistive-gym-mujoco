"""A dressing robot that notices trouble, pauses, and asks the person to raise the arm. Script `adaptive`, five robots.

    python -m tools.ask_pose.ask --people 276000-276059 --how 'never;start;...' --out dev.csv --workers 8
    python -m tools.ask_pose.ask --summarize dev.csv

Every person is another case: own robot, size, elbow, arm height, start, sex and impairment. All ways of `HOW` start from the same reset.
A clock of our own runs the script's plan (0 to 200): in a pause it stands still or runs backwards, and the gripper follows the arm.
"""
import argparse
import csv
import json
import multiprocessing as mp
import os
import time

os.environ.setdefault('OMP_NUM_THREADS', '1')

import numpy as np

from tools.dressing_path.run import LIMITS, ROBOTS, sign_test

GOAL, STEPS, PLAN, BACK = 45.0, 400, 200, 2          # degrees to ask for; steps of 0.1 s at most; end of the script's plan; its speed backwards
# when: '' never, 'start', 'trouble' (force over `at` times the robot's limit, or not dressed when the clock passes `late`)
# what: 'ask' or 'back'; to: the clock value the robot backs off to; path: the path once it is there; tries: pauses at most. After the first pause the
# robot only backs off, so 'ask' and 'back' differ in nothing but the first answer to the same trouble.
HOW = {'never': dict(when=''), 'start': dict(when='start', what='ask'),
       'never wide': dict(when='', path0='wide slow'), 'start wide': dict(when='start', what='ask', path0='wide slow')}      # the wide path from the first step
for _at in (0.1, 0.25, 0.5):
    HOW['start back %g' % _at] = dict(when='start', what='ask', at=_at, to=85, tries=4, path='wide slow')
    for _what in ('ask', 'back'):
        for _to in (85, 60):
            HOW['%s %d %g' % (_what, _to, _at)] = dict(when='trouble', what=_what, at=_at, to=_to, tries=3)
        HOW['%s wide %g' % (_what, _at)] = dict(when='trouble', what=_what, at=_at, to=85, tries=3, path='wide slow')
    HOW['swerve %g' % _at] = dict(when='trouble', what='back', at=_at, to=PLAN, tries=1, path='wide slow')      # no way back, at once wide round the elbow
FIELDS = ('person', 'robot', 'elbow', 'raised', 'size', 'how', 'dressed', 'peak_n', 'limit_n', 'steps', 'pauses', 'asks', 'paused_at', 'why', 'peak_before',
          'raised_real', 'raised_end', 'best_m', 'gender', 'impairment', 'error')


# how the person answers: steps until the arm moves, share of the way it goes
ANSWERS = {'full': dict(), 'late': dict(late=50), 'part': dict(share=0.5), 'none': dict(share=0.0)}


class Clock:
    """The environment as the script sees it, with our clock instead of its step counter."""
    def __init__(self, env):
        self.env, self.iteration = env, 0.0

    def __getattr__(self, k):
        return getattr(self.env, k)


def person(p, low=2 / 3):
    r = np.random.default_rng([p, 276])
    size, elbow = r.uniform(0.92, 1.08), r.uniform(75, 105)
    raised = r.uniform(25, 38) if r.uniform() < low else r.uniform(42, 50)
    return ROBOTS[p % 5], float(size), float(elbow), float(raised)


class Arm:
    """The person's own arm movement: the shoulder's target goes to `goal` degrees, eased over `move` steps after `late` steps."""
    def __init__(self, u, late=10, move=20, share=1.0):
        self.u, self.h, self.late, self.move, self.share = u, u.human, late, move, share
        self.i, self.n, self.by, self.q = u.human.live_joints.index('j_left_shoulder_x'), None, 0.0, u.human.target_angles.copy()

    def angle(self):
        d = self.u.sim.data
        x = d.xpos[self.u.shoulder_id] - d.xpos[self.u.elbow_id]
        return float(np.degrees(np.arccos(x[2] / np.linalg.norm(x))))

    def ask(self, goal):
        self.n, self.by = 0, self.share * max(0.0, goal - self.angle())

    def step(self):
        if self.n is None:
            return
        self.n += 1
        x = np.clip((self.n - self.late) / self.move, 0, 1)
        q = self.q.copy()
        q[self.i] -= np.radians(self.by) * 0.5 * (1 - np.cos(np.pi * x))
        m = self.u.sim.model
        j = self.h.joint_ids[self.i]
        if m.jnt_limited[j]:
            q[self.i] = np.clip(q[self.i], *m.jnt_range[j])
        self.h.target_angles = q
        if self.u.impairment != 'tremor':
            self.u.sim.data.ctrl[self.h.actuators] = q


def run(env, seed, limit, when='', what='ask', at=0.5, late=160, to=85, path0='adaptive', path='adaptive', tries=1, wait=60, low=90.0, answer='full', trace=None):
    from tools.dressing_path.teacher import PATHS, PathTeacher
    env.reset(seed=seed)
    u = env.unwrapped
    u.EPISODE_STEPS = STEPS + 1
    see, arm = Clock(u), Arm(u, **ANSWERS[answer])
    first = arm.angle()
    script = PathTeacher(see, **PATHS[path0])
    peak, force, pauses, until, left, asked, why, before, new, wants, asks = 0.0, 0.0, 0, -1, 0.0, '', '', '', False, False, 0
    for n in range(STEPS):
        t = see.iteration
        if n > until and pauses < tries:
            watch = t > min(to, 85) + 5 and (when == 'trouble' or when == 'start' and pauses)         # before that the sleeve is not at the elbow yet
            why_now = 'start' if when == 'start' and n == 0 else 'force' if watch and force > at * limit else 'late' if watch and t >= late else ''
            if why_now:
                pauses += 1
                do = what if pauses == 1 and arm.angle() < low else 'back'
                left = max(t - to, 0)
                until = n + max(wait if do == 'ask' else 0, int(left / BACK))
                if do == 'ask':
                    arm.ask(GOAL)
                    wants, asks = True, 1
                if pauses == 1:
                    asked, why, before = n, why_now, round(peak, 3)
                new = path != 'adaptive' and why_now != 'start'
        if wants and left <= 0 and arm.angle() > GOAL - 5:         # the arm is up: go on; without an answer after `wait` steps
            until, wants = min(until, n), False
        if new and left <= 0:
            offset, script, new = script.offset, PathTeacher(see, **PATHS[path]), False
            script.offset = offset
        if n > until:
            see.iteration = min(t + 1, PLAN)
        elif left > 0:
            see.iteration, left = max(t - BACK, 0), left - BACK
        arm.step()
        _, _, _, _, info = u.step(np.clip(script.action(), -1, 1))
        force = float(info['total_force_on_human_newtons'])
        peak = max(peak, force)
        if trace is not None:
            trace.append((n, see.iteration, round(force, 2), round(float(u.task_success), 3), round(arm.angle(), 1), int(info['forearm_in_sleeve']), int(info['upperarm_in_sleeve'])))
        if info['task_success']:
            break
    return [int(info['task_success']), round(peak, 3), limit, n + 1, pauses, asks, asked, why, before, round(first, 1), round(arm.angle(), 1), round(float(u.task_success), 3), u.gender, u.impairment]


def scene(job):
    p, how, trace = job
    import assistive_mujoco  # noqa: F401
    from tools.generalization import variants
    robot, size, elbow, raised = person(p)
    name, out = 'Dressing' + robot, []
    env = variants.make('assistive_mujoco/%s-v0' % name, size, size, {'j_left_elbow': -np.radians(elbow - 90), 'j_left_shoulder_x': -np.radians(raised - 45)})
    for w in how:
        row, tr = [p, robot, round(elbow, 1), round(raised, 1), round(size, 3), w], [] if trace else None
        try:
            out.append(row + run(env, p, LIMITS[name], trace=tr, **HOW[w]) + [''])
        except Exception as x:
            out.append(row + [0, '', LIMITS[name], 0] + [''] * 10 + ['%s: %s' % (type(x).__name__, str(x)[:70])])
        if trace:
            with open('%s/%d_%s.json' % (trace, p, w.replace(' ', '_')), 'w') as f:
                json.dump(tr, f)
    env.close()
    return out


def within(r):
    return int(int(r['dressed']) and float(r['peak_n']) <= float(r['limit_n']))


def summarize(path, base='never'):
    with open(path) as f:
        rows = list(csv.DictReader(f))
    c = {}
    for r in rows:
        c.setdefault(r['how'], {})[r['person']] = r
    print('| How | People | Dressed | Within the limit | low arm | good arm | Median peak N | Median steps | Paused | Asked | against %s |\n|---|' % base + '---:|' * 10)
    for h, v in c.items():
        d = [within(r) - within(c[base][k]) for k, r in v.items() if k in c.get(base, {})]
        part = lambda lo: '%d/%d' % (sum(within(r) for r in v.values() if (float(r['raised']) < 40) == lo), sum((float(r['raised']) < 40) == lo for r in v.values()))  # noqa: E731
        fine = [r for r in v.values() if not r['error']]
        print('| %s | %d | %d | %d | %s | %s | %.1f | %d | %d | %d | +%d -%d, p = %.2g |' % (
            h, len(v), sum(int(r['dressed']) for r in v.values()), sum(map(within, v.values())), part(True), part(False), np.median([float(r['peak_n']) for r in fine]),
            np.median([int(r['steps']) for r in fine]), sum(int(r['pauses']) > 0 for r in fine), sum(int(r.get('asks') or 0) for r in fine), d.count(1), d.count(-1), sign_test(d.count(1), d.count(-1))))
    print('errors', sum(bool(r['error']) for r in rows), sorted({r['error'][:60] for r in rows if r['error']})[:3])


def main():
    a = argparse.ArgumentParser()
    a.add_argument('--people')
    a.add_argument('--how', default=';'.join(HOW))
    a.add_argument('--workers', type=int, default=1)
    a.add_argument('--out')
    a.add_argument('--trace', help='folder for one file per episode: step, clock, force, progress, arm, forearm in, upper arm in')
    a.add_argument('--summarize')
    a.add_argument('--base', default='never')
    a = a.parse_args()
    if a.summarize:
        return summarize(a.summarize, a.base)
    lo, _, hi = a.people.partition('-')
    jobs, t = [(p, a.how.split(';'), a.trace) for p in range(int(lo), int(hi or lo) + 1)], time.time()
    with open(a.out, 'x', newline='') as f, mp.Pool(a.workers, maxtasksperchild=8) as pool:
        w = csv.writer(f)
        w.writerow(FIELDS)
        for rows in pool.imap_unordered(scene, jobs):
            w.writerows(rows)
            f.flush()
    print('%d people, %.0f s' % (len(jobs), time.time() - t))
    summarize(a.out, a.base)


if __name__ == '__main__':
    main()
