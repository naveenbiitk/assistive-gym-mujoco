"""Why does feeding fail on faces the gym has not seen? One cause at a time, by the gym's own rule (card 374).

``python -m tools.feed_faces.why --first 1200000 --n 40``
"""
import argparse
import os
import time
from collections import Counter
from concurrent.futures import ProcessPoolExecutor

os.environ.setdefault('MUJOCO_GL', 'egl')
os.environ.setdefault('OMP_NUM_THREADS', '1')

import numpy as np


def one(job):
    way, seed = job
    from assistive_mujoco.envs.feeding_envs import FeedingJacoEnv
    from tools.drinking.episode import Watch
    from tools.drinking.way import face
    from tools.feeding_ladder.controller import LADDER2, Controller
    from tools.sight.feed import ToMouth
    from tools.sight.person import gym_heads, with_faces
    heads, script, point = way.split('/')
    env = (gym_heads if heads == 'gym' else with_faces)(FeedingJacoEnv)()
    if point == 'front':                       # the same faces, the mouth point moved out to the front of the lips
        inside = env.reset

        def reset(**k):
            from tools.sight import faces
            old = faces.Face.__init__

            def init(self, seed):
                old(self, seed)
                z = faces.data()['landmarks']
                self.mouth = (self.vertices[z['upper_lip_front']] + self.vertices[z['lower_lip_front']]) / 2
            faces.Face.__init__ = init
            try:
                return inside(**k)
            finally:
                faces.Face.__init__ = old
        env.reset = reset
    env.EPISODE_STEPS = 300
    env.reset(seed=seed)
    watch = Watch(env)
    c = Controller(env, LADDER2) if script == 'pr31' else ToMouth(env, lambda: face(env), out=0.0, speed=0.85)
    near = 1.0
    for _ in range(env.EPISODE_STEPS):
        if env.step(c.action())[3]:
            break
        near = min(near, float(np.linalg.norm(env.sim.data.site_xpos[env.tool_tip_site] + ToMouth.FOOD - env.target_pos)))
    force = np.array(watch.cup) + np.array(watch.robot)
    return way, seed, int(env.task_success), float(force.max()), near


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--first', type=int, default=1200000); p.add_argument('--n', type=int, default=40)
    p.add_argument('--ways', default='gym/script/in,new/script/in,new/script/front,gym/pr31/in,new/pr31/in,new/pr31/front')
    a = p.parse_args()
    from tools.sight import faces
    z = faces.data()['landmarks']
    deep = []
    for s in range(a.first, a.first + a.n):
        f = faces.Face(s)
        lips = (f.vertices[z['upper_lip_front']] + f.vertices[z['lower_lip_front']]) / 2
        deep.append(1000 * (f.mouth[1] - lips[1]))
    print('mouth point behind the front of the lips, mm: middle %.1f, %.1f to %.1f' % (np.median(deep), min(deep), max(deep)))
    t = time.time()
    with ProcessPoolExecutor(4) as pool:
        rows = list(pool.map(one, [(w, s) for w in a.ways.split(',') for s in range(a.first, a.first + a.n)]))
    for w in a.ways.split(','):
        r = [x for x in rows if x[0] == w]
        print('%-16s ate 6 of 8: %2d of %d | at most 10 N %2d | both %2d | pieces %s | food to mouth point, mm: middle %.0f' % (
            w, sum(x[2] >= 6 for x in r), len(r), sum(x[3] <= 10 for x in r), sum(x[2] >= 6 and x[3] <= 10 for x in r),
            dict(sorted(Counter(x[2] for x in r).items())), 1000 * np.median([x[4] for x in r])))
    print('%.1f min' % ((time.time() - t) / 60))
