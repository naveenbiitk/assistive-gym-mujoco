"""One sleeve, an ideal hand, and a person who holds the left arm in a chosen pose. No robot takes part.

Pose: ``elbow`` is the bend in degrees (0 straight, 90 the dressing task's), ``shoulder`` how far the upper arm is
raised to the side from hanging down (45 is the task's). The hand follows the path of tools/dressing_path.
``turn``: the hand holds the sleeve along the person's forearm; without it the sleeve keeps the world's direction, as
the grippers of the dressing task do.
"""
from types import SimpleNamespace

import mujoco
import numpy as np
from gymnasium.envs.registration import register, registry

from assistive_mujoco.envs.agents.sleeve import Sleeve
from assistive_mujoco.envs.dressing import dressing_reward
from assistive_mujoco.envs.dressing_envs import DressingSawyerEnv
from assistive_mujoco.envs.human_params import human_params
from assistive_mujoco.envs.util import sleeve_on_arm
from tools.dressing_path.teacher import PATHS, bend

SPEED = 0.25                             # m/s, the most the hand moves


class BareDressingEnv(DressingSawyerEnv):
    """The dressing scene; the robot is not placed and never moves, the cloth is hung by :class:`PoseHand`."""

    def init_robot_pose(self, *a, **k):
        self.init_pose_samples, self.toc_goals_reached, self.ik_success, self.ik_restarts = 1, None, None, 0
        self.init_human_clearance = float('nan')
        mujoco.mj_kinematics(self.sim.model, self.sim.data)

    def _hang_sleeve(self, strength):
        self.start_ee_pos = self.sim.data.site_xpos[self.ee_site].copy()


if 'arm_pose/Bare-v0' not in registry:
    register(id='arm_pose/Bare-v0', entry_point='%s:BareDressingEnv' % __name__, max_episode_steps=300)


