"""Is there room for two agents? The same 24 plans for everybody: only the robot moves otherwise, only the arm moves, or both (card 314, step 1 of PLAN.md).

    python -m tools.two_agents.room --people 305000-305063 --workers 8 --out room.csv
    python -m tools.two_agents.room --summarize room.csv
"""
import argparse
import csv
import multiprocessing as mp
import os
import time

os.environ.setdefault('OMP_NUM_THREADS', '1')

import numpy as np

from tools.ask_pose.ask import GOAL, PLAN, Arm, Clock, person
from tools.ask_pose.whole import BELOW, KIND, SLEEVES, WAIT
from tools.dressing_path.run import LIMITS, sign_test
from tools.dressing_path.teacher import PATHS, PathTeacher, up_the_arm

JOINTS = ('j_left_shoulder_x', 'j_left_shoulder_y', 'j_left_elbow')      # lift (minus is up), swing, elbow (plus is straighter)
MOST, SPEED = np.array([30.0, 15.0, 35.0]), np.array([2.0, 2.0, 3.0])    # degrees from the start pose; degrees in a step of 0.1 s
KNOTS = (0, 40, 85, 130, 200)                                            # the plan's clock: start, hand in, on the forearm, round the elbow, end
WAYS = ('robot', 'arm', 'both')
FIELDS = ('person', 'robot', 'elbow', 'raised', 'size', 'sleeve', 'way', 'plan', 'dressed', 'peak_n', 'limit_n', 'up_end', 'asked', 'moved_deg', 'really_deg', 'blocked_deg', 'stopped', 'raised_end', 'gender', 'impairment', 'error')


def plans():
    """24 arm plans and 24 robot plans, degrees and m at KNOTS; number 0 changes nothing."""
    r = np.random.default_rng(314)
    A = lambda lift=(0, 0, 0, 0, 0), swing=(0, 0, 0, 0, 0), elbow=(0, 0, 0, 0, 0): np.array([[-x for x in lift], swing, elbow], dtype=float).T      # noqa: E731
    now, slow, late = (0, 1, 1, 1, 1), (0, 0, 1, 1, 1), (0, 0, 0, 1, 1)
    x = lambda k, t: tuple(k * i for i in t)                               # noqa: E731
    arm = [A(), A(elbow=x(15, now)), A(elbow=x(30, now)), A(elbow=x(15, slow)), A(elbow=x(30, slow)), A(lift=x(10, now)), A(lift=x(10, late)), A(swing=x(10, late)), A(swing=x(-10, late)), A(lift=x(10, late), elbow=x(30, slow))]
    arm += [np.vstack([np.zeros(3), np.clip(r.normal(size=(4, 3)) * (10, 7, 15), -MOST, MOST)]) for _ in range(14)]
    robot = [np.zeros((5, 3))] + [np.clip(r.normal(size=(5, 3)) * 0.025, -0.06, 0.06) for _ in range(23)]
    return arm, robot


def at(knots, clock):
    """A smooth value between the knots."""
    i = min(np.searchsorted(KNOTS, clock, side='right') - 1, len(KNOTS) - 2)
    x = np.clip((clock - KNOTS[i]) / (KNOTS[i + 1] - KNOTS[i]), 0, 1)
    return knots[i] + (knots[i + 1] - knots[i]) * 0.5 * (1 - np.cos(np.pi * x))


