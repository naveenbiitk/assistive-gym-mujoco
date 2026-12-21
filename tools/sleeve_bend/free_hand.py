"""Dressing without a robot: an ideal hand moves the sleeve's grip point while the person's arm bends.

The robot touches the sleeve only through the anchor (``DressingEnv._follow_gripper``) and does not collide with
it. So here the anchor follows a point this module moves, on the scene the robot's env drew from the same seed.
The robot stays parked with its collisions off. Everything else (person, bend, cloth, success) is the env's.
"""
from types import SimpleNamespace

import numpy as np
import mujoco

from assistive_mujoco.envs.human_params import human_params
from tools.generalization import motion

SPEED = 0.25                # m/s, the most the hand moves
MOVING = 0.008              # m the elbow or wrist shifts in 1 s that counts as moving (a tremor cancels out)
motion.SCHEDULES['bent'] = (-1.0, [(0, 1.0)])       # the arm takes the bent pose at once and stays there
PHASE = ([0, 60, 110, 167, 200], [0, 0, 1, 2, 2])      # the teacher's: 0 hand, 1 elbow, 2 shoulder


def unit(v):
    return v / max(np.linalg.norm(v), 1e-9)


def capped(v, bound):
    return v * min(1.0, bound / max(np.linalg.norm(v), 1e-9))


class FreeHand:
    def __init__(self, schedule, scene='DressingSawyer'):
        self.gym_env = motion.make('assistive_mujoco/%s-v0' % scene, schedule)
        self.env = self.gym_env.unwrapped

    def reset(self, seed):
        e = self.env
        self.gym_env.reset(seed=seed)
        m, d = e.sim.model, e.sim.data
        for g in e.robot_geoms:
            m.geom_contype[g] = m.geom_conaffinity[g] = 0
        self.hand = d.site_xpos[e.ee_site].copy()
        self.goal = self.hand.copy()
        self.holds = [m.equality(e.sleeve.n('hold%d' % k)).id for k in e.sleeve.held]
        d.eq_active[self.holds] = 1
        e.sim.substep_hooks[:] = [self._move]
        self.offset = self.hand - self.centre()
        self.arm = self.points()
        self.past = [self.arm]
        self.arm_speed = 0.0
        self.contact = 0.0

    def _move(self):
        e = self.env
        self.hand += capped(self.goal - self.hand, SPEED * e.sim.timestep)
        mujoco.mj_kinematics(e.sim.model, e.sim.data)
        if self.held:
            e.sleeve.move_anchor(self.hand)

    @property
    def held(self):
        return bool(self.env.sim.data.eq_active[self.holds[0]])

    def release(self):
        self.env.sim.data.eq_active[self.holds] = 0

    def grip(self):
        """Take the sleeve again where its held edge is now, without pulling it."""
        e = self.env
        top = e.sleeve.positions()[0]
        self.hand = top - np.array(e.sleeve.HOLD_OFFSET)
        self.goal = self.hand.copy()
        e.sim.data.eq_active[self.holds] = 1

    def centre(self):
        return np.concatenate(self.env.sleeve.triangle_points()).mean(axis=0)

    def points(self):
        e, x = self.env, self.env.sim.data.xpos
        s, el, w = (x[i].copy() for i in (e.shoulder_id, e.elbow_id, e.wrist_id))
        return SimpleNamespace(shoulder=s, elbow=el, wrist=w,
                               tip=w + 2 * human_params(e.gender).hand_radius * unit(w - el))

    def on_arm(self, phase, past_elbow=0.0, lift=0.0, lead=0.015, reach=0.9):
        """The point a phase stands for on the arm as it is now. ``past_elbow``: go this far beyond the elbow along
        the forearm before turning up the arm. ``lift``: stay this much higher from the elbow on."""
        a = self.arm
        start = a.tip + lead * unit(a.wrist - a.elbow)
        corner = a.elbow + past_elbow * unit(a.elbow - a.wrist) + [0, 0, lift]
        if phase <= 1:
            return start + (corner - start) * phase
        return corner + (a.shoulder + [0, 0, lift] - corner) * (phase - 1) * reach

    def step(self, goal):
        e = self.env
        self.goal = np.asarray(goal, dtype=float)
        info = self.gym_env.step(np.zeros(e.action_robot_len))[-1]
        self.arm = self.points()
        self.past = (self.past + [self.arm])[-11:]
        old = self.past[0]
        self.arm_speed = max(np.linalg.norm(self.arm.elbow - old.elbow), np.linalg.norm(self.arm.wrist - old.wrist))
        self.contact = e.cloth_force_newtons
        return info


def follow_goal(h, phase, past_elbow=0.0, lift=0.0, reach=0.9, feedback=0.35):
    """The teacher's goal: the sleeve's centre at the phase's point, corrected for how the cloth hangs."""
    target = h.on_arm(phase, past_elbow, lift, reach=reach)
    return target + h.offset + feedback * capped((h.hand - h.centre()) - h.offset, 0.05)