class PoseHand:
    def __init__(self, elbow, shoulder, turn, person, sway=0.0):
        from tools.generalization import variants
        rng = np.random.default_rng([person, 31])
        size = float(rng.uniform(0.92, 1.08))
        self.shift, self.turn, self.person = rng.uniform(-0.05, 0.05, 3), turn, person
        elbow, shoulder = np.array([elbow, shoulder]) + rng.uniform(-sway, sway, 2)      # nobody holds a pose exactly
        self.env = variants.make('arm_pose/Bare-v0', size, size, {'j_left_elbow': -np.radians(elbow - 90.0),
                                                                  'j_left_shoulder_x': -np.radians(shoulder - 45.0)}).unwrapped

    def arm(self):
        x, e = self.env.sim.data.xpos, self.env
        s, el, w = (x[i].copy() for i in (e.shoulder_id, e.elbow_id, e.wrist_id))
        return SimpleNamespace(shoulder=s, elbow=el, wrist=w, along=(w - el) / np.linalg.norm(w - el))

    def centre(self):
        return np.concatenate(self.env.sleeve.triangle_points()).mean(axis=0)

    def reset(self, start=0.10):
        e = self.env
        e.reset(seed=self.person)
        m, d, sl = e.sim.model, e.sim.data, e.sleeve
        for g in e.robot_geoms:
            m.geom_contype[g] = m.geom_conaffinity[g] = 0
        names = [m.body(b).name for b in range(m.nbody)]
        own = [g for g in e.human_geoms if 'left_' in names[m.geom_bodyid[g]] and any(k in names[m.geom_bodyid[g]] for k in ('upperarm', 'forearm', 'hand'))]
        body = [g for g in e.human_geoms if not any(k in names[m.geom_bodyid[g]] for k in ('left_upperarm', 'left_forearm', 'left_hand', 'left_pecs', 'chest', 'neck'))]
        lower = [g for g in own if 'upperarm' not in names[m.geom_bodyid[g]]]
        mujoco.mj_forward(m, d)
        self.gap = dict(chair=e.sim.min_distance(own, e.furniture_geoms, 1.0), body=e.sim.min_distance(lower, body, 1.0))
        a = self.arm()
        self.angles = bend(a.shoulder, a.elbow, a.wrist), float(np.degrees(np.arccos((a.shoulder - a.elbow)[2] / np.linalg.norm(a.shoulder - a.elbow))))
        y = -a.along if self.turn else np.array([0.0, 1.0, 0.0])       # the sleeve's axis, from the cuff to the armhole
        z = np.array([0.0, 0.0, 1.0]) - y[2] * y
        z = z / np.linalg.norm(z) if np.linalg.norm(z) > 0.05 else np.array([1.0, 0.0, 0.0])
        rot = np.stack([np.cross(y, z), y, z], axis=1)
        self.radius = human_params(e.gender).hand_radius
        tip = a.wrist + 2 * self.radius * a.along
        # the sleeve's middle starts in front of the fingertips
        middle = tip + (start + Sleeve.LENGTH / 2) * a.along + self.shift
        self.hand = middle + rot @ np.array([0.0, Sleeve.LENGTH / 2, Sleeve.BASE_RADIUS])
        self.goal = self.hand.copy()
        # the port's grip points sit 1 m beside the vertex in both bodies, which cancels only while the anchor is not turned
        for k in sl.held:
            q = m.equality(sl.n('hold%d' % k)).id
            m.eq_data[q, 0:3], m.eq_data[q, 3:6] = 0.0, sl.vertices[k] - sl.top
        quat = np.zeros(4)
        mujoco.mju_mat2Quat(quat, rot.ravel())
        d.mocap_pos[sl.anchor_mocap], d.mocap_quat[sl.anchor_mocap] = self.hand, quat
        world = self.hand + (sl.vertices - sl.top) @ rot.T
        d.qpos[sl.qadr] = world[sl.moving] - (sl.vertices[sl.moving] - sl.top + sl.REFERENCE)
        d.qvel[sl.dofadr] = 0.0
        e.sim.substep_hooks[:] = [self._move]
        e.sim.forward()
        for _ in range(10):
            e.sim.step()
        self.offset, self.best, self.peak, self.n = self.hand - self.centre(), -9.0, 0.0, 0

    def _move(self):
        v = self.goal - self.hand
        self.hand = self.hand + v * min(1.0, SPEED * self.env.sim.timestep / max(np.linalg.norm(v), 1e-9))
        self.env.sim.data.mocap_pos[self.env.sleeve.anchor_mocap] = self.hand

    def target(self, path, lead=0.015, feedback=0.35):
        """The goal of tools/dressing_path's teacher, from the arm as it is now."""
        a, p = self.arm(), PATHS[path]
        past, lift, reach, phase = 0.0, 0.0, 0.9, float(np.interp(self.n, (0, 60, 110, 167, 200), (0, 0, 1, 2, 2)))
        if 'ramp' in p:
            k, w = float(np.interp(bend(a.shoulder, a.elbow, a.wrist), p['ramp'], (0, 1))), PATHS['wide slow']
            past, lift, reach = k * w['past'], k * w['lift'], 0.9 + k * (w['reach'] - 0.9)
            phase += k * (float(np.interp(self.n, w['steps'], (0, 0, 1, 2, 2))) - phase)
        up = np.array([0.0, 0.0, lift])
        hand, corner = a.wrist + (2 * self.radius + lead) * a.along, a.elbow - past * a.along + up
        t = hand + (corner - hand) * phase if phase <= 1 else corner + (a.shoulder + up - corner) * (phase - 1) * reach
        gap = (self.hand - self.centre()) - self.offset
        return t + self.offset + feedback * gap * min(1.0, 0.05 / max(np.linalg.norm(gap), 1e-9))

    def run(self, path='adaptive', steps=200, up=0.08):
        """One episode. Dressed means the sleeve's middle is ``up`` m above the elbow with the upper arm inside; the hand
        then stops. (The task's own rule, 0.4 m from the fingertips, is met near the elbow by a long straight arm.)"""
        e, at, task = self.env, -1, 0
        self.reset()
        for self.n in range(steps):
            self.goal = self.hand.copy() if at >= 0 else self.target(path)
            e.sim.step()
            a = self.arm()
            s = sleeve_on_arm(*e.sleeve.triangle_points(), a.shoulder, a.elbow, a.wrist, *(self.radius,) * 3)
            self.peak = max(self.peak, sum(float(np.linalg.norm(c[2])) for c in e.sleeve.contacts(e.human_geoms)))
            task |= int(dressing_reward(s) >= e.config('task_success_threshold'))
            if s['upperarm_in_sleeve']:
                self.best = max(self.best, s['distance_along_upperarm'])
            if at < 0 and self.best >= up:
                at = self.n
        if not np.isfinite(e.sim.data.qpos).all():
            raise FloatingPointError('nonfinite')
        return int(at >= 0), at, self.peak, task
