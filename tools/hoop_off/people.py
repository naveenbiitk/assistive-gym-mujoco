"""Scenes with people of real size: arm, trunk, legs, neck and shoulders each from its own table (sizes.py), in the postures of the usual people (hub card #421).

Every person has a body of their own, so every scene is built anew (2 to 4 s). ``ASSISTIVE_BODY=real``: only that body lets the parts grow apart.
"""
import gymnasium as gym

from assistive_mujoco.envs.human_creation import BodySize
from tools.generalization.variants import VariantHuman
from tools.hoop_off.sizes import body

ARMS = ('nominal', 'posture+', 'posture-', 'elbow bends mid-pull')     # of the usual six kinds the two others are other sizes


def scene(p):
    from tools.real_holder.run import ROBOTS
    return ROBOTS[p % 5], ARMS[p // 5 % 4]


def gender(person):
    """As the scene draws it: the second of its draws (card #411)."""
    from gymnasium.utils import seeding
    r = seeding.np_random(person)[0]
    r.uniform(0.025, 0.5)
    return str(r.choice(['male', 'female']))


_BUILT = [None]


def forget(sleeve):
    """Usual scenes stay in memory, one for each kind of person; another sleeve needs new ones."""
    from assistive_mujoco.envs.env import _MODEL_CACHE as cache
    from tools.tuned_script import run as script
    if _BUILT[0] != sleeve:
        cache.clear()
        script._ENVS.clear()
        _BUILT[0] = sleeve


class Person(VariantHuman):
    def __init__(self, live_joints, pose, person):
        super().__init__(live_joints, pose, BodySize(), {})
        self.person = person

    def _own(self, gender):
        arms, trunk, legs, neck, shoulders = body(self.person, gender)
        self.size = BodySize(shape='real', arms=arms, trunk=trunk, legs=legs, neck=neck, shoulders=shoulders)

    def add_to_scene(self, spec, gender):
        self._own(gender)
        super().add_to_scene(spec, gender)

    def bind(self, sim, gender):
        self._own(gender)
        super().bind(sim, gender)


def env_of(robot, cond, person):
    """The dressing scene of this robot and posture with this person's body."""
    from assistive_mujoco.envs.env import _MODEL_CACHE as cache
    from tools.dressing_path.run import CONDS
    from tools.generalization import motion, variants
    name = 'assistive_mujoco/Dressing%s-v0' % robot
    base = type((motion.make(name, 'move-') if CONDS[cond] is None else variants.make(name, *CONDS[cond][1:])).unwrapped)
    usual = base.make_human.__func__
    for k in [k for k in cache if k[1].startswith('Person')]:
        del cache[k]

    def make_human(cls, *a, **k):
        h = usual(cls, *a, **k)
        return Person(h.live_joints, h.pose, person)
    cls = type('Person%d' % person, (base,), {'make_human': classmethod(make_human), '__qualname__': 'Person%d_%s_%s' % (person, robot, cond), '__module__': __name__})
    return gym.wrappers.TimeLimit(cls(), max_episode_steps=200)
