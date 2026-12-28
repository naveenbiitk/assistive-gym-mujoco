"""A person who moves partway through the task, for the moving-person card (MOTION_PLAN.md).

The seated tasks hold the person's live joints at a fixed pose with weak servos (the arm in Dressing and ScratchItch;
the head in Feeding when it is live). Here the servo targets of those joints move smoothly by an offset during the
episode, so the person shifts their arm or head while the robot works. Nothing else about the task changes.

Feeding's head is welded unless the person has a tremor. To let it move, every Feeding episode here, the still
control included, uses the task's own head-live model (``HEAD_LIVE``, the one a tremor person gets).
"""
from __future__ import annotations

import importlib
import math
from typing import Dict, Optional

import gymnasium as gym
import numpy as np
from gymnasium.envs.registration import registry

DEG = math.pi / 180
# the same offsets as the posture conditions of PLAN.md (PR 27), applied to whichever of them are live
POSTURE = {'j_neck': 8.6 * DEG, 'j_head_x': 10 * DEG, 'j_head_z': 10 * DEG, 'j_right_shoulder_x': 15 * DEG,
           'j_right_elbow': 15 * DEG, 'j_left_shoulder_x': -15 * DEG, 'j_left_elbow': 15 * DEG}

# name -> (sign, list of (step, fraction) knots); the fraction of the offset applied at a step, cosine-eased
SCHEDULES = {
    'still': (0.0, [(0, 0.0)]),
    'move+': (+1.0, [(60, 0.0), (100, 1.0)]),
    'move-': (-1.0, [(60, 0.0), (100, 1.0)]),
    'fidget-': (-1.0, [(80, 0.0), (95, 1.0), (110, 1.0), (125, 0.0)]),
}

_CLASSES: Dict[tuple, type] = {}


def fraction(schedule: str, step: int) -> float:
    """Share of the offset applied at ``step`` (0..1), piecewise cosine between the knots."""
    knots = SCHEDULES[schedule][1]
    if step <= knots[0][0]:
        return knots[0][1]
    for (t0, f0), (t1, f1) in zip(knots, knots[1:]):
        if step <= t1:
            u = (step - t0) / float(t1 - t0)
            return f0 + (f1 - f0) * 0.5 * (1.0 - math.cos(math.pi * u))
    return knots[-1][1]


def base_class(env_id: str) -> type:
    mod, name = registry[env_id].entry_point.split(':')
    return getattr(importlib.import_module(mod), name)


def motion_class(env_id: str, schedule: str) -> type:
    key = (env_id, schedule)
    if key in _CLASSES:
        return _CLASSES[key]
    base = base_class(env_id)
    from assistive_mujoco.envs.agents.human import Human
    from assistive_mujoco.envs.mouth_task import MouthTaskEnv
    mouth = issubclass(base, MouthTaskEnv)
    sign = SCHEDULES[schedule][0]

    def model_variant(self, draws):
        if self.human_controllable:
            return base.model_variant(self, draws)
        from assistive_mujoco.envs.mouth_task import HEAD_LIVE
        self.human = self._humans[HEAD_LIVE]
        return HEAD_LIVE

    def update_human_targets(self):
        h = self.human
        if not isinstance(h, Human) or len(h.live_joints) == 0 or getattr(self, 'human_controllable', False):
            return base.update_human_targets(self)
        if self._mo_delta is None or self._mo_model is not self.sim.model:
            m = self.sim.model
            self._mo_model = m
            self._mo_delta = np.array([sign * POSTURE.get(j, 0.0) for j in h.live_joints])
            if self.moves_to is not None:                               # card 522: only so far that the sleeve keeps its room; degrees, names without 'j_left_'
                self._mo_delta = np.radians([self.moves_to.get(j.replace('j_left_', ''), 0.0) for j in h.live_joints])
            rng = m.jnt_range[h.joint_ids]
            limited = m.jnt_limited[h.joint_ids].astype(bool)
            self._mo_lo = np.where(limited, rng[:, 0], -np.inf)
            self._mo_hi = np.where(limited, rng[:, 1], np.inf)
        q = h.target_angles + fraction(schedule, self.iteration) * self._mo_delta
        if self.impairment == 'tremor':
            q = q + h.tremors * (1.0 if self.iteration % 2 == 0 else -1.0)
        self.sim.data.ctrl[h.actuators] = np.clip(q, self._mo_lo, self._mo_hi)

    def reset(self, *a, **k):
        self._mo_delta = None
        self._mo_model = None
        return base.reset(self, *a, **k)

    attrs = {'update_human_targets': update_human_targets, 'reset': reset, '_mo_delta': None, '_mo_model': None,
             'moves_to': None, 'asked_move': {j[7:]: round(sign * v / DEG, 6) for j, v in POSTURE.items() if j.startswith('j_left_')},
             '__module__': __name__}
    if mouth:
        attrs['model_variant'] = model_variant
    name = '%s_motion_%s' % (base.__name__, schedule.replace('+', 'P').replace('-', 'M'))
    attrs['__qualname__'] = name
    cls = type(name, (base,), attrs)
    _CLASSES[key] = cls
    return cls


def make(env_id: str, schedule: str):
    env = motion_class(env_id, schedule)()
    return gym.wrappers.TimeLimit(env, max_episode_steps=registry[env_id].max_episode_steps or 200)
