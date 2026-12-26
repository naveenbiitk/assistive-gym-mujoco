"""A real arm's kinematics and the gym's weak motors in place of the ideal hand (card 360).

The arm follows the same way of the cup (:class:`way.Sips`) with the gym's own actions: joint steps from damped
least squares on the pose of the cup. All of it could run on a real arm: it uses the arm's joints, how the cup sits
in the hand, the place of the mouth and the direction of the face, and the weight of the cup.
"""
import importlib

import mujoco
import numpy as np
from scipy.spatial.transform import Rotation

from tools.drinking.cups import RIM_HEIGHT, RIM_RADIUS, SlantedCup
from tools.drinking.way import Sips, cup_pose

HALF_TURN = Rotation.from_rotvec([0, np.pi, 0])
ARMS = ('Jaco', 'Sawyer', 'Panda', 'PR2', 'Baxter')


def env_class(robot, cup='slanted'):
    """The gym's drinking env with this robot. ``cup``: 'round' (the gym's), 'slanted', or 'fingers' (the slanted cup
    held by the Jaco's own fingers, ``grip.py``)."""
    if cup == 'fingers':
        from tools.drinking.grip import GripEnv
        return GripEnv
    base = getattr(importlib.import_module('assistive_mujoco.envs.drinking_envs'), 'Drinking%sEnv' % robot)
    return base if cup == 'round' else type('Drinking%sSlantedCupEnv' % robot, (base,), {'tool_class': SlantedCup})


def turned_for(lip, heading, tilt):
    """How the robot's cup is turned there: on the robots the lip is at the cup's -z."""
    return Rotation.from_quat(cup_pose(lip, heading, tilt)[1], scalar_first=True) * HALF_TURN


