"""A dressing robot that asks the person to raise the arm: before the start, or when it notices trouble. Script `ML` of card 286, five robots.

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
AWAY = dict(ramp=(92.0, 102.0), margin=0.04, low=(32.0, 42.0))      # ML at 4 cm from the arm instead of 2
ROUND = dict(past=0.16, lift=0.06, reach=0.5, steps=(0, 35, 105, 180, 200), margin=0.04)      # the same, wide round the elbow however high the arm is
MID = 75                                        # clock when the sleeve is halfway up the forearm: the robot backs off to here
LATE = (32, 42), (145, 165)                     # clock when a person who goes well is dressed: ML goes round a low arm sooner than round a raised one
# when: '' never, 'start', 'trouble' (from MID on: force over `at` times the robot's limit, or not dressed at LATE)
# what: 'ask' or 'back'; low: only a person whose upper arm is raised less than this (degrees from hanging down) is asked; first, then: the path before and after a pause
# tries: pauses at most; to: the clock the robot backs off to, 0 is 16 cm in front of the hand, the sleeve is off again
# nth: the pause in which it asks; in the others the robot only backs off, so 'ask' and 'back' differ in nothing but the first answer to the same trouble.
HOW = {}
for _path, _name in (('ML', ''), ('away', ' away'), ('round', ' round')):
    HOW['never' + _name] = dict(first=_path)
    HOW['start' + _name] = dict(when='start', what='ask', first=_path, then=_path)
    for _at in (0.1, 0.25, 0.5):
        for _what in ('ask', 'back'):
            HOW['%s%s %g' % (_what, _name, _at)] = dict(when='trouble', what=_what, at=_at, then=_path, tries=3, low=GOAL - 5)
            HOW['%s off%s %g' % (_what, _name, _at)] = dict(when='trouble', what=_what, at=_at, then=_path, tries=3, low=GOAL - 5, to=0)
for _at in (0.1, 0.25):
    HOW['ask second %g' % _at] = dict(HOW['ask round %g' % _at], nth=2)           # the first time the robot tries alone
HOW['rule'] = dict(HOW['start'], low=30.0)                                       # the rule of PLAN.md: ask before the start if the upper arm hangs lower than this
for _answer in ('late', 'part', 'none'):
    HOW['rule %s' % _answer] = dict(HOW['rule'], answer=_answer)
    HOW['ask %s' % _answer] = dict(HOW['ask round 0.25'], answer=_answer)
FIELDS = ('person', 'robot', 'elbow', 'raised', 'size', 'how', 'dressed', 'peak_n', 'limit_n', 'steps', 'pauses', 'asks', 'paused_at', 'why', 'peak_before',
          'raised_real', 'raised_end', 'best_m', 'up_max', 'up_end', 'gender', 'impairment', 'error')
# how the person answers: steps until the arm moves, share of the way it goes. The robot waits until the arm is up, at most 6 s
ANSWERS = {'full': dict(), 'late': dict(late=50), 'part': dict(share=0.5), 'none': dict(share=0.0)}


class Clock:
    """The environment as the script sees it, with our clock instead of its step counter."""
    def __init__(self, env):
        self.env, self.iteration = env, 0.0

    def __getattr__(self, k):
        return getattr(self.env, k)


def person(p, elbow='75-105', arm='25-38', low=2 / 3):
    r, f = np.random.default_rng([p, 276]), lambda x: map(float, x.split('-'))
    size, elbow = r.uniform(0.92, 1.08), r.uniform(*f(elbow))
    raised = r.uniform(*f(arm)) if r.uniform() < low else r.uniform(42, 50)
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


def run(env, seed, limit, when='', what='back', at=0.25, first='ML', then='ML', tries=1, nth=1, to=MID, wait=60, low=90.0, answer='full', trace=None):
    from tools.dressing_path.teacher import PATHS, PathTeacher
    paths = dict(PATHS, away=AWAY, round=ROUND)
    env.reset(seed=seed)
    u = env.unwrapped
    u.EPISODE_STEPS = STEPS + 1
    see, arm, path = Clock(u), Arm(u, **ANSWERS[answer]), first
    raised, script = arm.angle(), PathTeacher(see, **paths[path])
    peak, force, pauses, asks, until, left, wants, paused, why, before, top = 0.0, 0.0, 0, 0, -1, 0.0, False, '', '', '', 0.0
    for n in range(STEPS):
        t = see.iteration
        if n > until and pauses < tries:
            watch = when == 'trouble' and t > MID + 5
            w = 'start' if when == 'start' and n == 0 and arm.angle() < low else 'force' if watch and force > at * limit else 'late' if watch and t >= (145 if path == 'round' else np.interp(arm.angle(), *LATE)) else ''
            if w:
                pauses += 1
                left = max(t - to, 0)
                until = n + int(np.ceil(left / BACK))
                if what == 'ask' and pauses == nth and arm.angle() < low:
                    arm.ask(GOAL)
                    wants, asks, until = True, 1, n + wait
                if pauses == nth or not paused:
                    paused, why, before = n, w, round(peak, 3)
        if wants and left <= 0 and arm.angle() > GOAL - 5:         # the arm is up: go on; without an answer after `wait` steps
            until, wants = min(until, n), False
        if pauses and left <= 0 and path != then:
            offset, script, path, see.iteration = script.offset, PathTeacher(see, **paths[then]), then, float(to)
            script.offset = offset
        if n > until:
            see.iteration = min(see.iteration + 1, PLAN)
        elif left > 0:
            see.iteration, left = max(t - BACK, 0), left - BACK
        if pauses and to < 35:
            script.lead = 0.015 + 0.15 * max(0.0, 1 - see.iteration / 35)
        arm.step()
        _, _, _, _, info = u.step(np.clip(script.action(), -1, 1))
        force = float(info['total_force_on_human_newtons'])
        k = u.sleeve_state
        up = k['distance_along_upperarm'] / k['upperarm_length'] if k['upperarm_in_sleeve'] else 0.0       # share of the upper arm, as in card 288
        peak, top = max(peak, force), max(top, up)
        if trace is not None:
            trace.append((n, see.iteration, round(force, 2), round(float(u.task_success), 3), round(arm.angle(), 1), int(info['forearm_in_sleeve']), int(info['upperarm_in_sleeve'])))
        if info['task_success']:
            break
    return [int(info['task_success']), round(peak, 3), limit, n + 1, pauses, asks, paused, why, before, round(raised, 1), round(arm.angle(), 1), round(float(u.task_success), 3), round(top, 3), round(up, 3), u.gender, u.impairment]


def scene(job):
    p, how, trace, kind = job
    import assistive_mujoco  # noqa: F401
    from tools.generalization import variants
    robot, size, elbow, raised = person(p, *kind)
    name, out = 'Dressing' + robot, []
    env = variants.make('assistive_mujoco/%s-v0' % name, size, size, {'j_left_elbow': -np.radians(elbow - 90), 'j_left_shoulder_x': -np.radians(raised - 45)})
    for w in how:
        row, tr = [p, robot, round(elbow, 1), round(raised, 1), round(size, 3), w], [] if trace else None
        try:
            out.append(row + run(env, p, LIMITS[name], trace=tr, **HOW[w]) + [''])
        except Exception as x:
            out.append(row + [0, '', LIMITS[name], 0] + [''] * 12 + ['%s: %s' % (type(x).__name__, str(x)[:70])])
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
    a.add_argument('--elbow', default='75-105')
    a.add_argument('--arm', default='25-38', help='how far a low arm is raised')
    a.add_argument('--low', type=float, default=2 / 3, help='share of people with a low arm, the others 42 to 50 degrees')
    a.add_argument('--workers', type=int, default=1)
    a.add_argument('--out')
    a.add_argument('--trace', help='folder for one file per episode: step, clock, force, progress, arm, forearm in, upper arm in')
    a.add_argument('--summarize')
    a.add_argument('--base', default='never')
    a = a.parse_args()
    if a.summarize:
        return summarize(a.summarize, a.base)
    people = [p for x in a.people.split(',') for p in range(int(x.split('-')[0]), int(x.split('-')[-1]) + 1)]
    jobs, t = [(p, a.how.split(';'), a.trace, (a.elbow, a.arm, a.low)) for p in people], time.time()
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
