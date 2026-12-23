"""A real arm in place of the ideal hand (card 374).

The arm holds the spoon and follows the same bite (``bite.py``) with the gym's own actions and motors. Before it moves it
looks for a posture whose whole way to the mouth is free: the way is worked out backwards, from the spoon in the mouth to
the start, and the arm starts in the posture that this gives, with the spoon at the gym's starting place but level.
"""
import importlib

import mujoco
import numpy as np
from scipy.spatial.transform import Rotation

from tools.feed_faces.bite import Bite, Smooth, steer, told
from tools.feed_faces.person import spoon_front, with_mouths
from tools.feed_faces.spoons import with_spoon

EXPECTED = 0.030                  # m: how far a mouth is expected to open, before it does


def env_class(robot, spoon):
    base = getattr(importlib.import_module('assistive_mujoco.envs.feeding_envs'), 'Feeding%sEnv' % robot)

    class Env(with_mouths(with_spoon(base, spoon))):
        look = staticmethod(told_before)                          # how the arm knows the face before it starts
        BITE = None

        def place_task_objects(self, draws):
            super().place_task_objects(draws)
            self.arm = SpoonArm(self)
            self.arm.start(self.look(self))
    return Env


def told_before(env):
    """The true face, mouth still closed, as :class:`Bite` wants it."""
    d = env.sim.data
    mujoco.mj_kinematics(env.sim.model, d)
    R, p, m = d.xmat[env.head_id].reshape(3, 3), d.xpos[env.head_id], env.face.mouth
    return dict(mouth=p + R @ m, out=-R[:, 1], up=R[:, 2], middle=p + R @ (m - [0, 0, EXPECTED / 2]))


class SpoonArm:
    SEEDS, CLEAR, ENOUGH = 40, 0.05, 0.025
    YAWS = (0, 15, -15, 30, -30)                                  # degrees from the side

    def __init__(self, env):
        self.env, m = env, env.sim.model
        d = env.sim.data
        mujoco.mj_kinematics(m, d)
        self.hand = mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_BODY, env.robot.n(env.robot.tool_body))
        H, site = d.xmat[self.hand].reshape(3, 3), env.tool_tip_site
        self.held = H.T @ (d.site_xpos[site] - d.xpos[self.hand]), H.T @ d.site_xmat[site].reshape(3, 3)
        self.jp, self.jr = np.zeros((3, m.nv)), np.zeros((3, m.nv))
        rate, _ = env.robot_servo_settings()
        self.per_action = (1 - np.exp(-rate * env.control_dt)) * env.ACTION_REPEAT * env.ACTION_SCALE * env.action_scale()
        self.lower, self.upper = env.robot_lower, env.robot_upper
        self.free = ~(np.isfinite(self.lower) & np.isfinite(self.upper)) | (self.upper - self.lower > 7)
        self.own = np.array(sorted(set(env.robot_geoms) - set(env.tool_geoms)), dtype=int)
        self.around = np.array(list(env.furniture_geoms) + [g for g in env.human_geoms if m.geom_contype[g]], dtype=int)
        self.reach_sum = m.geom_rbound[self.own][:, None] + m.geom_rbound[self.around][None]
        self.segment, self.plan = np.zeros(6), None

    # ------------------------------------------------------------------ the arm's posture
    def spoon(self, d=None):
        d = self.env.sim.data if d is None else d
        H = d.xmat[self.hand].reshape(3, 3)
        return d.xpos[self.hand] + H @ self.held[0], H @ self.held[1]

    def bent(self):
        """How far (m) the lips have pushed the bowl up against the holder's hinge: a real one has an angle sensor there."""
        d, (at, R) = self.env.sim.data, self.spoon()
        return float((d.site_xpos[self.env.tool_tip_site] - at) @ R[:, 1])

    def stretched(self):
        """How far (m) the holder is pulled out along the handle."""
        m, d = self.env.sim.model, self.env.sim.data
        j = mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_JOINT, 'tool/holder_along')
        return 0.0 if j < 0 else abs(float(d.qpos[m.jnt_qposadr[j]]))

    def error(self, d, pos, R, W=0.12, near=0.03, turn=0.25):
        env, dofs = self.env, self.env.robot_dofadr
        now, R_now = self.spoon(d)
        mujoco.mj_jac(env.sim.model, d, self.jp, self.jr, now, self.hand)
        limit = lambda v, most: v * min(1.0, most / max(np.linalg.norm(v), 1e-9))
        r = Rotation.from_matrix(R @ R_now.T).as_rotvec()
        return np.r_[limit(pos - now, near), W * limit(r, turn)], np.vstack([self.jp[:, dofs], W * self.jr[:, dofs]])

    def clearance(self, d):
        m = self.env.sim.model
        gap = np.linalg.norm(d.geom_xpos[self.own][:, None] - d.geom_xpos[self.around][None], axis=2) - self.reach_sum
        least = self.CLEAR
        order = np.argwhere(gap < least)
        for i, j in order[np.argsort(gap[tuple(order.T)])]:
            if gap[i, j] < least:
                least = min(least, mujoco.mj_geomDistance(m, d, int(self.own[i]), int(self.around[j]), least, self.segment))
        return least

    def solve(self, d, q, pos, R, steps=60, near=0.05):
        env, m, q = self.env, self.env.sim.model, q.copy()
        for _ in range(steps):
            d.qpos[env.robot_qadr] = q
            mujoco.mj_kinematics(m, d)
            mujoco.mj_comPos(m, d)
            e, J = self.error(d, pos, R, near=near, turn=0.4)
            if np.abs(e).max() < 0.002:
                return q
            q = q + np.clip(J.T @ np.linalg.solve(J @ J.T + 1e-4 * np.eye(6), e), -0.3, 0.3)
            q = np.where(self.free, q, np.clip(q, self.lower + 0.05, self.upper - 0.05))
        return None

    def start(self, face):
        """Find the way backwards from the mouth and put the arm at its beginning."""
        env, m = self.env, self.env.sim.model
        bite = Bite(env.BITE, None, None, env.tool_class)
        d = mujoco.MjData(m)
        d.qpos[:], d.mocap_pos[:], d.mocap_quat[:] = env.sim.data.qpos, env.sim.data.mocap_pos, env.sim.data.mocap_quat
        q0, at0 = env.robot_joint_angles().copy(), self.spoon()[0]
        rng, best = np.random.default_rng(0), None
        for yaw in self.YAWS:
            bite.yaw = yaw
            R, place = bite.places(face)
            ends = [place(bite.w.deep, bite.w.lift), place(-bite.w.stand, bite.w.lift)]
            way = ends + [ends[1] + t * (at0 - ends[1]) for t in (0.25, 0.5, 0.75, 1.0)]
            for k in range(self.SEEDS):
                q = q0 + (rng.uniform(-1, 1, len(q0)) * (0.8 if k < 12 else 2.0) if k else 0.0)
                q = np.where(self.free, q, np.clip(q, self.lower + 0.05, self.upper - 0.05))
                postures, least = [], self.CLEAR
                for i, p in enumerate(way):
                    new = self.solve(d, q, p, R, steps=60 if i == 0 else 25)
                    if new is None or i and np.abs(new - q).max() > 0.8:
                        break
                    q = new
                    least = min(least, self.clearance(d))
                    if least < (0.0 if best is None else best[1]):
                        break
                    postures.append(q)
                if len(postures) < len(way):
                    continue
                turns = 2 * np.pi * np.round((postures[-1] - q0) / (2 * np.pi)) * self.free                  # whole turns do not matter
                postures = [np.array(p) - turns for p in postures]
                if any((p < self.lower + 0.03).any() or (p > self.upper - 0.03).any() for p in postures):
                    continue
                score = least - 0.0004 * abs(yaw)
                if best is None or score > best[0]:
                    best = (score, least, postures, yaw)
                if least >= self.ENOUGH and k >= 4:
                    break
            if best is not None and best[1] >= self.ENOUGH:
                break
        self.plan = best
        if best is not None:
            env.sim.data.qpos[env.robot_qadr] = best[2][-1]
            env.hold_initial_pose()

    # ------------------------------------------------------------------ the bite
    def begin(self, see):
        self.bite = Bite(self.env.BITE, see, self.spoon, self.env.tool_class)
        self.bite.yaw = 0 if self.plan is None else self.plan[3]
        self.path = Smooth(*self.spoon(), self.env.BITE.gentle)

    def action(self):
        env = self.env
        self.bite.held_back = self.stretched()
        goal, speed, R, *_ = steer(self.bite, self.path, env.sim.data.time, env.control_dt, self.spoon()[0], self.env.BITE.follow * self.bent())
        e, J = self.error(env.sim.data, goal, R)
        A = J @ J.T + 1e-4 * np.eye(6)
        dq = J.T @ np.linalg.solve(A, e)
        if self.plan is not None:
            q = env.robot_joint_angles()
            end = self.plan[2][0 if self.bite.state in ('in', 'rests') else 1]
            dq += (np.eye(len(q)) - J.T @ np.linalg.solve(A, J)) @ np.clip(0.1 * (end - q), -0.03, 0.03)
        a = dq / self.per_action
        return (a / max(1.0, np.abs(a).max())).astype(np.float32)


