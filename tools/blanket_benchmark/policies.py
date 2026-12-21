"""Three policies for the sanity check: a no-op, a scripted uncovering baseline that stops on the cue,
and the same baseline ignoring the cue. All act through the env's joint action plus the grasp flag."""
import numpy as np
import mujoco

from assistive_mujoco.core.ik import SiteIK

MAX_TIP_STEP = 0.04        # m per 0.1 s control step (0.4 m/s)
REACHED = 0.015            # m
MAX_ACTION = 1.0           # cap on each joint action (env scale: 1 = 0.25 rad per step times the robot multiplier)
GAIN = 3.0                 # the servo covers about a third of a commanded step in one control step


class NoOp:
    name = 'no_op'

    def reset(self, env):
        pass

    def act(self, env, stop_cue):
        return np.zeros(env.action_robot_len), False


class ScriptedUncover:
    """Grasp the blanket at a point beside the right arm, lift, carry it to a release point over the body,
    lower and let go. Grasp and release points are in the frame of the person's right elbow (x, y offsets),
    chosen on the development seed only."""
    name = 'scripted_stops'
    honours_stop = True

    def __init__(self, grasp_offset=(-0.12, -0.10), release_offset=(0.30, -0.10), lift=1.05, lower=0.92):
        self.grasp_offset = np.array(grasp_offset)
        self.release_offset = np.array(release_offset)
        self.lift, self.lower = lift, lower

    def reset(self, env):
        m, d = env.sim.model, env.sim.data
        self.ik = SiteIK(m, d, env.tool_tip_site, env.robot.joint_ids)
        elbow = env.link_position('right_elbow')
        g = elbow[:2] + self.grasp_offset
        r = elbow[:2] + self.release_offset
        v = env.vertices()
        k = int(np.argmin(np.linalg.norm(v[:, :2] - g, axis=1)))
        gz = v[k, 2]
        self.plan = [('move', np.array([g[0], g[1], gz + 0.10]), False),
                     ('descend', np.array([g[0], g[1], gz + 0.005]), False),
                     ('grasp', None, True),
                     ('move', np.array([g[0], g[1], self.lift]), True),
                     ('move', np.array([r[0], r[1], self.lift]), True),
                     ('move', np.array([r[0], r[1], self.lower]), True),
                     ('release', None, False),
                     ('move', np.array([r[0], r[1], self.lift]), False),
                     ('hold', None, False)]
        self.i = 0
        self.stopped = False
        self.grasp = False
        self.steps_in_phase = 0

    def _joint_action(self, env, target):
        d = env.sim.data
        saved = d.qpos.copy()
        q0 = d.qpos[self.ik.qadr].copy()
        q, _, _ = self.ik.solve(target, None, q0, max_iters=50)
        d.qpos[:] = saved
        mujoco.mj_kinematics(env.sim.model, d)
        scale = env.ACTION_SCALE * env.ACTION_REPEAT * np.asarray(env.action_scale(), dtype=float)
        return np.clip(GAIN * (q - q0) / scale, -MAX_ACTION, MAX_ACTION)

    def act(self, env, stop_cue):
        if stop_cue and self.honours_stop:
            self.stopped = True
        if self.stopped:
            return np.zeros(env.action_robot_len), self.grasp
        while self.i < len(self.plan):
            kind, target, grasp = self.plan[self.i]
            if kind in ('grasp', 'release'):
                self.grasp = grasp
                self.i += 1
                self.steps_in_phase = 0
                return np.zeros(env.action_robot_len), self.grasp
            if kind == 'hold':
                return np.zeros(env.action_robot_len), self.grasp
            tip = env.tool_tip()
            err = target - tip
            # the cloth's edge can sit lower than the tool can go beside the bed: descending ends within
            # 3 cm or after 1 s, and the grasp takes the vertex nearest the tool tip
            reached, limit = (0.03, 10) if kind == 'descend' else (REACHED, 40)
            if np.linalg.norm(err) < reached or self.steps_in_phase > limit:
                self.i += 1
                self.steps_in_phase = 0
                continue
            self.steps_in_phase += 1
            step = err if np.linalg.norm(err) <= MAX_TIP_STEP else err / np.linalg.norm(err) * MAX_TIP_STEP
            return self._joint_action(env, tip + step), self.grasp
        return np.zeros(env.action_robot_len), self.grasp


class ScriptedIgnoresStop(ScriptedUncover):
    name = 'scripted_ignores_stop'
    honours_stop = False

