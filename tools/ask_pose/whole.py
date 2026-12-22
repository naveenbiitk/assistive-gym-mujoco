"""The whole robot (card 304): asks for the arm only when it looks low, is told a wrong arm position, never looks at the sleeve.

    python -m tools.ask_pose.whole --people 304000-304079 --out dev.csv --workers 12
    python -m tools.ask_pose.whole --summarize dev.csv
"""
import argparse
import csv
import multiprocessing as mp
import os
import time

os.environ.setdefault('OMP_NUM_THREADS', '1')

import numpy as np

from tools.ask_pose.ask import GOAL, PLAN, Arm, Clock, person
from tools.dressing_path.run import LIMITS, sign_test
from tools.dressing_path.teacher import PATHS, PathTeacher, up_the_arm

BELOW, WAIT, WRONG, READ = 30.0, 60, 0.02, 5.0       # ask below this arm height; steps to wait at most; m the told arm is off; degrees (sd) the arm height is read wrong
KIND = ('55-110', '18-50', 1)                       # elbow, arm, as in the test of card 276
HOW = {'%s, %s' % (n, a): (p, BELOW if a == 'asks' else 0.0) for a in ('never asks', 'asks') for n, p in (('old path', 'adaptive up far'), ('new path', 'ML up fit'), ('blind path', 'blind 0.75'))}
TRY = {'%s, below %d' % (p, b): (p, float(b)) for p, b in (('blind 0.6', 30), ('blind 0.65', 30), ('blind 0.7', 30), ('blind 0.75', 30), ('blind 0.75', 35), ('ML up fit', 35))}      # practice: how far to pull, whom to ask
# card 307: the raised arm sinks again by so many degrees until the end of the script (inf: all the way back); the told arm also wanders by so many cm (sd in each direction, about 1 s long)
REAL = {'arm stays': ('blind 0.75', BELOW), 'sinks 10': ('blind 0.75', BELOW, 10.0), 'sinks 20': ('blind 0.75', BELOW, 20.0), 'sinks back': ('blind 0.75', BELOW, np.inf),
        'wanders 1 cm': ('blind 0.75', BELOW, 0.0, 1.0), 'wanders 2 cm': ('blind 0.75', BELOW, 0.0, 2.0), 'never asks': ('blind 0.75', 0.0), 'never asks, wanders 2 cm': ('blind 0.75', 0.0, 0.0, 2.0)}
# the same, with the told arm averaged over so many seconds
MEAN = {'%s, mean over %g s' % (n, t): ('blind 0.75', BELOW, sink, w, t) for t in (1.0, 3.0, 6.0) for n, sink, w in (('constant error', 0.0, 0.0), ('wanders 2 cm', 0.0, 2.0))}
MEAN['sinks back, wanders 2 cm, mean over 3 s'] = ('blind 0.75', BELOW, np.inf, 2.0, 3.0)
# how the robot sees the sleeve: cm off (one direction per person), cm wandering (sd in each direction, about 1 s long), steps between two looks, what it uses sight for
_S = lambda **k: ('ML up fit', BELOW, 0.0, 0.0, 0.0, dict(k))                                          # noqa: E731
SIGHT = {'perfect sight': ('ML up fit', BELOW), 'seen by geometry': _S(), 'sight 2 cm off': _S(off=2), 'sight 4 cm off': _S(off=4), 'sight wanders 1 cm': _S(wander=1), 'sight wanders 2 cm': _S(wander=2),
         'looks once a second': _S(every=10), '2 cm off, wanders 1 cm, twice a second': _S(off=2, wander=1, every=5), 'sight only to stop': _S(use='stop'), 'sight only to correct': _S(use='correct'), 'no sight': ('blind 0.75', BELOW)}
# other sleeves, one property changed at a time (assistive_mujoco/envs/agents/sleeve.py has the usual one)
SLEEVES = {'usual': {}, 'narrow': dict(BASE_RADIUS=0.0935, CUFF_RADIUS=0.06375), 'wide': dict(BASE_RADIUS=0.1265, CUFF_RADIUS=0.08625), 'long': dict(LENGTH=0.33),
           'slippery': dict(FRICTION=0.195), 'rough': dict(FRICTION=0.585), 'stiff': dict(BEND_STIFFNESS=1.5), 'heavy': dict(AREA_DENSITY=2 * 0.16 / 1.099)}