class Mover(Arm):
    """The arm raised once if asked, plus the person's own plan: slow, inside the joint ranges, and it stops where the realistic arm limits are."""
    def __init__(self, u):
        super().__init__(u)
        names = u.human.live_joints
        self.own, self.now, self.moved, self.stopped = [names.index(n) for n in JOINTS], np.zeros(3), 0.0, 0
        self.four = [names.index(n) for n in ('j_left_shoulder_x', 'j_left_shoulder_y', 'j_left_shoulder_z', 'j_left_elbow')]
        self.last = self.q.copy()
        self.qadr = u.sim.model.jnt_qposadr[u.human.joint_ids]
        self.real, self.really, self.blocked = u.sim.data.qpos[self.qadr][self.own].copy(), 0.0, 0.0
        self.normal = self.valid(self.q)                       # an arm that already starts outside the limit model is not held by it

    def valid(self, q):
        from assistive_mujoco.envs.agents.human import arm_pose_valid
        return arm_pose_valid(*q[self.four], False)

    def measure(self):
        """How far the arm really moved, tremor included, and how far it is at most from where the person wants it (the wheelchair or the robot can be in the way)."""
        q = self.u.sim.data.qpos[self.qadr][self.own].copy()
        self.really, self.real = self.really + float(np.degrees(np.abs(q - self.real)).sum()), q
        if self.u.impairment != 'tremor':
            self.blocked = max(self.blocked, float(np.degrees(np.abs(q - self.last[self.own])).max()))

    def follow(self, want):
        h, m, q = self.h, self.u.sim.model, self.q.copy()
        if self.n is not None:
            self.n += 1
            q[self.i] -= np.radians(self.by) * 0.5 * (1 - np.cos(np.pi * np.clip((self.n - self.late) / self.move, 0, 1)))
        step = self.now + np.clip(want - self.now, -SPEED, SPEED)
        q[self.own] += np.radians(step)
        R = m.jnt_range[h.joint_ids]
        q = np.where(m.jnt_limited[h.joint_ids].astype(bool), np.clip(q, R[:, 0], R[:, 1]), q)
        if self.normal and not self.valid(q):
            self.stopped += 1
            q = self.last
        else:
            self.now = step
        self.moved += float(np.degrees(np.abs(q - self.last)[self.own]).sum())
        self.last = h.target_angles = q.copy()
        if self.u.impairment != 'tremor':
            self.u.sim.data.ctrl[h.actuators] = q


def run(env, p, limit, arm_plan, robot_plan, path='ML up fit 0.7'):
    env.reset(seed=p)
    u = env.unwrapped
    u.EPISODE_STEPS = PLAN + WAIT + 2
    see, arm = Clock(u), Mover(u)
    script = PathTeacher(see, **PATHS[path])
    asked = waiting = arm.angle() < BELOW
    if asked:
        arm.ask(GOAL)
    waited, peak = 0, 0.0
    while see.iteration < PLAN:
        arm.follow(at(arm_plan, see.iteration))
        script.wrong = at(robot_plan, see.iteration)            # the whole path lies this far away
        _, _, term, trunc, info = u.step(np.clip(script.action(), -1, 1))
        assert not (term or trunc)
        arm.measure()
        peak = max(peak, float(info['total_force_on_human_newtons']))
        if waiting:
            waited += 1
            waiting = waited < WAIT and arm.angle() <= GOAL - 5
        else:
            see.iteration += 1
    return [int(info['task_success']), round(peak, 3), limit, round(up_the_arm(u.sleeve_state), 3), int(asked), round(arm.moved, 1), round(arm.really, 1), round(arm.blocked, 1), arm.stopped, round(arm.angle(), 1), u.gender, u.impairment]


