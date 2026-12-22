"""An arm partner from somebody else: plug it in, check it, and run it with the robot of card 314.

A partner is a class with two methods. The harness keeps it inside the person's limits and counts what it does.

    class MyArm:
        def __init__(self, seed): ...
        def act(self, seen) -> (lift, forward, straighten)      # degrees from the arm's start pose, wanted now; called every 0.1 s

`seen` is a dict, everything noisy as a person would know it:
    time          s since the start
    arm           (lift, forward, straighten): its own joints in degrees from the start, noise 2 degrees (sd)
    raised, bend  degrees: how high the upper arm is (0 hangs, 90 level) and how far the elbow is bent (0 straight), same noise
    gripper, cuff m, from the wrist, world axes (x: the person's left, y: behind the person, z: up), noise 2 cm (sd, one offset per person and a little wandering)
    elbow         m, the elbow from the wrist, same axes, no noise
    force         N on the arm now
    asked         degrees the robot asks the arm to be raised to, or None

    python -m tools.two_agents.partner --partner tools.two_agents.partner:Still --people 320000-320007 --robot still --out still.csv
"""
import argparse
import csv
import importlib
import multiprocessing as mp
import os
import time

os.environ.setdefault('OMP_NUM_THREADS', '1')

import numpy as np

from tools.ask_pose.ask import GOAL, PLAN, Clock, person
from tools.ask_pose.whole import BELOW, KIND, WAIT
from tools.dressing_path.run import LIMITS
from tools.dressing_path.teacher import PATHS, PathTeacher, bend, up_the_arm
from tools.two_agents.room import MOST, SPEED, Mover

SIGN = np.array([-1.0, -1.0, 1.0])                 # the joints: lift is minus, forward is minus, straighter is plus
FIELDS = ('person', 'robot', 'elbow', 'raised', 'size', 'partner', 'with', 'goal', 'too_hard', 'peak_n', 'limit_n', 'up_end', 'asked', 'wanted_deg', 'really_deg', 'blocked_deg', 'fastest_deg_s', 'stopped', 'cut', 'raised_end', 'bend_end', 'gender', 'impairment', 'error')


class Still:
    """Never moves."""
    def __init__(self, seed):
        pass

    def act(self, seen):
        return 0.0, 0.0, 0.0


class Raises:
    """An example: raises the arm once when it is asked, after a reaction time, and holds it."""
    def __init__(self, seed):
        self.wait, self.lift = np.random.default_rng([seed, 1]).uniform(0.4, 1.2), None

    def act(self, seen):
        if seen['asked'] and seen['time'] >= self.wait and self.lift is None:
            self.lift = max(0.0, seen['asked'] - seen['raised'])
        return self.lift or 0.0, 0.0, 0.0


class Reaches:
    """An example that tries every direction: 15 degrees forward at first, then 30 degrees straighter."""
    def __init__(self, seed):
        pass

    def act(self, seen):
        return 0.0, 15.0, 30.0 if seen['time'] > 5 else 0.0


class Senses:
    """What the person knows. The noise belongs to the person, so every partner gets the same."""
    def __init__(self, u, arm, p):
        self.u, self.arm, self.r = u, arm, np.random.default_rng([p, 3141])
        self.off, self.w, self.start = 0.02 * self.r.normal(size=(2, 3)), self.r.normal(size=(2, 3)), arm.real.copy()

    def look(self, n, asked):
        u, d, r = self.u, self.u.sim.data, self.r
        keep = np.exp(-0.1)
        self.w = keep * self.w + np.sqrt(1 - keep ** 2) * r.normal(size=(2, 3))
        shoulder, elbow, wrist = (d.xpos[i].copy() for i in (u.shoulder_id, u.elbow_id, u.wrist_id))
        gripper, cuff = d.site_xpos[u.ee_site] - wrist, np.concatenate(u.sleeve.triangle_points()).mean(axis=0) - wrist
        return dict(time=0.1 * n, arm=tuple(SIGN * np.degrees(d.qpos[self.arm.qadr][self.arm.own] - self.start) + r.normal(0, 2, 3)), raised=self.arm.angle() + r.normal(0, 2), bend=bend(shoulder, elbow, wrist) + r.normal(0, 2),
                    gripper=tuple(gripper + self.off[0] + 0.01 * self.w[0]), cuff=tuple(cuff + self.off[1] + 0.01 * self.w[1]), elbow=tuple(elbow - wrist), force=float(u.robot_force_newtons + u.cloth_force_newtons), asked=GOAL if asked else None)


def load(name):
    module, _, cls = name.partition(':')
    return getattr(importlib.import_module(module), cls)