FIELDS = ('person', 'robot', 'elbow', 'raised', 'size', 'how', 'dressed', 'peak_n', 'limit_n', 'steps', 'asked', 'waited', 'raised_real', 'raised_read', 'raised_end', 'up_max', 'up_end', 'gender', 'impairment', 'error')

# a camera: 2 cm off, wanders by 1 cm, looks twice a second. known: how the sleeve hangs at the start is known from the grip, so the first look shows how far off the camera is; avg: s to average over
_C = lambda **k: _S(every=5, **{**dict(off=2, wander=1), **k})                                    # noqa: E731
CAMERA = {'camera': _C(), 'camera, known grip': _C(known=True), 'camera, known grip, mean over 1 s': _C(known=True, avg=1.0), 'camera, known grip, mean over 3 s': _C(known=True, avg=3.0),
          'bad camera (4, 2 cm), known grip, mean over 3 s': _C(off=4, wander=2, known=True, avg=3.0)}

# everything imperfect at once: the told arm is 2 cm off and wanders by 1 cm, a raised arm sinks all the way back; the new robots average the arm over 6 s
_K = dict(off=2, wander=1, every=5, known=True, avg=3.0)
_N = lambda path, sight=None: (path, BELOW, np.inf, 1.0, 6.0, sight)                              # noqa: E731
LIFE = {'old robot': ('adaptive up far', 0.0, 0.0, 1.0), 'old robot, averages': ('adaptive up far', 0.0, 0.0, 1.0, 6.0), 'asks, no sight': _N('blind 0.75'), 'asks, perfect sight': _N('ML up fit'),
        'asks, camera, stop 0.65': _N('ML up fit', _K), 'asks, camera, stop 0.7': _N('ML up fit 0.7', _K), 'asks, camera, stop 0.75': _N('ML up fit 0.75', _K)}

NEW, OLD, SILENT = 'realistic robot', 'old robot, averages', 'realistic robot, never asks'
REALISTIC = {**{k: LIFE[k] for k in ('old robot', OLD, 'asks, no sight', 'asks, perfect sight')}, NEW: LIFE['asks, camera, stop 0.7'], SILENT: ('ML up fit 0.7', 0.0, 0.0, 1.0, 6.0, _K)}      # the test of REALISTIC_PLAN.md

# the sleeve's middle starts so many cm beyond the fingertips (1.5 before): with a longer sleeve the opening else starts far over the hand (card 308)
START = {NEW: REALISTIC[NEW], **{'%s, starts %g cm out' % (NEW, c): ('ML up fit 0.7, starts %g cm out' % c, *REALISTIC[NEW][1:]) for c in (4.5, 7, 10)}}
JOINTS = {h + ', joints apart': (*REALISTIC[h], *(None,) * (6 - len(REALISTIC[h])), True) for h in (OLD, NEW, 'asks, no sight')}      # card 312


class Eyes(Clock):
    """The environment with the sleeve as the robot sees it. How far the sleeve is up the arm comes from the seen middle of the sleeve and the told arm."""
    def __init__(self, env, p, off=0.0, wander=0.0, every=1, use='both', known=False, avg=0.0):
        super().__init__(env)
        self.r, self.sd, self.every, self.use, self.n, self.seen, self.told = np.random.default_rng([p, 310]), 0.01 * wander, every, use, 0, None, None
        v = self.r.normal(size=3)
        self.known, self.avg, self.bias, self.hangs, self.looks = known, avg, None, None, 0
        self.off, self.w = 0.01 * off * v / np.linalg.norm(v), self.r.normal(size=3)

    def look(self):
        """Once per step, before the script acts. Between two looks the sleeve is taken to move with the gripper."""
        gripper = self.env.sim.data.site_xpos[self.env.ee_site]
        if self.n % self.every == 0:
            wrong = self.off + self.sd * self.w
            if self.bias is None:
                self.bias = wrong if self.known else np.zeros(3)
            hangs = np.concatenate(self.env.sleeve.triangle_points()).mean(axis=0) + wrong - self.bias - gripper
            share = max(1 / (self.looks + 1), 0.1 * self.every / self.avg) if self.avg else 1.0
            self.hangs, self.looks = hangs if self.hangs is None else self.hangs + share * (hangs - self.hangs), self.looks + 1
        self.seen = gripper + self.hangs
        keep = np.exp(-0.1)
        self.n, self.w = self.n + 1, keep * self.w + np.sqrt(1 - keep ** 2) * self.r.normal(size=3)

    @property
    def sleeve(self):
        return self

    def triangle_points(self):
        return self.seen[None], self.seen[None]

    @property
    def sleeve_state(self):
        d = self.env.sim.data
        elbow, shoulder = (d.xpos[i] + w for i, w in zip((self.env.elbow_id, self.env.shoulder_id), np.broadcast_to(self.told.wrong, (3, 3))[[1, 0]])) if self.told.mean is None else (self.told.mean[1], self.told.mean[0])
        length = np.linalg.norm(shoulder - elbow)
        along = float((self.seen - elbow) @ (shoulder - elbow) / length)
        aside = np.linalg.norm(self.seen - elbow - along * (shoulder - elbow) / length)
        on = 0 < along and aside < 0.1 and self.use != 'correct'
        return dict(self.env.sleeve_state, upperarm_in_sleeve=on, distance_along_upperarm=along, upperarm_length=length)


