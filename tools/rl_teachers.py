"""Geometric demonstration teachers across all six Assistive Gym MuJoCo task families.

Used ONLY during training to collect (obs, action, reward, next_obs, done) demonstration
trajectories for behavioral cloning (BC) and demo-seeded replay buffers. Evaluated RL
policies never invoke these controllers and only receive standard environment observations.
"""
import numpy as np
import mujoco
from scipy.spatial.transform import Rotation

from tools.benchmark_weak_scratch import ScratchController


def _unit(v):
    n = np.linalg.norm(v)
    return v / max(n, 1e-9)


def _limit_norm(v, max_norm):
    n = np.linalg.norm(v)
    return v * min(1.0, max_norm / max(n, 1e-9))


def _damped_ik(jac_pos, jac_rot, pos_err, rot_err, command_scale,
               rot_weight=0.24, damping_sq=0.004, pos_cap=0.09, rot_cap=0.4, act_cap=0.85):
    jac = np.vstack([jac_pos, rot_weight * jac_rot])
    err = np.r_[_limit_norm(pos_err, pos_cap), rot_weight * _limit_norm(rot_err, rot_cap)]
    dq = jac.T @ np.linalg.solve(jac @ jac.T + damping_sq * np.eye(6), err)
    return np.clip(_limit_norm(dq / command_scale, act_cap), -1.0, 1.0)


def _damped_pos_ik(jac_pos, pos_err, command_scale, damping_sq=0.004, pos_cap=0.12, act_cap=0.95):
    dq = jac_pos.T @ np.linalg.solve(jac_pos @ jac_pos.T + damping_sq * np.eye(3), _limit_norm(pos_err, pos_cap))
    return np.clip(_limit_norm(dq / command_scale, act_cap), -1.0, 1.0)


class _MobileStretchHelper:
    """Simple mobile-base + lift/extension/yaw controller for Stretch (5 actions)."""

    def __init__(self, env):
        self.env = env
        self.site = env.tool_tip_site if hasattr(env, 'tool_tip_site') else env.ee_site

    def action_toward(self, goal_pos, yaw_target=None):
        b = self.env
        d = b.sim.data
        pos = d.site_xpos[self.site]
        base_pos, base_quat = b.robot_base_frame()
        rot_base = Rotation.from_quat([base_quat[1], base_quat[2], base_quat[3], base_quat[0]])
        err_world = goal_pos - pos
        err_base = rot_base.inv().apply(err_world)
        # Stretch base frame: +y/forward or wheel heading, lift along z, arm along x/y
        fwd = err_base[0]
        lat = err_base[1]
        dz = err_base[2]
        # Differential wheels drive forward/turn, lift adjusts height, arm_l3 extends
        turn = np.clip(2.0 * lat, -0.6, 0.6)
        drive = np.clip(2.5 * fwd, -0.8, 0.8)
        act = np.zeros(5, dtype=np.float32)
        act[0] = np.clip(drive + turn, -1.0, 1.0)
        act[1] = np.clip(drive - turn, -1.0, 1.0)
        act[2] = np.clip(4.0 * dz, -1.0, 1.0)
        act[3] = np.clip(3.5 * np.hypot(fwd, lat) * np.sign(fwd + 0.01), -1.0, 1.0)
        act[4] = np.clip(yaw_target if yaw_target is not None else -0.5 * lat, -1.0, 1.0)
        return act


class FeedingTeacher:
    """Jacobian spoon-to-mouth teacher for Feeding*."""

    def __init__(self, env):
        self.env = env
        self.mobile = bool(env.robot.mobile)
        if self.mobile:
            self.stretch = _MobileStretchHelper(env)
        else:
            self.site = env.tool_tip_site
            self.init_rot = self._rot()
            self.jpos = np.zeros((3, env.sim.model.nv))
            self.jrot = np.zeros_like(self.jpos)
            self.food_offset = np.array([0.001, 0.006, 0.017])

    def _rot(self):
        return Rotation.from_matrix(self.env.sim.data.site_xmat[self.site].reshape(3, 3).copy())

    def action(self):
        b = self.env
        if self.mobile:
            return self.stretch.action_toward(b.target_pos - np.array([0.001, 0.006, 0.017]))
        d = b.sim.data
        pos_err = b.target_pos - self.food_offset - d.site_xpos[self.site]
        rot_err = (self.init_rot * self._rot().inv()).as_rotvec()
        mujoco.mj_jacSite(b.sim.model, d, self.jpos, self.jrot, self.site)
        dofs = b.robot_dofadr
        scale = b.ACTION_REPEAT * b.ACTION_SCALE * b.action_scale()
        return _damped_ik(self.jpos[:, dofs], self.jrot[:, dofs], 2.5 * pos_err, rot_err, scale).astype(np.float32)


