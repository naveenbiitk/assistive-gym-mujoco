"""How wrong may the robot's knowledge of the person's arm be before dressing fails? (card 265)

The robot is told a wrong shoulder, elbow and wrist; the physics and the score use the true ones. Same people for
every error, for the script (tools/dressing_path, path 'adaptive') and for the learned policy.

    python -m tools.arm_error.run --first 188000 --count 4 --levels dev --out dev.csv [--workers 4]
    python -m tools.arm_error.run --summarize dev.csv
"""
import argparse
import csv
import multiprocessing as mp
import os
import time

os.environ.setdefault('OMP_NUM_THREADS', '1')

import gymnasium as gym
import numpy as np

from tools.dressing_path import run as R
from tools.dressing_path.teacher import PATHS, PathTeacher
from tools.generalization.run_split import DEG, POSTURE

CKPT = os.path.expanduser('~/research/data/dressing-path/student_varied/best.pt')
# factor on PR 27's posture; bent is its 'posture-', moving starts usual and bends as far as bent in seconds 6 to 10 (PR 30)
ELBOWS = {'usual': 0.0, 'bent': -1.0, 'moving': 0.0}
SIZES = {'offset': (1, 2, 4, 6), 'shake': (1, 2, 4, 8), 'delay': (0.1, 0.3, 0.5, 1.0)}      # cm, cm, s
STEP = 0.1                                                    # s, one control step
FIELDS = ('robot', 'elbow', 'seed', 'body', 'who', 'kind', 'size', 'fix', 'success', 'peak_n', 'limit_n', 'wrist_moved_cm', 'error')


class ArmReport(gym.Wrapper):
    """Tells the robot a wrong arm. ``self.arm`` (3 points, world, m) is for the script; the nine arm values of the
    observation are replaced by the same points for the policy. Nothing in the simulator is touched.

    offset: one random direction per episode, the same shift of all three points, exactly ``size`` cm long;
    shake: new Gaussian error for every point and step, ``size`` cm root-mean-square length; delay: the arm as it was
    ``size`` s ago. ``fix`` 'x,y,z' is the margin: the robot aims at an arm that many cm further out from the body (x),
    further back past the elbow (y) and higher (z) than it was told. The seat never turns, so these are the world's axes."""

    def set(self, kind, size, fix, seed):
        self.kind, self.size, self.fix = kind, float(size), fix
        self.rng = np.random.default_rng(seed)                # the same draws for every size, so that people stay paired
        v = self.rng.normal(size=3)
        self.shift = v / np.linalg.norm(v)
        self.past, self.arm = [], None

    def _tell(self, obs):
        b = self.env.unwrapped
        true = np.array([b.sim.data.xpos[i] for i in (b.shoulder_id, b.elbow_id, b.wrist_id)])
        self.past.append(true)
        told = true
        if self.kind == 'offset':
            told = true + 0.01 * self.size * self.shift
        elif self.kind == 'shake':
            told = true + 0.01 * self.size * self.rng.normal(size=(3, 3)) / np.sqrt(3)
        elif self.kind == 'delay':
            told = self.past[max(0, len(self.past) - 1 - int(round(self.size / STEP)))]
        if self.fix:
            told = told + 0.01 * np.array([float(v) for v in self.fix.split(',')])
        self.arm = told
        from assistive_mujoco.envs.dressing import to_frame
        base = b.robot_base_frame()
        obs = np.array(obs)
        obs[-10:-1] = np.concatenate([to_frame(*base, p, None)[0] for p in told])
        return obs

    def reset(self, **kw):
        obs, info = self.env.reset(**kw)
        return self._tell(obs), info

    def step(self, action):
        obs, *rest = self.env.step(action)
        return (self._tell(obs), *rest)


class Script(PathTeacher):
    def __init__(self, env, report, **kw):
        super().__init__(env, **kw)
        self.report = report

    def arm(self):
        return [p.copy() for p in self.report.arm]


def person(robot, elbow, seed):
    """Size 0.92 to 1.08, shoulder and elbow turned by up to 3 degrees each, another body for every robot and seed; the
    start of the gripper, the sex and the impairment come from the environment's own reset, by seed. The same person for
    all errors and both controllers. (In the pilot a seed's five robots shared the body and the direction of the shift.)"""
    rng = np.random.default_rng([seed, list(ELBOWS).index(elbow), R.ROBOTS.index(robot)])
    size = round(float(rng.uniform(0.92, 1.08)), 3)
    turn = {j: ELBOWS[elbow] * v for j, v in POSTURE.items()}
    s, e = (round(float(x), 2) for x in rng.uniform(-3, 3, 2))
    turn['j_left_shoulder_x'] += s * DEG
    turn['j_left_elbow'] += e * DEG
    return (size, size, turn), '%g/%g/%g' % (size, s, e)


def make(robot, elbow, args):
    from assistive_mujoco.train_sb3 import register_envs
    from tools.generalization import motion, variants
    from tools.rl_wrappers import HistoryObsWrapper
    register_envs('assistive_mujoco')
    name = 'assistive_mujoco/Dressing%s-v0' % robot
    if elbow == 'moving':                                     # motion.py knows registered tasks only, so register this body
        cls = variants.variant_class(name, *args)
        setattr(variants, cls.__name__, cls)
        name = cls.__name__ + '-v0'
        gym.register(name, entry_point='%s:%s' % (variants.__name__, cls.__name__), max_episode_steps=200)
        return HistoryObsWrapper(ArmReport(motion.make(name, 'move-')))
    return HistoryObsWrapper(ArmReport(variants.make(name, *args)))