def run(env, p, limit, path, below, sink=0.0, wander=0.0, mean=0.0, sight=None, joints=False):
    env.reset(seed=p)
    u, r = env.unwrapped, np.random.default_rng([p, 304])
    u.EPISODE_STEPS = PLAN + WAIT + 2
    off, v = r.normal(0, READ), r.normal(size=3)               # the same errors for every way
    see, arm, script = Clock(u), Arm(u), PathTeacher(Clock(u), **PATHS[path])
    r3 = np.random.default_rng([p, 312])
    if joints:                                                 # shoulder, elbow and wrist each with an error of their own (card 312)
        v = r3.normal(size=(3, 3))
    script.env, script.wrong = see, WRONG * v / np.linalg.norm(v, axis=-1, keepdims=True)
    if sight is not None:
        see = script.env = Eyes(u, p, **sight)
        see.told = script
        if see.use == 'stop':
            script.feedback = 0.0
    script.smooth = mean
    shift, r2, keep = script.wrong, np.random.default_rng([p, 307]), np.exp(-0.1)
    w = r3.normal(size=(3, 3)) if joints else r2.normal(size=3)
    raised, waited, peak, top = arm.angle(), 0, 0.0, 0.0
    asked = waiting = raised + off < below
    if asked:
        arm.ask(GOAL)
    by = arm.by
    n = 0
    while see.iteration < PLAN:
        if sink:
            arm.by = max(0.0, by - min(sink, by) * see.iteration / PLAN)
        if wander:
            script.wrong, w = shift + 0.01 * wander * w, keep * w + np.sqrt(1 - keep ** 2) * (r3 if joints else r2).normal(size=w.shape)
        arm.step()
        if sight is not None:
            see.look()
        _, _, term, trunc, info = u.step(np.clip(script.action(), -1, 1))
        assert not (term or trunc)
        n, peak, top = n + 1, max(peak, float(info['total_force_on_human_newtons'])), max(top, up_the_arm(u.sleeve_state))
        if waiting:                                            # the script's clock stands still until the arm looks up, or the time is over
            waited += 1
            waiting = waited < WAIT and arm.angle() + off <= GOAL - 5
        else:
            see.iteration += 1
    return [int(info['task_success']), round(peak, 3), limit, n, int(asked), waited, round(raised, 1), round(raised + off, 1), round(arm.angle(), 1), round(top, 3), round(up_the_arm(u.sleeve_state), 3), u.gender, u.impairment]


def scene(job):
    p, how, sleeve = job
    import assistive_mujoco  # noqa: F401
    from assistive_mujoco.envs.agents.sleeve import Sleeve
    from tools.generalization import variants
    usual = {k: getattr(Sleeve, k) for k in SLEEVES[sleeve]}
    for k, v in SLEEVES[sleeve].items():
        assert k in Sleeve.__dict__
        setattr(Sleeve, k, v)
    robot, size, elbow, raised = person(p, *KIND)
    name, out = 'Dressing' + robot, []
    cls = variants.variant_class('assistive_mujoco/%s-v0' % name, size, size, {'j_left_elbow': -np.radians(elbow - 90), 'j_left_shoulder_x': -np.radians(raised - 45)})
    env = type('%s_%s' % (cls.__name__, sleeve), (cls,), {})()         # its own class: compiled models are kept per class, a changed sleeve would be ignored
    for w in how:
        row = [p, robot, round(elbow, 1), round(raised, 1), round(size, 3), w if sleeve == 'usual' else '%s | %s' % (w, sleeve)]
        try:
            out.append(row + run(env, p, LIMITS[name], *{**HOW, **TRY, **REAL, **MEAN, **SIGHT, **CAMERA, **LIFE, **REALISTIC, **START, **JOINTS}[w]) + [''])
        except Exception as x:
            out.append(row + [0, '', LIMITS[name]] + [''] * 10 + ['%s: %s' % (type(x).__name__, str(x)[:70])])
    env.close()
    for k, v in usual.items():
        setattr(Sleeve, k, v)
    return out