def with_robot(robot, seed, way, spoon=None, on_step=None, seconds=20.0, person=None):
    from tools.feed_faces.episode import Force, score
    env = env_class(robot, spoon)()
    env.WAY, env.BITE = person or {}, way
    env.reset(seed=seed)
    d = env.sim.data
    force = Force(env.sim, env.human_geoms, env.tool_geoms, set(env.robot_geoms) - set(env.tool_geoms))
    env.sim.on_substep = force
    arm, start = env.arm, d.time
    at_start = int((np.linalg.norm(env.particles.positions() - arm.spoon()[0], axis=1) < 0.045).sum())
    arm.begin(told(env.sim, env.face, env.eater))
    deepest = -1.0
    for _ in range(int(seconds / env.control_dt)):
        env.step(arm.action())
        s = env.eater.local(spoon_front(env)) - env.face.mouth
        deepest = max(deepest, s[1] if abs(s[0]) < 0.03 and -0.06 < s[2] < 0.03 else -1)
        if on_step:
            on_step(env, arm)
        if arm.bite.state == 'done' and d.time - arm.bite.since > 1.0:
            break
    row = dict(who=robot, seed=seed, gender=env.gender, impairment=env.impairment)
    env.sim.kinematics()
    score(row, env.sim, env.eater, env.near, force, env.particles.positions(), arm.spoon()[0], deepest)
    row.update(ended=arm.bite.state, seconds=round(d.time - start, 1), when=str(force.when), log=str(arm.bite.log + env.eater.log),
               food_at_start=at_start, room_mm=None if arm.plan is None else round(1000 * arm.plan[1]), yaw=None if arm.plan is None else arm.plan[3])
    env.close()
    return row