def scene(job):
    p, k, ways = job
    import assistive_mujoco  # noqa: F401
    from assistive_mujoco.envs.agents.sleeve import Sleeve
    from tools.generalization import variants
    sleeve = list(SLEEVES)[p // 5 % len(SLEEVES)]              # as in card 312: five robots, then the next sleeve
    usual = {n: getattr(Sleeve, n) for n in SLEEVES[sleeve]}
    for n, v in SLEEVES[sleeve].items():
        setattr(Sleeve, n, v)
    robot, size, elbow, raised = person(p, *KIND)
    name, out, (arm, path) = 'Dressing' + robot, [], plans()
    cls = variants.variant_class('assistive_mujoco/%s-v0' % name, size, size, {'j_left_elbow': -np.radians(elbow - 90), 'j_left_shoulder_x': -np.radians(raised - 45)})
    env = type('%s_%s' % (cls.__name__, sleeve), (cls,), {})()
    for i in k:
        for w in (ways if i else ('none',)):
            row = [p, robot, round(elbow, 1), round(raised, 1), round(size, 3), sleeve, w, i]
            try:
                out.append(row + run(env, p, LIMITS[name], arm[i if w in ('arm', 'both') else 0], path[i if w in ('robot', 'both') else 0]) + [''])
            except Exception as x:
                out.append(row + [0, '', LIMITS[name]] + [''] * 9 + ['%s: %s' % (type(x).__name__, str(x)[:70])])
    env.close()
    for n, v in usual.items():
        setattr(Sleeve, n, v)
    return out


hard = lambda r: not r['error'] and float(r['peak_n']) > float(r['limit_n'])                       # noqa: E731
goal = lambda r: int(not r['error'] and not hard(r) and float(r['up_end']) >= 0.6)                 # noqa: E731


def summarize(path):
    with open(path) as f:
        rows = list(csv.DictReader(f))
    G = {w: {} for w in WAYS}
    for r in rows:
        for w in (WAYS if r['way'] == 'none' else (r['way'],)):
            G[w].setdefault(int(r['person']), {})[int(r['plan'])] = r
    people = [p for p in G['both'] if all(len(G[w].get(p, {})) == 24 for w in WAYS)]
    n = len(people)
    print('%d rows, %d errors, %d people complete' % (len(rows), sum(bool(r['error']) for r in rows), n))
    if not n:
        return
    M = {w: np.array([[goal(G[w][p][k]) for k in range(24)] for p in people]) for w in WAYS}
    H = {w: np.array([[int(hard(G[w][p][k])) for k in range(24)] for p in people]) for w in WAYS}
    D = {w: np.array([[float(G[w][p][k]['moved_deg'] or 0) for k in range(24)] for p in people]) for w in WAYS}
    base = M['robot'][:, 0]
    pc = lambda a: '%d (%.0f %%)' % (a.sum(), 100 * a.mean())                                      # noqa: E731
    print("plan 0, today's robot: success %s, too hard %s, the person moved %.0f degrees" % (pc(base), pc(H['robot'][:, 0]), D['robot'][:, 0].mean()))
    print('| Who moves otherwise | Carries over to other people | better / worse than plan 0 | too hard | the person moves | all plans that work | best of 4 | best of 24 (flatters) |\n|---|---:|---:|---:|---:|---:|---:|---:|')
    r = np.random.default_rng(1)
    for w in WAYS:
        pick = np.array([int(np.argmax(M[w].sum(axis=0) - M[w][i])) for i in range(n)])            # best for the others; the first one of equals
        i = np.arange(n)
        x = M[w][i, pick]
        four = np.mean([M[w][:, r.choice(24, 4, replace=False)].max(axis=1).mean() for _ in range(400)])
        print('| %s | %s | %d / %d, p = %.2g | %s | %.0f degrees | %.0f %% | %.0f %% | %s |' % (w, pc(x), (x > base).sum(), (x < base).sum(), sign_test(int((x > base).sum()), int((x < base).sum())), pc(H[w][i, pick]), D[w][i, pick].mean(), 100 * M[w].mean(), 100 * four, pc(M[w].max(axis=1))))
    for w in WAYS:
        s = M[w].sum(axis=0)
        print('%s, people per plan:' % w, ' '.join('%d:%d' % (k, s[k]) for k in np.argsort(-s, kind='stable')[:10]), '| too hard', ' '.join('%d:%d' % (k, H[w][:, k].sum()) for k in np.argsort(-s, kind='stable')[:5]))
    moving = [r for r in rows if r['way'] in ('arm', 'both') and r['blocked_deg']]
    print('the arm was held back by more than 10 degrees in %d of %d runs with a moving arm (wheelchair, robot, cloth or weakness)' % (sum(float(r['blocked_deg']) > 10 for r in moving), len(moving)))
    print('stopped by the arm limits in %d of %d runs with a moving arm' % (sum(int(r['stopped'] or 0) > 0 for r in rows if r['way'] in ('arm', 'both')), sum(r['way'] in ('arm', 'both') for r in rows)))


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('--people')
    a.add_argument('--workers', type=int, default=8)
    a.add_argument('--plans', default='0-23')
    a.add_argument('--ways', default=','.join(WAYS))
    a.add_argument('--out')
    a.add_argument('--summarize')
    a = a.parse_args()
    if a.summarize:
        return summarize(a.summarize)
    (lo, hi), (k0, k1), t = map(int, a.people.split('-')), map(int, a.plans.split('-')), time.time()
    k = list(range(k0, k1 + 1))
    jobs = [(p, k[i:i + 4], tuple(a.ways.split(','))) for p in range(lo, hi + 1) for i in range(0, len(k), 4)]
    with open(a.out, 'x', newline='') as f, mp.Pool(a.workers, maxtasksperchild=4) as pool:
        w = csv.writer(f)
        w.writerow(FIELDS)
        for rows in pool.imap_unordered(scene, jobs):
            w.writerows(rows)
            f.flush()
    print('%.0f s' % (time.time() - t))
    summarize(a.out)


if __name__ == '__main__':
    main()
