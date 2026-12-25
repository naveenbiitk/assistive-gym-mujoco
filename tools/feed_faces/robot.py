"""A real arm in place of the ideal hand (card 374).

The arm holds the spoon and follows the same bite (``bite.py``) with the gym's own actions and motors. Before it moves it
looks for a posture whose whole way to the mouth is free: the way is worked out backwards, from the spoon in the mouth to
the start, and the arm starts in the posture that this gives, with the spoon at the gym's starting place but level.
"""
import importlib

import mujoco
import numpy as np
from scipy.spatial import ConvexHull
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
        ARM = None                                                # another arm than SpoonArm (card 410)

        def place_task_objects(self, draws):
            super().place_task_objects(draws)
            mujoco.mj_kinematics(self.sim.model, self.sim.data)
            m = self.sim.model
            m.geom_rgba[m.body_mocapid[m.geom_bodyid] == self.target_mocap, 3] = 0.0          # the gym's green ball in the mouth
            self.arm = (self.ARM or SpoonArm)(self)
            face = self.look(self)
            if face is not None:
                self.arm.start(face)
    return Env


def told_before(env, off=np.zeros(3)):
    """The true face, mouth still closed, as :class:`Bite` wants it; wrong by ``off`` (m, in the head's axes)."""
    d = env.sim.data
    mujoco.mj_kinematics(env.sim.model, d)
    R, p, m = d.xmat[env.head_id].reshape(3, 3), d.xpos[env.head_id], env.face.mouth + off
    return dict(mouth=p + R @ m, out=-R[:, 1], up=R[:, 2], middle=p + R @ (m - [0, 0, EXPECTED / 2]))


class SpoonArm:
    SEEDS, CLEAR, ENOUGH = 40, 0.05, 0.025
    SKIN = 0.008                                                  # m: how far the skin may be from the nearest measured point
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
        self.points = None                                        # by sight: the person as points, and the links' hulls

    def sees(self, tree, cloud):
        """From now on the person is not the true one, but what a camera has measured."""
        m = self.env.sim.model
        self.around = np.array(sorted(self.env.furniture_geoms), dtype=int)
        self.reach_sum = m.geom_rbound[self.own][:, None] + m.geom_rbound[self.around][None]
        self.points = tree, cloud, hulls(m, self.own)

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
        if self.points is not None:
            tree, cloud, planes = self.points
            for g, side in zip(self.own, planes):
                near = tree.query_ball_point(d.geom_xpos[g], m.geom_rbound[g] + self.CLEAR + self.SKIN)
                if near:
                    x = (cloud[near] - d.geom_xpos[g]) @ d.geom_xmat[g].reshape(3, 3)
                    least = min(least, float((x @ side[:, :3].T + side[:, 3]).max(1).min()) - self.SKIN)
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

    def joints(self, e, J):
        """How far every joint turns: towards the goal, and with what is left over towards the planned posture."""
        A = J @ J.T + 1e-4 * np.eye(6)
        dq = J.T @ np.linalg.solve(A, e)
        if self.plan is not None:
            q = self.env.robot_joint_angles()
            end = self.plan[2][0 if self.bite.state in ('in', 'rests') else 1]
            dq += (np.eye(len(q)) - J.T @ np.linalg.solve(A, J)) @ np.clip(0.1 * (end - q), -0.03, 0.03)
        return dq

    def action(self):
        env = self.env
        self.bite.held_back = self.stretched()
        goal, speed, R, *_ = steer(self.bite, self.path, env.sim.data.time, env.control_dt, self.spoon()[0], self.env.BITE.follow * self.bent())
        e, J = self.error(env.sim.data, goal, R)
        dq = self.joints(e, J)
        a = dq / self.per_action
        return (a / max(1.0, np.abs(a).max())).astype(np.float32)


def wrong(seed, mm):
    """An error of this size in a direction drawn for this person, always the same during the bite."""
    v = np.random.default_rng([374, 1, seed]).normal(size=3)
    return 0.001 * mm * v / np.linalg.norm(v)


def hulls(m, geoms):
    """Every link as the planes of its convex hull."""
    out = []
    for g in geoms:
        if m.geom_type[g] != mujoco.mjtGeom.mjGEOM_MESH:
            raise ValueError('only mesh links are handled')
        k = m.geom_dataid[g]
        v = m.mesh_vert[m.mesh_vertadr[k]:m.mesh_vertadr[k] + m.mesh_vertnum[k]]
        out.append(np.unique(ConvexHull(v).equations.round(5), axis=0))
    return out


def with_robot(robot, seed, way, spoon=None, on_step=None, seconds=30.0, person=None, knows='told', off=0.0):
    """``knows``: 'told' the true mouth (wrong by ``off`` mm), or by 'sight'."""
    from tools.feed_faces.episode import Force, score
    env = env_class(robot, spoon)()
    env.WAY, env.BITE = person or {}, way
    eyes, off = [], wrong(seed, off)
    if knows == 'sight':
        from tools.feed_faces.sight import Look

        def look(env):
            eyes.append(Look(env, seed))
            face = eyes[0].before()
            if face is not None:
                env.arm.sees(eyes[0].tree, eyes[0].cloud)
            return face
        env.look = look
    else:
        env.look = lambda env: told_before(env, off)
    env.reset(seed=seed)
    d = env.sim.data
    force = Force(env.sim, env.human_geoms, env.tool_geoms, set(env.robot_geoms) - set(env.tool_geoms))
    env.sim.on_substep = force
    arm, start = env.arm, d.time
    at_start = int((np.linalg.norm(env.particles.positions() - arm.spoon()[0], axis=1) < 0.045).sum())
    arm.begin(eyes[0].see if eyes else told(env.sim, env.face, env.eater, off))
    deepest = -1.0
    still = np.zeros(env.action_robot_len, dtype=np.float32)
    for _ in range(int(seconds / env.control_dt)):
        env.step(still if eyes and eyes[0].failed else arm.action())           # not sure of the face: nothing moves
        s = env.eater.local(spoon_front(env)) - env.face.mouth
        deepest = max(deepest, s[1] if abs(s[0]) < 0.03 and -0.06 < s[2] < 0.03 else -1)
        if on_step:
            on_step(env, arm)
        if arm.bite.state == 'done' and d.time - arm.bite.since > 1.0:
            break
    row = dict(who=robot, seed=seed, gender=env.gender, impairment=env.impairment)
    env.sim.kinematics()
    score(row, env.sim, env.eater, env.near, force, env.particles.positions(), arm.spoon()[0], deepest, s[1])
    row.update(ended=arm.bite.state, seconds=round(d.time - start, 1), when=str(force.when), log=str(arm.bite.log + env.eater.log),
               food_at_start=at_start, room_mm=None if arm.plan is None else round(1000 * arm.plan[1]), yaw=None if arm.plan is None else arm.plan[3])
    if eyes:
        row.update(eyes[0].report(), unsure=int(eyes[0].failed))
        eyes[0].close()
    env.close()
    return row