class DrinkingTeacher:
    """Two-phase reach-then-pour Jacobian teacher for Drinking*."""

    def __init__(self, env):
        self.env = env
        self.mobile = bool(env.robot.mobile)
        if self.mobile:
            self.stretch = _MobileStretchHelper(env)
        else:
            self.site = env.tool_tip_site
            self.init_rot = self._rot()
            self.jpos = np.zeros((3, env.sim.model.nv))
            self.jrot = np.zeros_like(self.jpos)
        self.pouring = False

    def _rot(self):
        return Rotation.from_matrix(self.env.sim.data.site_xmat[self.site].reshape(3, 3).copy())

    def action(self):
        b = self.env
        cup_pos, _, cup_top, cup_bottom = b.cup_frame()
        if self.mobile:
            goal = b.target_pos + np.array([0.0, 0.0, 0.01])
            dist = np.linalg.norm(goal - cup_top)
            return self.stretch.action_toward(goal, yaw_target=0.8 if dist < 0.08 else 0.0)
        d = b.sim.data
        mouth = b.target_pos
        to_mouth_xy = mouth - cup_pos
        to_mouth_xy[2] = 0.0
        dir_xy = _unit(to_mouth_xy)
        # Keep cup upright slightly in front of mouth until close, then pour directly into mouth
        approach_goal = mouth - 0.03 * dir_xy + np.array([0.0, 0.0, 0.025])
        dist = float(np.linalg.norm(approach_goal - cup_top))
        if dist < 0.06 or b.iteration >= 70:
            self.pouring = True
        if not self.pouring:
            pos_err = approach_goal - cup_top
            rot_err = (self.init_rot * self._rot().inv()).as_rotvec()
            rot_w = 0.24
        else:
            pour_goal = mouth - 0.005 * dir_xy + np.array([0.0, 0.0, 0.026])
            pos_err = pour_goal - cup_top
            cur_up = _unit(cup_top - cup_bottom)
            pour_frac = float(np.clip((b.iteration - 55) / 50.0, 0.45, 1.0))
            # Tilt past horizontal slightly above mouth so gravity pours water into mouth sphere
            desired_up = _unit((0.15 - 0.65 * pour_frac) * np.array([0.0, 0.0, 1.0]) + dir_xy)
            rot_err = np.cross(cur_up, desired_up) * 3.0
            rot_w = 0.60
        mujoco.mj_jacSite(b.sim.model, d, self.jpos, self.jrot, self.site)
        dofs = b.robot_dofadr
        scale = b.ACTION_REPEAT * b.ACTION_SCALE * b.action_scale()
        return _damped_ik(self.jpos[:, dofs], self.jrot[:, dofs], 2.5 * pos_err, rot_err, scale,
                          rot_weight=rot_w, rot_cap=0.85, act_cap=0.90).astype(np.float32)


