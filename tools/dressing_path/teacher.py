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
    'ML up fit 0.7': dict(ramp=(92.0, 102.0), margin=0.02, low=(32.0, 42.0), up=0.7, pull=0.9, fit=True),
    'ML up fit 0.75': dict(ramp=(92.0, 102.0), margin=0.02, low=(32.0, 42.0), up=0.75, pull=0.9, fit=True),
    # as 'ML up fit' without seeing the sleeve; the path ends at that share of the upper arm (card 300)
    'blind 0.6': dict(ramp=(92.0, 102.0), margin=0.02, low=(32.0, 42.0), pull=0.6, fit=True, blind=True),
    'blind 0.65': dict(ramp=(92.0, 102.0), margin=0.02, low=(32.0, 42.0), pull=0.65, fit=True, blind=True),
    'blind 0.7': dict(ramp=(92.0, 102.0), margin=0.02, low=(32.0, 42.0), pull=0.7, fit=True, blind=True),
    'blind 0.75': dict(ramp=(92.0, 102.0), margin=0.02, low=(32.0, 42.0), pull=0.75, fit=True, blind=True),
    'blind 0.9':  dict(ramp=(92.0, 102.0), margin=0.02, low=(32.0, 42.0), pull=0.9, fit=True, blind=True),
    'ML up 1cm':  dict(ramp=(92.0, 102.0), margin=0.01, low=(32.0, 42.0), up=0.65, pull=0.9),
    'ML up over': dict(ramp=(92.0, 102.0), margin=0.02, low=(32.0, 42.0), up=0.65, pull=1.1),
    'adaptive up far': dict(ramp=(92.0, 102.0), up=0.65, pull=0.9),            # the old path, going on in the same way
    'MLF':        dict(ramp=(92.0, 102.0), margin=0.02, low=(32.0, 42.0), far=(102.0, 112.0)),
}
PATHS.update({'ML up fit 0.7, starts %g cm out' % c: dict(PATHS['ML up fit 0.7'], lead=0.01 * c) for c in (4.5, 7, 10)})      # card 308: the usual start is 1.5 cm
PATHS.update({'ML up fit 0.7, corner %+d cm' % c: dict(PATHS['ML up fit 0.7'], shift=0.01 * c) for c in (-6, -3, 3, 6, 9, 12)})      # card 308: turn earlier or later at the elbow
PATHS['ML up fit 0.7, corner 4 cm higher'] = dict(PATHS['ML up fit 0.7'], higher=0.04)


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
    def __init__(self, env, past=0.0, lift=0.0, reach=0.9, steps=(0, 60, 110, 167, 200), ramp=None, margin=0.0, low=None, far=None, up=None, pull=None, fit=False, blind=False, shift=0.0, higher=0.0, **kw):
        super().__init__(env, **kw)
        self.way_in = None
        self.thread, self.late = None, 0                         # m: first the opening in front of the finger tips, then this far over the hand (card 343)
        self.by_length = 0.0                                     # turns at the elbow later by this share of half the length a sleeve has over the usual 22 cm (card 349)
        self.size = None                                         # m: the radius of this person's hand; None: a usual hand's (card 358)
        self.on, self.extra = 0.0, 0.0                           # m: at the end of the path the hand goes on this far at most while the sleeve is not yet up (card 382)
        self.hold = None                                         # N: no further along the path while the cloth presses harder than this (card 382)
        self.ring = False                                        # stops when the whole middle ring is far enough up, also when the benchmark's two triangles miss the arm (card 382)
        self.held = 0                                            # steps it stood still for that
        self.see, self.first_bend = 0.0, None                    # m: it turns this much sooner when the elbow has bent by 10 degrees since the start; from 4 degrees on a part of it (card 385)
        self.ease, self.eased = 0.0, 0.0                         # m: it turns up to this much sooner, 5 mm a step, once it has stood still for 1 s because the cloth presses (card 385)
        self.sway, self.period = 0.0, 10                         # m, steps: on the upper arm the hand sways this far to both sides; cloth that slides around the arm holds less against sliding along it (card 382)
        self.drop = 0.0                                          # m: on the upper arm the hand goes this much lower, so that the sleeve's under side is not pulled up against the arm (card 382)
        self.gain = 4.0                                          # how hard they are pushed away, as a share of what is missing
        self.room = None                                         # m: the arm's links keep this far from the person where they can (aside.py)
        self.slow = None                                         # m: a link comes closer to the person than 8 cm only slowly, and not closer than this (damper.py)
        self.shift, self.higher = shift, higher                  # m: the corner at the elbow this much further along the forearm, and higher
        self.blind = blind                                       # after the start it never looks at the sleeve: no correction, no stop
        if blind:
            self.feedback = 0.0
        self.ramp, self.margin, self.low, self.far = ramp, np.array([margin, margin, 0.0]), low, far
        self.up, self.pull, self.fit = up, pull, fit
        self.smooth, self.mean, self.count = 0.0, None, 0           # s: average the arm it is told over this long
        self.jitter, self.noise = 0.0, None                      # m: every joint it is told jumps by this much (standard deviation) at every step, each by itself, as from a camera (card 385)
        self.wrong = np.zeros(3)                                 # m: the arm the script is told lies this far from the real one
        self.past, self.lift, self.reach, self.steps = past, np.array([0, 0, lift]), reach, steps

    def action(self):
        b = self.env
        if not self.blind and (up_the_arm(b.sleeve_state) >= self.up if self.up else b.task_success >= b.config('task_success_threshold')):
            return np.zeros(b.action_robot_len, dtype=np.float32)
        if self.ring and b.iteration > self.steps[1] and hasattr(b.sleeve, 'RING'):      # not in the look ahead, where the sleeve is a stiff piece
            from tools.dressing_path.ring import ring_up
            if ring_up(b)[0] >= self.up:
                return np.zeros(b.action_robot_len, dtype=np.float32)
        d = b.sim.data
        arm = [d.xpos[i] + w for i, w in zip((b.shoulder_id, b.elbow_id, b.wrist_id), np.broadcast_to(self.wrong, (3, 3)))]      # one error for the arm, or one per joint
        if self.jitter:
            arm = [x + self.noise.normal(0, self.jitter, 3) for x in arm]
        if self.smooth:                                          # running mean at first, then a mean over about `smooth` seconds
            self.mean = np.array(arm) if self.mean is None else self.mean + max(1 / (self.count + 1), 0.1 / self.smooth) * (np.array(arm) - self.mean)
            self.count, arm = self.count + 1, list(self.mean)
        away = 1.0
        if self.fit:
            away -= float(np.interp(bend(*arm), self.ramp, (0, 1))) * float(np.interp(raised(*arm[:2]), self.low, (0, 1)))
        shoulder, elbow, wrist = (x + away * self.margin for x in arm)
        centre = np.concatenate(b.sleeve.triangle_points()).mean(axis=0)
        ee = d.site_xpos[b.ee_site].copy()
        if self.offset is None:
            self.offset = ee - centre
        along = _unit(wrist - elbow)
        palm = self.size or human_params(b.gender).hand_radius
        hand = wrist + (2.0 * palm + self.lead) * along
        past, lift, reach = self.past, self.lift, self.reach
        if self.thread:
            goal = self._onto_the_hand(ee, wrist + 2.0 * palm * along, along)
            if goal is not None:
                return self._move(goal - ee, d)
        if self.hold and b.cloth_force_newtons > self.hold:      # stands still, and from 1 N more goes back along its path as fast as it came
            self.held += 1 + (b.cloth_force_newtons > self.hold + 1)
            if self.held > 10:
                self.eased = min(self.ease, self.eased + 0.005)
        now = b.iteration - self.late - self.held
        phase = float(np.interp(now, self.steps, [0, 0, 1, 2, 2]))
        if self.ramp:
            s, w = float(np.interp(bend(shoulder, elbow, wrist), self.ramp, (0, 1))), PATHS['wide slow']
            if self.low:
                s = max(s, float(np.interp(raised(shoulder, elbow), self.low, (1, 0))))
            past, lift, reach = s * w['past'], np.array([0, 0, s * w['lift']]), 0.9 + s * (w['reach'] - 0.9)
            if self.far:                                         # 6 cm further past the elbow and 4 cm higher
                f = float(np.interp(bend(shoulder, elbow, wrist), self.far, (0, 1)))
                past, lift = past + 0.06 * f, lift + np.array([0, 0, 0.04 * f])
            phase += s * (float(np.interp(now, w['steps'], [0, 0, 1, 2, 2])) - phase)
        if self.pull:                                            # share of the way from the corner to the shoulder
            reach = self.pull
        longer = self.by_length * max(0.0, b.sleeve.LENGTH - 0.22) / 2      # else the end of a long sleeve is still on the fingers when the robot turns
        sooner = self.eased
        if self.see:
            now_bent = bend(shoulder, elbow, wrist)
            self.first_bend = now_bent if self.first_bend is None else self.first_bend
            sooner = max(sooner, self.see * float(np.interp(abs(now_bent - self.first_bend), (4, 10), (0, 1))))
        corner = elbow - (past + self.shift - sooner + longer) * along + lift + np.array([0, 0, self.higher])
        if phase <= 1.0:
            target = hand + (corner - hand) * phase
        else:
            target = corner + (shoulder + lift - corner) * (phase - 1.0) * reach
            if self.on and phase >= 2.0:                         # the sleeve hangs behind the hand: go on along the upper arm, 4 mm a step
                step = 0 if self.hold and b.cloth_force_newtons > self.hold else 0.004
                self.extra = min(self.on, self.extra + step)
                target = target + self.extra * _unit(shoulder - elbow)
        if phase > 1.0 and (self.sway or self.drop):
            upper = _unit(shoulder - elbow)
            side = np.cross(upper, [0, 0, 1.0])
            side = side / max(np.linalg.norm(side), 0.3)         # a hanging arm has no clear side: less of it
            target = target + min(1.0, 5 * (phase - 1.0)) * (self.sway * np.sin(2 * np.pi * b.iteration / self.period) * side - np.array([0, 0, self.drop]))
        goal = target + self.offset
        if self.mobile:
            return self.stretch.action_toward(goal)
        err = goal - ee + self.feedback * _limit_norm((ee - centre) - self.offset, 0.05)
        return self._move(err, d)

    def _move(self, err, d):
        b = self.env
        mujoco.mj_jacSite(b.sim.model, d, self.jpos, self.jrot, b.ee_site)
        scale = b.ACTION_REPEAT * b.ACTION_SCALE * b.action_scale()
        J = self.jpos[:, b.robot_dofadr]
        act = _damped_pos_ik(J, 2.5 * err, scale)
        if self.room:
            from tools.dressing_path.aside import aside
            act = aside(b, act, J, scale, self.room, float(np.linalg.norm(err)), self.gain)
        if self.slow:
            from tools.dressing_path.damper import damped
            act = damped(b, act, J, self.slow)
        return np.asarray(act, np.float32)

    def _onto_the_hand(self, ee, tip, along, front=0.05, step=0.012, beside=0.04):
        """Where the robot's hand goes while the sleeve's opening is brought over the person's hand; None when that is done. The opening
        (the middle of the ring at the shoulder end) goes in front of the finger tips first, if it is beside them, and then along the arm.
        The sleeve hangs from the hand and swings. Following the swinging opening makes it swing more, so the hand goes by where the opening
        hangs at rest: a slow mean of what it sees."""
        middle = self.env.sleeve.positions()[:self.env.sleeve.N_AROUND].mean(axis=0)
        if self.way_in is None:
            x = middle - tip
            ahead = float(x @ along)
            pts = [middle, tip - self.thread * along]
            if np.linalg.norm(x - ahead * along) > beside:
                pts[1:1] = [middle + max(0.0, front - ahead) * along, tip + front * along]
            pts = np.array(pts)
            self.far_in = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))])
            self.way_in, self.at_in, self.first_in, self.hang = pts, 0.0, self.env.iteration, ee - middle
        self.hang = self.hang + 0.05 * (ee - middle - self.hang)
        goal = np.array([np.interp(self.at_in, self.far_in, self.way_in[:, k]) for k in range(3)])
        miss = float(np.linalg.norm(goal + self.hang - ee))
        if (self.at_in >= self.far_in[-1] and miss < 0.03) or self.env.iteration - self.first_in > 80:
            self.thread = None                                   # done; the path starts now if it is later than planned
            start = PATHS['wide slow']['steps'][1] if self.ramp else self.steps[1]
            self.late = max(0, self.env.iteration - start)
            return None
        if miss < 0.05:
            self.at_in = min(self.at_in + step, self.far_in[-1])
        return goal + self.hang
