"""Body-size and posture variants of the seated Assistive Gym MuJoCo tasks, for the generalization card.

The robot tasks build their person at the default size (upstream ``create_human`` with radius and height scale 1).
The port already builds any other size in code (``human_creation.BodySize``, used by HumanTesting and the bed
settler), but the seated tasks never pass one. This module passes one, and a posture offset, without changing any
asset: a subclass of the task's env class whose ``make_human`` returns a :class:`VariantHuman`.

Only seated tasks (Feeding, Drinking, ScratchItch, Dressing) are supported. The bed tasks (BedBathing,
ArmManipulation) settle the person with ``BedSettler``, which also needs the size; they are not covered here.
"""
from __future__ import annotations

import importlib
from typing import Dict, Optional

import gymnasium as gym
from gymnasium.envs.registration import registry

from assistive_mujoco.envs.agents.human import Human
from assistive_mujoco.envs.human_creation import BodySize, add_human, DEFAULT_MASS, SeatedPoser
from assistive_mujoco.envs.human_params import SITTING_POSE
from assistive_mujoco.envs.bed_task import BedTaskEnv

_CLASSES: Dict[tuple, type] = {}


class VariantHuman(Human):
    """A seated person of size ``size`` whose frozen and starting pose is the task's pose plus ``delta`` (rad)."""

    def __init__(self, live_joints, pose: Optional[Dict[str, float]], size: BodySize, delta: Dict[str, float]):
        base = dict(SITTING_POSE if pose is None else pose)
        for j, d in delta.items():
            base[j] = base.get(j, 0.0) + d
        super().__init__(live_joints, pose=base)
        self.size = size

    def add_to_scene(self, spec, gender):
        add_human(spec, gender, self.live_joints, pose=self.pose, size=self.size)

    def bind(self, sim, gender):
        # Human.bind builds a default-size SeatedPoser; build this size's first so bind keeps it
        m = sim.model
        if gender not in self._posers or self._posers[gender].model is not m:
            self._posers[gender] = SeatedPoser(gender, m, self.live_joints, pose=self.pose, size=self.size)
        super().bind(sim, gender)


def scaled_mass(gender: str, height_scale: float, radius_scale: float) -> float:
    """Default mass times volume change (height x radius squared)."""
    return float(DEFAULT_MASS[gender]) * height_scale * radius_scale ** 2


def base_class(env_id: str) -> type:
    entry = registry[env_id].entry_point
    mod, name = entry.split(':')
    return getattr(importlib.import_module(mod), name)


def variant_class(env_id: str, height_scale: float = 1.0, radius_scale: float = 1.0,
                  delta: Optional[Dict[str, float]] = None) -> type:
    """The env class of ``env_id`` with the person resized and re-posed. Each variant gets its own class name, so
    the port's compiled-model cache (keyed by class) keeps one model per variant."""
    delta = dict(delta or {})
    key = (env_id, float(height_scale), float(radius_scale), tuple(sorted(delta.items())))
    if key in _CLASSES:
        return _CLASSES[key]
    base = base_class(env_id)
    if issubclass(base, BedTaskEnv):
        raise NotImplementedError('bed tasks settle the person with BedSettler; not covered')
    tag = 'h%g_r%g_p%d' % (height_scale, radius_scale, len(_CLASSES))

    def make_human(cls, *args, **kwargs):
        h = base.make_human.__func__(cls, *args, **kwargs)
        # mass follows the gender drawn at reset; the scene is built per gender, so resolve it at add time
        return _GenderSizedHuman(h.live_joints, h.pose, height_scale, radius_scale, delta)

    name = '%s_%s' % (base.__name__, tag.replace('.', 'p'))
    cls = type(name, (base,), {'make_human': classmethod(make_human), '__qualname__': name,
                               '__module__': __name__})
    _CLASSES[key] = cls
    return cls


class _GenderSizedHuman(VariantHuman):
    """VariantHuman whose mass is the drawn gender's default scaled by volume."""

    def __init__(self, live_joints, pose, height_scale, radius_scale, delta):
        super().__init__(live_joints, pose, BodySize(), delta)
        self.h, self.r = float(height_scale), float(radius_scale)

    def _size(self, gender):
        if self.h == 1.0 and self.r == 1.0:
            return BodySize()
        return BodySize(mass=scaled_mass(gender, self.h, self.r), radius_scale=self.r, height_scale=self.h)

    def add_to_scene(self, spec, gender):
        self.size = self._size(gender)
        super().add_to_scene(spec, gender)

    def bind(self, sim, gender):
        self.size = self._size(gender)
        super().bind(sim, gender)


def make(env_id: str, height_scale: float = 1.0, radius_scale: float = 1.0, delta=None, max_episode_steps=200):
    """A gym env like ``gym.make(env_id)`` (TimeLimit of the registered length) for one variant."""
    cls = variant_class(env_id, height_scale, radius_scale, delta)
    env = cls()
    return gym.wrappers.TimeLimit(env, max_episode_steps=registry[env_id].max_episode_steps or max_episode_steps)