class BedBathingTeacher:
    """Arm-sweeping Jacobian teacher for BedBathing* that avoids stalling on blocked points."""

    def __init__(self, env):
        self.env = env
        self.mobile = bool(env.robot.mobile)
        if self.mobile:
            self.stretch = _MobileStretchHelper(env)
        else:
            self.site = env.tool_tip_site
            self.init_rot = self._rot()
            self.jpos = np.zeros((3, env.sim.model.nv))
            self.jrot = np.zeros_like(self.jpos)
        self.last_wiped = 0
        self.stall_steps = 0
        self.sweep_idx = 0

    def _rot(self):
        return Rotation.from_matrix(self.env.sim.data.site_xmat[self.site].reshape(3, 3).copy())

    def action(self):
        b = self.env
        if b.task_success >= b.total_target_count * b.config('task_success_threshold'):
            return np.zeros(b.action_robot_len, dtype=np.float32)
        if b.task_success > self.last_wiped:
            self.last_wiped = b.task_success
            self.stall_steps = 0
        else:
            self.stall_steps += 1
        d = b.sim.data
        pos = d.site_xpos[b.tool_tip_site]
        # Sweep along upperarm + forearm top surface, biasing toward remaining points
        shoulder = b.link_position('right_shoulder')
        elbow = b.link_position('right_elbow')
        wrist = b.link_position('right_wrist')
        # Parametric sweep from wrist -> elbow -> shoulder and back (faster 80-step cycle)
        u = 0.5 * (1.0 - np.cos(2.0 * np.pi * b.iteration / 80.0))
        if u < 0.5:
            s = u * 2.0
            arm_pt = wrist + (elbow - wrist) * s
        else:
            s = (u - 0.5) * 2.0
            arm_pt = elbow + (shoulder - elbow) * s
        rem_pts = b.target_positions()[b.target_remaining]
        if len(rem_pts) > 0:
            # Nearest remaining point to the sweeping arm point
            dists = np.linalg.norm(rem_pts - arm_pt, axis=1)
            target = rem_pts[int(np.argmin(dists))]
        else:
            target = arm_pt
        # Small circular scrubbing motion + gentle lift if stalled
        wiggle = np.array([0.022 * np.sin(0.6 * b.iteration), 0.022 * np.cos(0.6 * b.iteration),
                           0.05 if (self.stall_steps % 16 >= 11) else -0.006])
        goal = target + wiggle
        if self.mobile:
            return self.stretch.action_toward(goal)
        pos_err = goal - pos
        rot_err = (self.init_rot * self._rot().inv()).as_rotvec()
        mujoco.mj_jacSite(b.sim.model, d, self.jpos, self.jrot, self.site)
        dofs = b.robot_dofadr
        scale = b.ACTION_REPEAT * b.ACTION_SCALE * b.action_scale()
        return _damped_ik(self.jpos[:, dofs], self.jrot[:, dofs], 3.0 * pos_err, rot_err, scale,
                          rot_weight=0.15, act_cap=0.95).astype(np.float32)


class DressingTeacher:
    """Phase-interpolated sleeve-pulling Jacobian teacher for Dressing*."""

    def __init__(self, env, lead=0.015, feedback=0.35):
        self.env = env
        self.lead = lead
        self.feedback = feedback
        self.mobile = bool(env.robot.mobile)
        if self.mobile:
            self.stretch = _MobileStretchHelper(env)
        else:
            self.jpos = np.zeros((3, env.sim.model.nv))
            self.jrot = np.zeros_like(self.jpos)
        self.offset = None

    def action(self):
        b = self.env
        if b.task_success >= b.config('task_success_threshold'):
            return np.zeros(b.action_robot_len, dtype=np.float32)
        d = b.sim.data
        shoulder = d.xpos[b.shoulder_id].copy()
        elbow = d.xpos[b.elbow_id].copy()
        wrist = d.xpos[b.wrist_id].copy()
        center = np.concatenate(b.sleeve.triangle_points()).mean(axis=0)
        ee = d.site_xpos[b.ee_site].copy()
        if self.offset is None:
            self.offset = ee - center
        from assistive_mujoco.envs.human_params import human_params
        hand_end = wrist + 2.0 * human_params(b.gender).hand_radius * _unit(wrist - elbow)
        phase = float(np.interp(b.iteration, [0, 60, 110, 167, 200], [0, 0, 1, 2, 2]))
        hand = hand_end + self.lead * _unit(wrist - elbow)
        if phase <= 1.0:
            target = hand + (elbow - hand) * phase
        else:
            target = elbow + (shoulder - elbow) * (phase - 1.0) * 0.9
        goal = target + self.offset
        if self.mobile:
            return self.stretch.action_toward(goal)
        err = goal - ee + self.feedback * _limit_norm((ee - center) - self.offset, 0.05)
        mujoco.mj_jacSite(b.sim.model, d, self.jpos, self.jrot, b.ee_site)
        dofs = b.robot_dofadr
        scale = b.ACTION_REPEAT * b.ACTION_SCALE * b.action_scale()
        return _damped_pos_ik(self.jpos[:, dofs], 2.5 * err, scale).astype(np.float32)


class _ScratchParams:
    standoff = False
    adapt = True
    event = False
    joint = False
    circle = True
    press = -0.024
    force = 3.5
    approach = 40
    rot = 0.0
    k = 3.0
    period = 18
    amp = 0.022


class ScratchItchTeacher:
    """Wrapper around PR #10's ScratchController (with Stretch fallback)."""

    def __init__(self, env):
        self.env = env
        self.mobile = bool(env.robot.mobile)
        if self.mobile:
            self.stretch = _MobileStretchHelper(env)
        else:
            self.ctrl = ScratchController(env, _ScratchParams())

    def action(self):
        b = self.env
        if self.mobile:
            d = b.sim.data
            frame = d.xmat[b.limb].reshape(3, 3)
            normal = _unit(frame @ np.array([*b.target_on_arm[:2], 0.0]))
            tangent = frame[:, 2]
            goal = b.target_pos + 0.015 * normal + 0.025 * np.sin(2 * np.pi * b.iteration / 16.0) * tangent
            return self.stretch.action_toward(goal)
        return np.asarray(self.ctrl.action(), dtype=np.float32)


