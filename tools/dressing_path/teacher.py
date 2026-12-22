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
    # additions to 'adaptive': M aims further out and back, L goes wide also round a low arm, F wider still when bent far
    'M':          dict(ramp=(92.0, 102.0), margin=0.02),
    'L':          dict(ramp=(92.0, 102.0), low=(32.0, 42.0)),
    'F':          dict(ramp=(92.0, 102.0), far=(102.0, 112.0)),
    'ML':         dict(ramp=(92.0, 102.0), margin=0.02, low=(32.0, 42.0)),
    # goes on until the sleeve's middle is 'up' of the way from the elbow to the shoulder (the task's own "dressed" is at about a third)
    'ML up':      dict(ramp=(92.0, 102.0), margin=0.02, low=(32.0, 42.0), up=0.65),
    'ML up far':  dict(ramp=(92.0, 102.0), margin=0.02, low=(32.0, 42.0), up=0.65, pull=0.9),
    # as 'ML up far', but without the margin when the arm is bent and high (there the wide path alone keeps away)
    'ML up fit':  dict(ramp=(92.0, 102.0), margin=0.02, low=(32.0, 42.0), up=0.65, pull=0.9, fit=True),
    # tries for a low arm (card 292): 'round' replaces values of 'wide slow' when the arm is low; 'wait' holds the corner for at
    # most that many steps until the sleeve's middle has passed the elbow
    **{'low ' + n: dict(ramp=(92.0, 102.0), margin=0.02, low=(32.0, 42.0), up=0.65, pull=0.9, fit=True, **k) for n, k in {
        'past10': dict(round=dict(past=0.10)), 'past22': dict(round=dict(past=0.22)), 'lift0': dict(round=dict(lift=0.0)), 'lift12': dict(round=dict(lift=0.12)),
        # only when the sleeve is not past the elbow at the corner: hold the clock and reach further, that many m per step
        'grow': dict(wait=20, grow=0.005), 'grow fast': dict(wait=20, grow=0.01), 'grow late': dict(wait=30, grow=0.005),
        'past28': dict(round=dict(past=0.28)), 'down4': dict(round=dict(lift=-0.04)), 'past22 lift0': dict(round=dict(past=0.22, lift=0.0)),
        'away4': dict(round=dict(margin=0.04)), 'wait': dict(round=dict(steps=(0, 25, 90, 165, 200)), wait=30)}.items()},
    'ML up 1cm':  dict(ramp=(92.0, 102.0), margin=0.01, low=(32.0, 42.0), up=0.65, pull=0.9),
    'ML up over': dict(ramp=(92.0, 102.0), margin=0.02, low=(32.0, 42.0), up=0.65, pull=1.1),
    'adaptive up far': dict(ramp=(92.0, 102.0), up=0.65, pull=0.9),            # the old path, going on in the same way
    'MLF':        dict(ramp=(92.0, 102.0), margin=0.02, low=(32.0, 42.0), far=(102.0, 112.0)),
}


def bend(shoulder, elbow, wrist):
    """Angle in degrees between the forearm and the upper arm's directions: 0 is a straight arm."""
    return float(np.degrees(np.arccos(np.clip(_unit(elbow - wrist) @ _unit(shoulder - elbow), -1, 1))))


def raised(shoulder, elbow):
    """Angle in degrees between the upper arm and straight down: 0 is a hanging arm."""
    return float(np.degrees(np.arccos(np.clip(_unit(shoulder - elbow)[2], -1, 1))))


def up_the_arm(state):
    """Share of the upper arm, from the elbow on, that the sleeve's middle has passed; 0 when the upper arm is not in it."""
    return state['distance_along_upperarm'] / state['upperarm_length'] if state['upperarm_in_sleeve'] else 0.0


class PathTeacher(DressingTeacher):
    def __init__(self, env, past=0.0, lift=0.0, reach=0.9, steps=(0, 60, 110, 167, 200), ramp=None, margin=0.0, low=None, far=None, up=None, pull=None, fit=False, round=None, wait=0, grow=0.0, **kw):
        super().__init__(env, **kw)
        self.ramp, self.margin, self.low, self.far = ramp, np.array([margin, margin, 0.0]), low, far
        self.up, self.pull, self.fit = up, pull, fit
        self.round, self.wait, self.waited = round or {}, wait, 0
        self.grow = grow
        self.past, self.lift, self.reach, self.steps = past, np.array([0, 0, lift]), reach, steps

    def action(self):
        b = self.env
        if (up_the_arm(b.sleeve_state) >= self.up) if self.up else (b.task_success >= b.config('task_success_threshold')):
            return np.zeros(b.action_robot_len, dtype=np.float32)
        d = b.sim.data
        arm = [d.xpos[i].copy() for i in (b.shoulder_id, b.elbow_id, b.wrist_id)]
        away = 1.0
        if self.fit:
            away -= float(np.interp(bend(*arm), self.ramp, (0, 1))) * float(np.interp(raised(*arm[:2]), self.low, (0, 1)))
        low = float(np.interp(raised(*arm[:2]), self.low, (1, 0))) if self.low else 0.0
        margin = self.margin
        if 'margin' in self.round:
            margin = margin + low * (np.array([1.0, 1.0, 0.0]) * self.round['margin'] - margin)
        shoulder, elbow, wrist = (x + away * margin for x in arm)
        centre = np.concatenate(b.sleeve.triangle_points()).mean(axis=0)
        ee = d.site_xpos[b.ee_site].copy()
        if self.offset is None:
            self.offset = ee - centre
        along = _unit(wrist - elbow)
        hand = wrist + (2.0 * human_params(b.gender).hand_radius + self.lead) * along
        past, lift, reach = self.past, self.lift, self.reach
        phase = float(np.interp(b.iteration, self.steps, [0, 0, 1, 2, 2]))
        if self.ramp:
            s, w = float(np.interp(bend(shoulder, elbow, wrist), self.ramp, (0, 1))), dict(PATHS['wide slow'])
            if low > 0 and self.round:
                for k in ('past', 'lift'):
                    w[k] += low * (self.round.get(k, w[k]) - w[k])
                w['steps'] = self.round.get('steps', w['steps'])
            if self.low:
                s = max(s, float(np.interp(raised(shoulder, elbow), self.low, (1, 0))))
            past, lift, reach = s * w['past'], np.array([0, 0, s * w['lift']]), 0.9 + s * (w['reach'] - 0.9)
            if self.far:                                         # 6 cm further past the elbow and 4 cm higher
                f = float(np.interp(bend(shoulder, elbow, wrist), self.far, (0, 1)))
                past, lift = past + 0.06 * f, lift + np.array([0, 0, 0.04 * f])
            clock = b.iteration - self.waited
            if self.wait and low > 0 and self.waited < self.wait and np.interp(clock, w['steps'], [0, 0, 1, 2, 2]) >= 1.0:
                z = b.sleeve_state
                if not z['upperarm_in_sleeve'] and z['distance_along_forearm'] < 1.05 * z['forearm_length']:
                    self.waited += 1
            past += self.grow * self.waited
            phase += s * (float(np.interp(clock, w['steps'], [0, 0, 1, 2, 2])) - phase)
        if self.pull:                                            # share of the way from the corner to the shoulder
            reach = self.pull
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
