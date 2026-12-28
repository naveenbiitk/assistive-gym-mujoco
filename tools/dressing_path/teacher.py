"""The scripted dressing teacher with a path that goes round a bent elbow.

``tools/rl_teachers.DressingTeacher`` pulls the sleeve along two straight lines, hand to elbow and elbow to
shoulder, so it turns the corner exactly at the elbow. The robot-free test (tools/sleeve_bend) showed that this
corner is what fails on a bent arm. This teacher goes past the elbow and higher before it turns. Everything else
(phases, sleeve feedback, inverse kinematics, stop at success) is the original's.
"""
import mujoco
import numpy as np

from assistive_mujoco.envs.human_params import human_params
from tools.rl_teachers import DressingTeacher, _damped_pos_ik, _limit_norm, _unit

PATHS = {
    #              past elbow m, lift m, share of the upper arm, phase schedule (steps for 0, 0, 1, 2, 2)
    'old':        dict(past=0.0, lift=0.0, reach=0.9, steps=(0, 60, 110, 167, 200)),
    'wide':       dict(past=0.16, lift=0.06, reach=0.5, steps=(0, 60, 110, 167, 200)),
    'wide slow':  dict(past=0.16, lift=0.06, reach=0.5, steps=(0, 35, 105, 180, 200)),
    'mid':        dict(past=0.10, lift=0.06, reach=0.7, steps=(0, 60, 110, 167, 200)),
    'mid slow':   dict(past=0.10, lift=0.06, reach=0.7, steps=(0, 35, 105, 180, 200)),
    # 'old' while the elbow is bent 90 degrees or less (the usual posture), 'wide slow' from 102 degrees on
    'adaptive':   dict(ramp=(92.0, 102.0)),
}


def bend(shoulder, elbow, wrist):
    """Angle in degrees between the forearm and the upper arm's directions: 0 is a straight arm."""
    return float(np.degrees(np.arccos(np.clip(_unit(elbow - wrist) @ _unit(shoulder - elbow), -1, 1))))


class PathTeacher(DressingTeacher):
    def __init__(self, env, past=0.0, lift=0.0, reach=0.9, steps=(0, 60, 110, 167, 200), ramp=None, **kw):
        super().__init__(env, **kw)
        self.ramp = ramp
        self.past, self.lift, self.reach, self.steps = past, np.array([0, 0, lift]), reach, steps

    def arm(self):
        """Shoulder, elbow and wrist as the script is told them: the simulator's own (tools/arm_error gives wrong ones)."""
        b = self.env
        return [b.sim.data.xpos[i].copy() for i in (b.shoulder_id, b.elbow_id, b.wrist_id)]

    def action(self):
        b = self.env
        if b.task_success >= b.config('task_success_threshold'):
            return np.zeros(b.action_robot_len, dtype=np.float32)
        d = b.sim.data
        shoulder, elbow, wrist = self.arm()
        centre = np.concatenate(b.sleeve.triangle_points()).mean(axis=0)
        ee = d.site_xpos[b.ee_site].copy()
        if self.offset is None:
            self.offset = ee - centre
        along = _unit(wrist - elbow)
        hand = wrist + (2.0 * human_params(b.gender).hand_radius + self.lead) * along
        past, lift, reach = self.past, self.lift, self.reach
        phase = float(np.interp(b.iteration, self.steps, [0, 0, 1, 2, 2]))
        if self.ramp:
            s, w = float(np.interp(bend(shoulder, elbow, wrist), self.ramp, (0, 1))), PATHS['wide slow']
            past, lift, reach = s * w['past'], np.array([0, 0, s * w['lift']]), 0.9 + s * (w['reach'] - 0.9)
            phase += s * (float(np.interp(b.iteration, w['steps'], [0, 0, 1, 2, 2])) - phase)
        corner = elbow - past * along + lift
        if phase <= 1.0:
            target = hand + (corner - hand) * phase
        else:
            target = corner + (shoulder + lift - corner) * (phase - 1.0) * reach
        goal = target + self.offset
        if self.mobile:
            return self.stretch.action_toward(goal)
        err = goal - ee + self.feedback * _limit_norm((ee - centre) - self.offset, 0.05)
        mujoco.mj_jacSite(b.sim.model, d, self.jpos, self.jrot, b.ee_site)
        scale = b.ACTION_REPEAT * b.ACTION_SCALE * b.action_scale()
        return _damped_pos_ik(self.jpos[:, b.robot_dofadr], 2.5 * err, scale).astype(np.float32)