class ArmManipulationTeacher:
    """Three-stage scoop-under-and-lift Jacobian teacher for ArmManipulation*."""

    def __init__(self, env):
        self.env = env
        self.jpos = np.zeros((3, env.sim.model.nv))
        self.jrot = np.zeros_like(self.jpos)
        self.stage = 0

    def action(self):
        b = self.env
        d = b.sim.data
        m = b.sim.model
        elbow = b.link_position('right_elbow')
        wrist = b.link_position('right_wrist')
        stomach = b.link_position('stomach')
        waist = b.link_position('waist')
        right_pos = d.site_xpos[b.tool.tip_site]
        left_pos = d.site_xpos[b.tool_left.tip_site]

        if b.single_arm:
            # Stage 0: approach just outside & below forearm midpoint; Stage 1: tuck under; Stage 2: lift to torso
            mid_arm = 0.55 * elbow + 0.45 * wrist
            pre_pos = mid_arm + np.array([-0.08, -0.06, -0.05])
            under_pos = mid_arm + np.array([0.0, 0.0, -0.035])
            lift_pos = 0.5 * (stomach + waist) + np.array([0.0, 0.0, 0.16])
            if self.stage == 0 and (np.linalg.norm(left_pos - pre_pos) < 0.08 or b.iteration >= 35):
                self.stage = 1
            elif self.stage == 1 and (np.linalg.norm(left_pos - under_pos) < 0.07 or b.iteration >= 80):
                self.stage = 2
            goal = pre_pos if self.stage == 0 else (under_pos if self.stage == 1 else lift_pos)
            # Back off upward press slightly if human contact force spikes
            if self.stage == 2 and b.total_force_on_human > 25.0:
                goal = left_pos + np.array([-0.03, 0.0, 0.04])
            mujoco.mj_jacSite(m, d, self.jpos, self.jrot, b.tool.tip_site)
            scale = b.ACTION_REPEAT * b.ACTION_SCALE * b.action_scale()[7:]
            act_arm = _damped_pos_ik(self.jpos[:, b.robot_dofadr], 2.5 * (goal - left_pos), scale)
            return np.concatenate([np.zeros(7, dtype=np.float32), act_arm]).astype(np.float32)

        # Dual-arm (PR2, Baxter): first 7 dofs = right arm (wrist -> waist), next 7 = left arm (elbow -> stomach)
        if self.stage == 0 and (
            (np.linalg.norm(right_pos - wrist) < 0.09 and np.linalg.norm(left_pos - elbow) < 0.09)
            or b.iteration >= 70
        ):
            self.stage = 2
        goal_r = (waist + np.array([0.0, 0.0, 0.14])) if self.stage == 2 else (wrist + np.array([0.0, 0.0, -0.03]))
        goal_l = (stomach + np.array([0.0, 0.0, 0.14])) if self.stage == 2 else (elbow + np.array([0.0, 0.0, -0.03]))
        scale = b.ACTION_REPEAT * b.ACTION_SCALE * b.action_scale()
        mujoco.mj_jacSite(m, d, self.jpos, self.jrot, b.tool.tip_site)
        act_r = _damped_pos_ik(self.jpos[:, b.robot_dofadr[:7]], 2.5 * (goal_r - right_pos), scale[:7])
        mujoco.mj_jacSite(m, d, self.jpos, self.jrot, b.tool_left.tip_site)
        act_l = _damped_pos_ik(self.jpos[:, b.robot_dofadr[7:]], 2.5 * (goal_l - left_pos), scale[7:])
        return np.concatenate([act_r, act_l]).astype(np.float32)


def make_teacher(base_env):
    """Instantiate the geometric teacher matching `base_env.task_name`."""
    teachers = {
        'feeding': FeedingTeacher,
        'drinking': DrinkingTeacher,
        'bed_bathing': BedBathingTeacher,
        'dressing': DressingTeacher,
        'scratch_itch': ScratchItchTeacher,
        'arm_manipulation': ArmManipulationTeacher,
    }
    cls = teachers.get(base_env.task_name)
    if cls is None:
        raise ValueError(f'No teacher defined for task_name={base_env.task_name!r}')
    return cls(base_env)
