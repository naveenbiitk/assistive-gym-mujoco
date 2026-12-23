"""The two feeding scripts that were here before, on people whose mouth works (card 374).

They are run as they are, for the gym's 20 seconds, told the true mouth, with the gym's spoon held stiffly. Neither ever takes
the spoon out again, because by the gym's rule food is eaten when it is near the mouth. So that they can be judged by the
new rule, the arm then pulls the spoon straight back out.
"""
import importlib

import numpy as np

from tools.feed_faces.bite import Smooth, Way
from tools.feed_faces.person import spoon_front, with_mouths
from tools.feed_faces.robot import SpoonArm
from tools.feed_faces.spoons import with_spoon


class AsTheGymCounts:
    """The env as these scripts know it: food near the mouth point is eaten."""

    def __init__(self, env):
        self._env = env

    def __getattr__(self, name):
        return int(self._env.near.sum()) if name == 'task_success' else getattr(self._env, name)


def with_script(who, seed, way=None, on_step=None, person=None, spoon=None, **_):
    from tools.feed_faces.episode import Force, score
    robot, which = who.split('-')                                           # 'Jaco-gym' or 'Jaco-pr31'
    base = getattr(importlib.import_module('assistive_mujoco.envs.feeding_envs'), 'Feeding%sEnv' % robot)
    env = with_mouths(with_spoon(base, spoon))()
    env.WAY = person or {}
    env.reset(seed=seed)
    d = env.sim.data
    force = Force(env.sim, env.human_geoms, env.tool_geoms, set(env.robot_geoms) - set(env.tool_geoms))
    env.sim.on_substep = force
    if which == 'pr31':
        from tools.feeding_ladder.controller import LADDER2, Controller
        act = Controller(AsTheGymCounts(env), LADDER2).action
    else:
        from tools.drinking.way import face
        from tools.sight.feed import ToMouth
        act = ToMouth(env, lambda: face(env), out=0.0, speed=0.85).action
    deepest, start, arm = -1.0, d.time, None
    for k in range(300):
        if k == 200:                                                        # now out again, straight
            near = env.near.copy()
            arm = SpoonArm(env)
            at, R = arm.spoon()
            path, away = Smooth(at, R, 0.5), R[:, 2]
        if arm is None:
            action = act()
        else:
            goal, _, turn = path.step(at + 0.16 * away, R, Way.speed_out, env.control_dt)
            e, J = arm.error(d, goal, turn)
            a = J.T @ np.linalg.solve(J @ J.T + 1e-4 * np.eye(6), e) / arm.per_action
            action = (a / max(1.0, np.abs(a).max())).astype(np.float32)
        env.step(action)
        s = env.eater.local(spoon_front(env)) - env.face.mouth
        deepest = max(deepest, s[1] if abs(s[0]) < 0.03 and -0.06 < s[2] < 0.03 else -1)
        if on_step:
            on_step(env, arm)
    row = dict(who=who, seed=seed, gender=env.gender, impairment=env.impairment)
    env.sim.kinematics()
    score(row, env.sim, env.eater, near, force, env.particles.positions(), SpoonArm(env).spoon()[0], deepest, s[1])
    row.update(ended='', seconds=round(d.time - start, 1), when=str(force.when), log=str(env.eater.log))
    env.close()
    return row