def episode(env, robot, seed, who, kind, size, fix, ckpt=CKPT):
    """env is HistoryObsWrapper(ArmReport(task))."""
    from tools import distill_dagger as dd
    rep = env.env
    rep.set(kind, size, fix, [seed, 265, R.ROBOTS.index(robot)])
    obs, _ = env.reset(seed=seed)
    if who == 'policy':
        net = dd._policy(ckpt)
        act = lambda: net.act('Dressing' + robot, obs)                                        # noqa: E731
    else:
        t = Script(env.unwrapped, rep, **PATHS['adaptive'], **({'feedback': 0.0} if who == 'script, sleeve not seen' else {}))
        act = lambda: np.clip(t.action(), -1, 1)                                              # noqa: E731
    peak = 0.0
    while True:
        obs, _, term, trunc, info = env.step(act())
        peak = max(peak, float(info['total_force_on_human_newtons']))
        if term or trunc:
            break
    moved = 100 * float(max(np.linalg.norm(p[2] - rep.past[0][2]) for p in rep.past))
    return int(info['task_success']), round(peak, 3), round(moved, 1)


def scene(job):
    """One person with one robot, all levels; one model build."""
    robot, elbow, seed, levels = job
    from assistive_mujoco.envs import env as port
    port._MODEL_CACHE.clear()
    args, name = person(robot, elbow, seed)
    rows, env, dead = [], None, ''
    for who, kind, size, fix in levels:
        got, err = (0, '', ''), dead
        if not dead:
            try:
                env = env or make(robot, elbow, args)
                got = episode(env, robot, seed, who, kind, size, fix)
            except Exception as e:
                err = '%s: %s' % (type(e).__name__, str(e)[:90])
                env = None
                if 'pose' in err.lower():                    # no start pose: the same for every level
                    dead = err
        rows.append((robot, elbow, seed, name, who, kind, size, fix, got[0], got[1], R.limit(robot), got[2], err))
    return rows


BOTH = ('script', 'policy')
SHORT = [('delay', s) for s in SIZES['delay'][:-1]]
LEVELS = {
    'dev': [(w, 'none', 0, '') for w in BOTH + ('script, sleeve not seen',)]
           + [(w, k, s, '') for k in SIZES for s in SIZES[k] for w in BOTH],
    # margins outwards and backwards, the two directions that did less harm in the first sweep; same people
    'fix': [(w, k, s, m) for m in ('1,1,0', '2,2,0', '2,0,0') for k, s in (('offset', 2), ('none', 0)) for w in BOTH],
    'test': [(w, *v) for v in (('none', 0, ''), ('offset', 2, ''), ('offset', 2, '2,2,0')) for w in BOTH],        # PLAN.md
    # CURVE_PLAN.md: every size on new people, the margin also with the exact arm; shaking without the margin
    'curve': [(w, 'offset' if s else 'none', s, m) for s in (0, 1, 2, 3, 4, 6) for w, m in (('script', ''), ('script', '2,2,0'), ('policy', ''))]
             + [(w, 'shake', s, '') for s in (1, 2, 4) for w in BOTH],
}


def pick(levels, elbow):
    """Shaking and shifts on the still arms, delay and lag on the moving one; on a still arm only the longest delay (all
    four sizes in the pilot: no effect)."""
    if elbow == 'moving':
        return [v for v in levels if v[1] in ('none', 'delay')]
    return [v for v in levels if v[1:3] not in SHORT]


def check():
    """With exact readings the runner must give the published numbers of tools/dressing_path (person of seed 186000)."""
    ref = {}
    for name in ('test.csv', 'student_test.csv'):
        with open(os.path.join(os.path.dirname(R.__file__), 'results', name)) as f:
            ref.update({(r['robot'], r['cond'], r['path'], r['seed']): (int(r['success']), float(r['peak_n']))
                        for r in csv.DictReader(f) if r['seed'] == '186000'})
    for robot in ('Jaco', 'PR2'):
        env = make(robot, 'bent', R.CONDS['posture-'][1:])
        for who, path in (('script', 'adaptive'), ('policy', 'varied')):
            got = episode(env, robot, 186000, who, 'none', 0, '')[:2]
            print(robot, who, got, 'published', ref[robot, 'posture-', path, '186000'])
            assert got == ref[robot, 'posture-', path, '186000']


def main():
    a = argparse.ArgumentParser()
    a.add_argument('--first', type=int)
    a.add_argument('--count', type=int)
    a.add_argument('--levels', default='dev', choices=LEVELS)
    a.add_argument('--elbows', default='usual,bent,moving')
    a.add_argument('--workers', type=int, default=4)
    a.add_argument('--out')
    a.add_argument('--summarize')
    a.add_argument('--check', action='store_true')
    a = a.parse_args()
    if a.check:
        return check()
    if a.summarize:
        from tools.arm_error.report import summarize
        return summarize(a.summarize)
    t = time.time()
    jobs = [(r, e, s, pick(LEVELS[a.levels], e)) for s in range(a.first, a.first + a.count) for e in a.elbows.split(',') for r in R.ROBOTS]
    with open(a.out, 'x', newline='') as f, mp.get_context('spawn').Pool(a.workers, maxtasksperchild=4) as pool:
        w = csv.writer(f)
        w.writerow(FIELDS)
        for i, rows in enumerate(pool.imap_unordered(scene, jobs)):
            w.writerows(rows)
            f.flush()
            print('%d of %d scenes, %.0f s' % (i + 1, len(jobs), time.time() - t), flush=True)


if __name__ == '__main__':
    main()
