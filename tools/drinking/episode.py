"""One drinking episode with everything written down (card 360).

``run(env, seed, controller)`` resets the env, lets ``controller(env)`` give an action per control step and
returns one row: the gym's own success, where every drop went, and the force on the person at every physics
step (the gym itself reads the force ten times a second and reports a quarter of it).
"""
import importlib

import mujoco
import numpy as np


def make_env(robot, **kwargs):
    module = importlib.import_module('assistive_mujoco.envs.drinking_envs')
    return getattr(module, 'Drinking%sEnv' % robot)(**kwargs)


# person 1, cup 2, robot 3, wheelchair 4: which contacts are read (person with cup or robot, those with the wheelchair)
PAIRS = np.zeros((5, 5), dtype=bool)
PAIRS[1, 2] = PAIRS[1, 3] = PAIRS[2, 4] = PAIRS[3, 4] = True


class Watch:
    """The true normal force of cup and robot on the person after every physics step."""

    def __init__(self, env):
        self.env, self.d, self.m = env, env.sim.data, env.sim.model
        kind = np.zeros(self.m.ngeom, dtype=np.int8)
        kind[list(env.human_geoms)] = 1
        kind[list(env.tool_geoms)] = 2
        kind[list(env.robot_geoms)] = 3
        kind[list(env.furniture_geoms)] = 4
        self.kind, self.buffer = kind, np.zeros(6)
        self.cup, self.robot, self.chair = [], [], []
        env.sim.on_substep = self

    def __call__(self):
        n = self.d.ncon
        cup = robot = chair = 0.0
        if n:
            pair = np.sort(self.kind[self.d.contact.geom[:n]], axis=1)
            for i in np.nonzero(PAIRS[pair[:, 0], pair[:, 1]])[0]:
                if self.d.contact.efc_address[i] < 0:
                    continue
                mujoco.mj_contactForce(self.m, self.d, int(i), self.buffer)
                if pair[i, 1] == 4:
                    chair += self.buffer[0]
                elif pair[i, 1] == 2:
                    cup += self.buffer[0]
                else:
                    robot += self.buffer[0]
        self.cup.append(cup)
        self.robot.append(robot)
        self.chair.append(chair)


def run(env, seed, make_controller, steps=None, options=None, on_step=None):
    env.reset(seed=seed, options=options)
    env.sim_seed = seed
    watch = Watch(env)
    controller = make_controller(env)
    drunk_at, speeds, hits = [], [], [0]
    before = env.task_success
    total = env.PARTICLE_COUNT
    events = env.particle_events

    def noted():
        reward, speed, hit = events()
        speeds.extend(speed)
        hits[0] -= hit
        return reward, speed, hit

    env.particle_events = noted
    try:
        for k in range(steps or env.EPISODE_STEPS):
            _, _, _, truncated, _ = env.step(controller())
            if env.task_success > before:
                drunk_at.extend([k] * int(env.task_success - before))
                before = env.task_success
            if on_step is not None:
                on_step(env, k)
            if truncated:
                break
    finally:
        env.sim.on_substep = None
        del env.particle_events
    drunk = int(env.task_success)
    env.sim.kinematics()
    held = env.in_tool(env.particles.positions())
    left = int(sum(held[i] for i in env.particles_in_play))
    head = np.degrees(env.human_draws['head_angles'])
    cup, robot = np.array(watch.cup), np.array(watch.robot)
    both = cup + robot
    return dict(
        seed=seed, gender=env.gender, impairment=env.impairment,
        head_x=round(head[0], 1), head_y=round(head[1], 1), head_z=round(head[2], 1),
        success=int(drunk >= total * env.config('task_success_threshold')),
        drunk=drunk, in_cup=left, lost=total - drunk - left, on_person=int(hits[0]),
        cup_peak=round(float(cup.max()), 2), robot_peak=round(float(robot.max()), 2),
        force_peak=round(float(both.max()), 2), force_p99=round(float(np.percentile(both, 99)), 2),
        over10=round(float((both > 10).sum()) * env.TIME_STEP, 2),
        first=drunk_at[0] if drunk_at else -1, last=drunk_at[-1] if drunk_at else -1,
        speed=round(float(np.mean(speeds)), 3) if speeds else -1.0,
        gulp=most_within(drunk_at, 20), chair_peak=round(float(max(watch.chair)), 2),
        **(controller.report() if hasattr(controller, 'report') else {}))


def most_within(times, window):
    """The most drops that reach the mouth within ``window`` control steps in a row (20 steps are 2 s)."""
    t = np.sort(np.asarray(times))
    return int(max((np.searchsorted(t, a + window) - i for i, a in enumerate(t)), default=0))


def in_parallel(work, jobs, out=None, workers=4):
    """``work(job)`` -> row for every job on ``workers`` processes; writes the rows to ``out``."""
    import csv
    from concurrent.futures import ProcessPoolExecutor
    with ProcessPoolExecutor(workers) as pool:
        rows = list(pool.map(work, jobs, chunksize=1))
    if out:
        with open(out, 'w', newline='') as f:
            w = csv.DictWriter(f, rows[0].keys(), lineterminator='\n')
            w.writeheader()
            w.writerows(rows)
    return rows
