"""The same eyes, not changed, for a second task: feeding with a spoon (card 364).

The arm's motion is the gym's own feeding script, which pushes the spoon to the mouth it is told (``script``). ``told``
stops 2 cm in front of the lips and moves at half the speed. ``sight`` is the same with the mouth that the eyes of the
drinking robot find, ``average`` with an average person's mouth.

``MUJOCO_GL=egl python tools/sight/feed.py --ways told,sight,average --first 810000 --n 100 --out <folder>``
"""
import argparse
import json
import os
import subprocess
import time

os.environ.setdefault('MUJOCO_GL', 'egl')
os.environ.setdefault('OMP_NUM_THREADS', '1')

import mujoco
import numpy as np

from scipy.spatial.transform import Rotation


class ToMouth:
    """The gym's feeding script (``FeedingTeacher``, the same numbers), but it goes to ``source()``, not to the true mouth.
    Written out here because ``tools/rl_teachers.py`` loads the whole training code."""
    FOOD = np.array([0.001, 0.006, 0.017])               # m: the food above the spoon's tip

    def __init__(self, env, source, out=0.02, speed=0.4):
        self.env, self.source, self.site, self.out, self.speed = env, source, env.tool_tip_site, out, speed
        self.level = self.turned()
        self.pos, self.rot = np.zeros((3, env.sim.model.nv)), np.zeros((3, env.sim.model.nv))

    def turned(self):
        return Rotation.from_matrix(self.env.sim.data.site_xmat[self.site].reshape(3, 3).copy())

    def goal(self):
        mouth, out, up = self.source()
        return mouth + self.out * out

    def action(self):
        env, d = self.env, self.env.sim.data
        most = lambda v, n: v * min(1.0, n / max(np.linalg.norm(v), 1e-9))
        go = 2.5 * (self.goal() - self.FOOD - d.site_xpos[self.site])
        turn = (self.level * self.turned().inv()).as_rotvec()
        mujoco.mj_jacSite(env.sim.model, d, self.pos, self.rot, self.site)
        J = np.vstack([self.pos[:, env.robot_dofadr], 0.24 * self.rot[:, env.robot_dofadr]])
        dq = J.T @ np.linalg.solve(J @ J.T + 0.004 * np.eye(6), np.r_[most(go, 0.09), 0.24 * most(turn, 0.4)])
        return np.clip(most(dq / (env.ACTION_REPEAT * env.ACTION_SCALE * env.action_scale()), self.speed), -1, 1).astype(np.float32)


class SpoonBySight:
    def __init__(self, env):
        from tools.sight.eyes import Eyes
        self.env, self.eyes, self.ready, self.errors = env, Eyes(env, env.sim_seed, watch_cup=False), False, []
        self.script = ToMouth(env, self.eyes.finder.face)

    def action(self):
        if not self.ready:
            self.ready = self.eyes.find_head(6)
            return np.zeros(self.env.action_robot_len, dtype=np.float32)
        f = self.eyes.finder
        if self.env.iteration % 2 == 0:
            tip = self.env.sim.data.site_xpos[self.env.tool_tip_site]
            self.eyes.look(learn=np.linalg.norm(tip - f.mouth()) > 0.15)
        self.errors.append(np.linalg.norm(f.mouth() - self.env.target_pos))
        return self.script.action()


def one(job):
    way, people, seed = job
    from assistive_mujoco.envs.feeding_envs import FeedingJacoEnv
    from tools.drinking.episode import Watch
    from tools.drinking.way import face
    from tools.sight.person import gym_heads, turning, with_faces
    from tools.sight.robot import AVERAGE_MOUTH
    env = {'still': with_faces, 'turning': turning, 'gym-heads': gym_heads}[people](FeedingJacoEnv)()
    env.EPISODE_STEPS = 300
    env.reset(seed=seed)
    env.sim_seed = seed
    watch = Watch(env)
    if way == 'sight':
        controller = SpoonBySight(env)
    elif way == 'script':
        controller = ToMouth(env, lambda: face(env), out=0.0, speed=0.85)
    else:
        controller = ToMouth(env, (lambda: face(env)) if way == 'told' else (lambda: (np.array(AVERAGE_MOUTH), np.array([0, -1.0, 0]), np.array([0, 0, 1.0]))))
    for _ in range(env.EPISODE_STEPS):
        if env.step(controller.action())[3]:
            break
    force = np.array(watch.cup) + np.array(watch.robot)
    eaten = int(env.task_success)
    row = dict(way=way, people=people, seed=seed, gender=env.gender, impairment=env.impairment, eaten=eaten,
               success=int(eaten >= env.PARTICLE_COUNT * env.config('task_success_threshold')), force_peak=round(float(force.max()), 2),
               mouth_mm=round(1000 * float(np.median(controller.errors)), 1) if way == 'sight' and controller.errors else '')
    row['good'] = int(row['success'] and row['force_peak'] <= 10)
    if way == 'sight':
        controller.eyes.close()
    env.close()
    return row


if __name__ == '__main__':
    import csv
    from concurrent.futures import ProcessPoolExecutor
    p = argparse.ArgumentParser()
    p.add_argument('--ways', default='told,sight,average'); p.add_argument('--people', default='still')
    p.add_argument('--first', type=int, required=True); p.add_argument('--n', type=int, required=True)
    p.add_argument('--out', required=True); p.add_argument('--workers', type=int, default=4)
    a = p.parse_args()
    os.makedirs(a.out, exist_ok=True)
    with ProcessPoolExecutor(a.workers) as pool:
        for way in a.ways.split(','):
            t = time.time()
            rows = list(pool.map(one, [(way, a.people, s) for s in range(a.first, a.first + a.n)]))
            name = os.path.join(a.out, 'feeding-%s-%s' % (a.people, way))
            with open(name + '.csv', 'w', newline='') as f:
                w = csv.DictWriter(f, list(rows[0]), lineterminator='\n')
                w.writeheader()
                w.writerows(rows)
            with open(name + '.json', 'w') as f:
                json.dump(dict(way=way, people=a.people, first=a.first, n=a.n, mujoco=mujoco.__version__, minutes=round((time.time() - t) / 60, 1),
                               commit=subprocess.run(['git', 'rev-parse', 'HEAD'], capture_output=True, text=True).stdout.strip()), f, indent=1)
            q = lambda k: sum(r[k] for r in rows)
            print('feeding %s %-8s ate %d, never over 10 N %d, both %d of %d | pieces %d of %d | %.1f min' % (
                a.people, way, q('success'), sum(r['force_peak'] <= 10 for r in rows), q('good'), a.n, q('eaten'), 8 * a.n, (time.time() - t) / 60), flush=True)