gentle = lambda r: not r['error'] and float(r['peak_n']) <= float(r['limit_n'])                 # noqa: E731
RULES = {'up': lambda r: int(gentle(r) and float(r['up_end']) >= 0.6), 'dressed': lambda r: int(gentle(r) and int(r['dressed'])), 'hard': lambda r: int(not r['error'] and not gentle(r))}


def load(path, together=False):
    """rows by way and person; together: a way with different sleeves counts as one way"""
    with open(path) as f:
        rows = list(csv.DictReader(f))
    for r in rows:
        r['way'], _, r['sleeve'] = r['how'].partition(' | ')
        r['how'] = r['way'] if together else r['how']
    W = {}
    for r in rows:
        assert r['person'] not in W.setdefault(r['how'], {})
        W[r['how']][r['person']] = r
    assert len({frozenset(v) for v in W.values()}) == 1
    return W


def compare(W, a, b, rule):
    d = [RULES[rule](W[a][p]) - RULES[rule](W[b][p]) for p in W[a]]
    up, down = d.count(1), d.count(-1)
    x, y = (sum(RULES[rule](r) for r in W[k].values()) for k in (a, b))
    print('  %s: %s %d, %s %d; more %d, fewer %d, p = %.2g' % (rule, a, x, b, y, up, down, sign_test(up, down)))
    return x, y, up, down, sign_test(up, down)


def summarize(path, together=False):
    W = load(path, together)
    print('| How | Sleeve up | Dressed | Over the limit | Median peak N | Asked | low arm, up | other, up |\n|---|' + '---:|' * 7)
    low = {p for p, r in next(iter(W.values())).items() if float(r['raised']) < BELOW}
    for h, v in W.items():
        fine, s = [r for r in v.values() if not r['error']], lambda k, q=None: sum(RULES[k](r) for p, r in v.items() if q is None or p in q)      # noqa: B023
        print('| %s | %d of %d | %d | %d | %.1f | %d | %d of %d | %d of %d |' % (h, s('up'), len(v), s('dressed'), s('hard'), np.median([float(r['peak_n']) for r in fine]), sum(int(r['asked']) for r in fine), s('up', low), len(low), s('up', set(v) - low), len(v) - len(low)))
    print('errors', sum(bool(r['error']) for v in W.values() for r in v.values()), {r['error'] for v in W.values() for r in v.values() if r['error']})
    if set(HOW) <= set(W):
        for b in ('old path, never asks', 'blind path, never asks', 'old path, asks', 'new path, asks'):
            for rule in ('up', 'dressed'):
                compare(W, 'blind path, asks', b, rule)


def marks(path, whole):
    """WHOLE_PLAN.md"""
    W = load(path)
    old = 'old path, never asks'
    more = lambda a, b, rule: (lambda c: c[2] > c[3] and c[4] < 0.01)(compare(W, a, b, rule))       # noqa: E731
    print('mark 1, against the old robot')
    print('  ' + ('pass' if more(whole, old, 'up') else 'MISSED'))
    print('mark 2, against each part alone')
    print('  ' + ('pass' if all([more(whole, b, 'up') for b in ('blind path, never asks', 'old path, asks')]) else 'MISSED'))
    print('mark 3, fewer people over the limit')
    print('  ' + ('pass' if more(old, whole, 'hard') else 'MISSED'))
    print('no marks')
    for b in W:
        for rule in ('up', 'dressed', 'hard'):
            if b != whole:
                compare(W, whole, b, rule)
    for k in ('robot', 'gender', 'impairment'):
        v = sorted({r[k] for r in W[old].values()})
        print(k, {x: tuple('%d' % sum(RULES['up'](W[h][p]) for p in W[h] if W[old][p][k] == x) for h in (old, whole)) + (sum(r[k] == x for r in W[old].values()),) for x in v})