class Arm:
    """Actions that make the robot's cup follow the way. The lip is on the cup's -z side, away from where the
    hand would have to pass the face: the hand stays at the person's right and the cup turns about the hand's own
    axis."""
    LAG_PLACE, LAG_TILT = 0.02, 5.0       # the way waits for an arm that is further behind than this (m, degrees)

    def __init__(self, env, ways=Sips, **kw):
        self.env = env
        n = env.sim.model.nv
        self.hand = mujoco.mj_name2id(env.sim.model, mujoco.mjtObj.mjOBJ_BODY, env.robot.n(env.robot.tool_body))
        self.look_at_cup()
        self.held_first = self.held
        self.jp, self.jr = np.zeros((3, n)), np.zeros((3, n))
        pos, R = self.cup()
        self.way = ways(env, pos + RIM_HEIGHT * R[:, 1] - RIM_RADIUS * R[:, 2], -R[:, 2], **kw)
        self.goal = (self.way.lip.copy(), self.way.heading.copy(), 0.0)
        rate, _ = env.robot_servo_settings()
        # what one unit of action moves a joint in one control step
        self.per_action = (1 - np.exp(-rate * env.control_dt)) * env.ACTION_REPEAT * env.ACTION_SCALE * env.action_scale()
        lower, upper = env.robot_lower, env.robot_upper
        self.free = ~(np.isfinite(lower) & np.isfinite(upper)) | (upper - lower > 7)      # turns without end

        m, moving = env.sim.model, set(env.robot_geoms) - set(env.tool_geoms)
        around = list(env.furniture_geoms) + list(env.human_geoms)
        self.own, self.around = np.array(sorted(moving), dtype=int), np.array(around, dtype=int)
        self.reach_sum = m.geom_rbound[self.own][:, None] + m.geom_rbound[self.around][None]
        self.segment = np.zeros(6)
        self.cup_geoms, self.person_geoms = np.zeros(m.ngeom, bool), np.zeros(m.ngeom, bool)
        self.cup_geoms[list(env.tool_geoms)] = self.person_geoms[list(env.human_geoms)] = True
        self.plan = self.look_ahead()

    # ------------------------------------------------------------------ choose the arm's posture before moving
    SEEDS, CLEAR, ENOUGH = 24, 0.05, 0.015
    FAR = 1.3                             # rad: the largest joint move that is not worth looking for a shorter one
    YAWS = (0, 20, -20, 40, -40)          # degrees the cup may come from the side when the straight way is not clear

    def clearance(self, d):
        """The smallest distance (m, at most CLEAR) of the arm's links from the person and the wheelchair."""
        m = self.env.sim.model
        gap = np.linalg.norm(d.geom_xpos[self.own][:, None] - d.geom_xpos[self.around][None], axis=2) - self.reach_sum
        least = self.CLEAR
        order = np.argwhere(gap < least)
        for i, j in order[np.argsort(gap[tuple(order.T)])]:
            if gap[i, j] < least:
                least = min(least, mujoco.mj_geomDistance(m, d, int(self.own[i]), int(self.around[j]), least, self.segment))
        return least

    def solve(self, d, q, lip, turned, steps=60):
        """Joint angles near ``q`` that put the cup there (only on the copy ``d``); None if it does not get there."""
        env, m = self.env, self.env.sim.model
        q = q.copy()
        for _ in range(steps):
            d.qpos[env.robot_qadr] = q
            mujoco.mj_kinematics(m, d)
            mujoco.mj_comPos(m, d)
            e, J = self.error(d, lip, turned)
            if np.abs(e).max() < 0.002:
                return q
            q = q + np.clip(J.T @ np.linalg.solve(J @ J.T + 1e-4 * np.eye(6), e), -0.3, 0.3)
            q = np.where(self.free, q, np.clip(q, env.robot_lower + 0.05, env.robot_upper - 0.05))
        return None

    def unwind(self, q, near):
        """The same posture with whole turns added so that it is closest to ``near`` and inside the joints' limits
        (the Jaco's turning joints stop at +-360 degrees in the gym)."""
        turns = 2 * np.pi * np.arange(-2, 3)[:, None]
        options = q + turns
        cost = np.abs(options - near) + 100.0 * ((options < self.env.robot_lower + 0.1) | (options > self.env.robot_upper - 0.1))
        return np.where(self.free, options[np.argmin(cost, axis=0), np.arange(len(q))], q)

    def look_ahead(self):
        """Try many postures of the arm for the cup at the lips; keep the one whose whole way is clear of person and
        wheelchair and closest to where the arm is. Returns (posture before the lips, posture at the end) or None."""
        env, way = self.env, self.way
        d = mujoco.MjData(env.sim.model)
        d.qpos[:] = env.sim.data.qpos
        d.mocap_pos[:], d.mocap_quat[:] = env.sim.data.mocap_pos, env.sim.data.mocap_quat
        q0, best = env.robot_joint_angles().copy(), None
        for yaw in self.YAWS:
            way.yaw = yaw
            found = self.best_posture(d, q0, [(lip, turned_for(lip, h, t)) for lip, h, t in way.stations()])
            if found is not None and (best is None or found[0] - 0.0002 * abs(yaw) > best[0]):
                best = (found[0] - 0.0002 * abs(yaw),) + found[1:] + (yaw,)
            if best is not None and best[1] >= self.ENOUGH and np.abs(best[2] - q0).max() < self.FAR:
                break
        way.yaw = best[4] if best is not None else 0
        return best

    def best_posture(self, d, q0, places):
        env, rng, best = self.env, np.random.default_rng(0), None
        for k in range(self.SEEDS):
            q = q0.copy()
            if k:
                q += rng.uniform(-1, 1, len(q)) * (0.6 if k < 8 else 1.5)
                q = np.where(self.free, q, np.clip(q, env.robot_lower + 0.05, env.robot_upper - 0.05))
            postures, least = [], self.CLEAR
            for lip, turned in places:
                q = self.solve(d, q, lip, turned)
                if q is None:
                    break
                least = min(least, self.clearance(d))
                postures.append(q)
            if q is None:
                continue
            first = self.unwind(postures[0], q0)
            postures = [p + first - postures[0] for p in postures]
            if (first < env.robot_lower).any() or (first > env.robot_upper).any():
                continue
            for t in np.linspace(0.15, 0.9, 6):                      # the way there, joint by joint
                d.qpos[env.robot_qadr] = q0 + t * (first - q0)
                mujoco.mj_kinematics(env.sim.model, d)
                least = min(least, self.clearance(d))
                R = self.cup(d)[1]
                if np.degrees(np.arccos(np.clip(R[2, 1], -1, 1))) > 80 or R[2, 2] < -0.35:
                    least = min(least, -0.05)                        # that would spill
            swing = max(np.abs(a - b).max() for a, b in zip(postures, postures[1:]))
            move = np.abs(first - q0).max()
            score = min(least, self.ENOUGH) - 0.015 * move - (0.05 if swing > 1.0 else 0.0)
            if best is None or score > best[0]:
                best = (score, least, first, postures[-1])
        return best

    def report(self):
        """How well the hand held the cup, and what the arm planned."""
        turn = Rotation.from_matrix(self.held[1] @ self.held_first[1].T).magnitude()
        gone = float(np.linalg.norm(self.held[0] - self.held_first[0]))
        return dict(slip_mm=round(1000 * gone, 1), slip_deg=round(float(np.degrees(turn)), 1), dropped=int(gone > 0.03),
                    planned_clear=None if self.plan is None else round(float(self.plan[1]), 3), yaw=self.way.yaw)

    def look_at_cup(self):
        """How the cup sits in the hand now (it can shift a little when the fingers hold it)."""
        d, site = self.env.sim.data, self.env.tool_tip_site
        H = d.xmat[self.hand].reshape(3, 3)
        self.held = H.T @ (d.site_xpos[site] - d.xpos[self.hand]), H.T @ d.site_xmat[site].reshape(3, 3)

    def cup(self, d=None):
        """(place, axes) of the cup from the hand's pose and how the cup sits in it."""
        d = self.env.sim.data if d is None else d
        H = d.xmat[self.hand].reshape(3, 3)
        return d.xpos[self.hand] + H @ self.held[0], H @ self.held[1]

    def error(self, d, lip, turned, W=0.12):
        """(what is missing to the wanted pose, its Jacobian) for the pouring lip and the turn of the cup; ``W`` m
        per rad weighs a turn against a shift."""
        env, dofs = self.env, self.env.robot_dofadr
        pos, R = self.cup(d)
        now = pos + RIM_HEIGHT * R[:, 1] - RIM_RADIUS * R[:, 2]
        mujoco.mj_jac(env.sim.model, d, self.jp, self.jr, now, self.hand)
        J = np.vstack([self.jp[:, dofs], W * self.jr[:, dofs]])
        turn = (turned * Rotation.from_matrix(R).inv()).as_rotvec()
        return np.r_[_limit(lip - now, 0.03), W * _limit(turn, 0.25)], J

    def push(self):
        """The person's push on the cup (N, world): what a force sensor in the wrist reads."""
        m, d, total, f = self.env.sim.model, self.env.sim.data, np.zeros(3), np.zeros(6)
        tool, human = self.cup_geoms, self.person_geoms
        for i in range(d.ncon):
            a, b = d.contact.geom[i]
            if (tool[a] and human[b]) or (tool[b] and human[a]):
                mujoco.mj_contactForce(m, d, i, f)
                force = d.contact.frame[i].reshape(3, 3).T @ f[:3]     # on the second geom
                total += force if tool[b] else -force
        return total

    def __call__(self):
        env = self.env
        self.look_at_cup()
        pos, R = self.cup()
        lip = pos + RIM_HEIGHT * R[:, 1] - RIM_RADIUS * R[:, 2]
        tilt = np.degrees(np.arccos(np.clip(R[2, 1], -1, 1)))
        self.way.real_tilt = tilt
        q = env.robot_joint_angles()
        if self.way.stage == 'bring' and self.plan is not None:
            self.way.watch()
            left = self.plan[2] - q
            if np.abs(left).max() > 0.03:
                a = left / self.per_action
                return (a / max(1.0, np.abs(a).max())).astype(np.float32)
            self.way.arrived(lip, -R[:, 2], tilt)
            self.goal = (lip.copy(), self.way.heading.copy(), np.radians(tilt))
        behind = np.linalg.norm(self.goal[0] - lip) > self.LAG_PLACE or abs(np.degrees(self.goal[2]) - tilt) > self.LAG_TILT
        if not behind:
            self.goal = tuple(np.copy(x) for x in self.way.next())
        self.way.feel(self.push())
        e, J = self.error(env.sim.data, self.goal[0], turned_for(*self.goal))
        A = J @ J.T + 1e-4 * np.eye(6)
        dq = J.T @ np.linalg.solve(A, e)
        if self.plan is not None:
            aim = np.clip(self.plan[3] - q, -0.1, 0.1)
            dq += (np.eye(len(q)) - J.T @ np.linalg.solve(A, J)) @ (0.2 * aim)
        a = dq / self.per_action
        return (a / max(1.0, np.abs(a).max())).astype(np.float32)


def _limit(v, most):
    return v * min(1.0, most / max(np.linalg.norm(v), 1e-9))