def run(env, p, limit, make, robot):
    env.reset(seed=p)
    u = env.unwrapped
    u.EPISODE_STEPS = PLAN + WAIT + 2
    see, arm, partner = Clock(u), Mover(u), make(p)
    senses, script = Senses(u, arm, p), PathTeacher(see, **PATHS['ML up fit 0.7'])
    asked = waiting = arm.angle() < BELOW
    waited = n = cut = 0
    peak = fastest = 0.0
    while see.iteration < PLAN:
        want = np.asarray(partner.act(senses.look(n, asked)), dtype=float)
        assert want.shape == (3,) and np.isfinite(want).all(), 'act() must return three finite numbers'
        cut += int((np.abs(want) > MOST + 1e-9).any())
        before = arm.real.copy()
        arm.follow(SIGN * np.clip(want, -MOST, MOST))
        _, _, term, trunc, info = u.step(np.clip(script.action(), -1, 1) if robot == 'today' else np.zeros(u.action_robot_len, dtype=np.float32))
        assert not (term or trunc)
        arm.measure()
        fastest, peak, n = max(fastest, 10 * float(np.degrees(np.abs(arm.real - before)).max())), max(peak, float(info['total_force_on_human_newtons'])), n + 1
        if waiting:
            waited += 1
            waiting = waited < WAIT and arm.angle() <= GOAL - 5
        else:
            see.iteration += 1
    up, d = up_the_arm(u.sleeve_state), u.sim.data
    return [int(peak <= limit and up >= 0.6), int(peak > limit), round(peak, 3), limit, round(up, 3), int(asked), round(arm.moved, 1), round(arm.really, 1), round(arm.blocked, 1), round(fastest, 1), arm.stopped, cut,
            round(arm.angle(), 1), round(bend(*(d.xpos[i] for i in (u.shoulder_id, u.elbow_id, u.wrist_id))), 1), u.gender, u.impairment]


def scene(job):
    p, partner, robots = job
    import assistive_mujoco  # noqa: F401
    from tools.generalization import variants
    robot, size, elbow, raised = person(p, *KIND)
    name, out = 'Dressing' + robot, []
    cls = variants.variant_class('assistive_mujoco/%s-v0' % name, size, size, {'j_left_elbow': -np.radians(elbow - 90), 'j_left_shoulder_x': -np.radians(raised - 45)})
    env = cls()
    for w in robots:
        row = [p, robot, round(elbow, 1), round(raised, 1), round(size, 3), partner, w]
        try:
            out.append(row + run(env, p, LIMITS[name], load(partner), w) + [''])
        except Exception as x:
            out.append(row + [0, 0, '', LIMITS[name]] + [''] * 12 + ['%s: %s' % (type(x).__name__, str(x)[:70])])
    env.close()
    return out


def summarize(path):
    with open(path) as f:
        rows = list(csv.DictReader(f))
    print('| Partner, robot | People | Sleeve up, never too hard | Too hard | Wanted, degrees | Really moved | Held back over 10 degrees | Fastest, degrees/s | Errors |\n|---|---:|---:|---:|---:|---:|---:|---:|---:|')
    for k in dict.fromkeys((r['partner'], r['with']) for r in rows):
        v = [r for r in rows if (r['partner'], r['with']) == k]
        ok = [r for r in v if not r['error']]
        n, m = len(v), lambda f: np.median([float(r[f]) for r in ok]) if ok else float('nan')                    # noqa: E731
        s = lambda f: sum(int(r[f]) for r in ok)                                                                 # noqa: E731
        held = sum(float(r['blocked_deg']) > 10 for r in ok)
        print('| %s, %s | %d | %s | %s | %.0f | %.0f | %.0f %% (%d) | %.0f | %d |' % (k[0].split(':')[-1], k[1], n, *(('%.0f %% (%d)' % (100 * s(f) / n, s(f))) if k[1] == 'today' else 'not tried' for f in ('goal', 'too_hard')), m('wanted_deg'), m('really_deg'), 100 * held / n, held, max((float(r['fastest_deg_s']) for r in ok if r['impairment'] != 'tremor'), default=0), n - len(ok)))
    print('steps in which a partner wanted more than %s degrees and was cut: %d' % (MOST.astype(int).tolist(), sum(int(r['cut'] or 0) for r in rows)))


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('--partner', default='tools.two_agents.partner:Still', help='module:Class')
    a.add_argument('--people', default='320000-320007')
    a.add_argument('--robot', default='still', choices=('still', 'today', 'both'), help='still: the robot holds the sleeve and does not move; today: the scripted robot of card 312, exact view')
    a.add_argument('--workers', type=int, default=2)
    a.add_argument('--out')
    a.add_argument('--summarize')
    a = a.parse_args()
    if a.summarize:
        return summarize(a.summarize)
    lo, hi = map(int, a.people.split('-'))
    load(a.partner)
    t, robots = time.time(), ('still', 'today') if a.robot == 'both' else (a.robot,)
    with open(a.out, 'x', newline='') as f, mp.Pool(a.workers, maxtasksperchild=4) as pool:
        w = csv.writer(f)
        w.writerow(FIELDS)
        for rows in pool.imap_unordered(scene, [(p, a.partner, robots) for p in range(lo, hi + 1)]):
            w.writerows(rows)
            f.flush()
    print('%.0f s, speed limits %s degrees/s' % (time.time() - t, (10 * SPEED).astype(int).tolist()))
    summarize(a.out)


if __name__ == '__main__':
    main()