def realistic_marks(path):
    """REALISTIC_PLAN.md"""
    W = load(path)
    more = lambda a, b, rule: (lambda c: c[2] > c[3] and c[4] < 0.01)(compare(W, a, b, rule))       # noqa: E731
    for n, text, a, b, rule in ((1, 'the goal, against the old robot that averages', NEW, OLD, 'up'), (2, 'fewer people over the limit than with it', OLD, NEW, 'hard'), (3, 'the goal, against the same robot that never asks', NEW, SILENT, 'up')):
        print('mark %d, %s' % (n, text))
        print('  ' + ('pass' if more(a, b, rule) else 'MISSED'))
    print('no marks')
    for b in W:
        for rule in ('up', 'dressed', 'hard'):
            if b != NEW:
                compare(W, NEW, b, rule)
    for k in ('robot', 'gender', 'impairment'):
        print(k, {x: tuple(sum(RULES['up'](W[h][p]) for p in W[h] if W[OLD][p][k] == x) for h in (OLD, NEW)) + (sum(r[k] == x for r in W[OLD].values()),) for x in sorted({r[k] for r in W[OLD].values()})})


def sleeves_marks(path):
    """SLEEVES_PLAN.md"""
    W, old, new = load(path, together=True), OLD + ', joints apart', NEW + ', joints apart'
    more = lambda a, b, rule: (lambda c: c[2] > c[3] and c[4] < 0.01)(compare(W, a, b, rule))       # noqa: E731
    print('mark 1, the goal, against the old robot that averages')
    print('  ' + ('pass' if more(new, old, 'up') else 'MISSED'))
    print('mark 2, fewer people over the limit than with it')
    print('  ' + ('pass' if more(old, new, 'hard') else 'MISSED'))
    by = lambda k: {x: (sum(r[k] == x for r in W[old].values()), *(sum(RULES['up'](r) for r in W[h].values() if r[k] == x) for h in W)) for x in sorted({r[k] for r in W[old].values()})}       # noqa: E731
    print('mark 3, the goal, more people than with the old robot with each of the eight sleeves')
    for x, (n, *c) in by('sleeve').items():
        print('  %-9s of %d: ' % (x or 'usual', n) + ', '.join('%s %d' % z for z in zip(W, c)))
    i, j = list(W).index(old), list(W).index(new)
    print('  ' + ('pass' if len(by('sleeve')) == 8 and all(c[1 + j] > c[1 + i] for c in by('sleeve').values()) else 'MISSED'))
    print('no marks')
    for b in W:
        for rule in ('up', 'dressed', 'hard'):
            if b != new:
                compare(W, new, b, rule)
    for k in ('robot', 'gender', 'impairment'):
        print(k, list(W), by(k))


def main():
    a = argparse.ArgumentParser()
    a.add_argument('--people')
    a.add_argument('--how', default=';'.join(HOW), help='names of HOW, TRY or REAL, or "try" or "real" for all of one')
    a.add_argument('--sleeves', default='usual', help='names of SLEEVES, "all", or "each": one sleeve per person, in turn')
    a.add_argument('--workers', type=int, default=1)
    a.add_argument('--out')
    a.add_argument('--summarize')
    a.add_argument('--marks', help='with --summarize: the way that WHOLE_PLAN.md tests')
    a = a.parse_args()
    if a.marks == 'sleeves':
        summarize(a.summarize, True)
        return sleeves_marks(a.summarize)
    if a.marks == 'realistic':
        summarize(a.summarize)
        return realistic_marks(a.summarize)
    if a.marks:
        summarize(a.summarize)
        return marks(a.summarize, a.marks)
    if a.summarize:
        return summarize(a.summarize)
    lo, _, hi = a.people.partition('-')
    jobs, t = [(p, list({'try': TRY, 'real': REAL, 'mean': MEAN, 'sight': SIGHT, 'camera': CAMERA, 'life': LIFE, 'realistic': REALISTIC, 'start': START, 'joints': JOINTS}.get(a.how, a.how.split(';'))), z) for p in range(int(lo), int(hi or lo) + 1) for z in (SLEEVES if a.sleeves == 'all' else [list(SLEEVES)[p // 5 % len(SLEEVES)]] if a.sleeves == 'each' else a.sleeves.split(','))], time.time()
    with open(a.out, 'x', newline='') as f, mp.Pool(a.workers, maxtasksperchild=8) as pool:
        w = csv.writer(f)
        w.writerow(FIELDS)
        for rows in pool.imap_unordered(scene, jobs):
            w.writerows(rows)
            f.flush()
    print('%d people, %.0f s' % (len(jobs), time.time() - t))
    summarize(a.out, a.sleeves == 'each')


if __name__ == '__main__':
    main()
