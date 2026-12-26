"""The person and the gown together (hub card #425): both arms live, held forward and nearly level as in cards #359 and #407, on the body with real legs.

Kinds of people: 'usual', the gown's people of card #407 (height 0.92 to 1.08, thickness 0.90 to 1.15 times the gym's); 'real', arms, trunk, legs, neck and shoulders of US adults
from their tables (tools/hoop_off/sizes.py) with the same heights and postures. Sex and impairment are the scene's own draw from the same number.
"""
import numpy as np

from assistive_mujoco.envs.agents.furniture import Wheelchair
from assistive_mujoco.envs.dressing import LEFT_ARM_JOINTS
from assistive_mujoco.envs.human_creation import PREFIX as HUMAN, BodySize, body_name
from assistive_mujoco.envs.human_params import DRESSING_POSE, RIGHT_ARM_JOINTS
from tools.cotton_gown.scene import CottonGown
from tools.generalization.variants import VariantHuman, scaled_mass
from tools.gown.people import person_of, pose_of
from tools.gown.scene import GownEnv, both_arms
from tools.hoop_off import sizes

LOCKED = {*range(500000, 500300), *range(620000, 620300)}       # the paper's final test
SIZES, ROOM = (1.0, 1.2), 2.2                                   # times the usual armhole of 11 cm radius, and the armhole's radius over the arm's that is asked for (card #421)

# Gowns that are sold (card #457), by the maker's data sheets (Interweave Textiles, 50/50 polycotton): "one size", a standard large that fits most adults: hem 155 cm around, cuff 48; 4XL: hem 180, cuff 56. The armholes are in no data sheet: ours, 1.2 and 1.4 times 69 cm around
SOLD = {'standard large': dict(wide=1.2, front=1.27, rear=1.27, cuff=0.0764), '4XL': dict(wide=1.4, front=1.475, rear=1.475, cuff=0.089)}
THICK = 0.0557                                                  # m, 35 cm around: from here on 4XL


def sold_for(radius):
    """Which of the gowns that are sold: by the tape measure round the upper arm."""
    return '4XL' if radius >= THICK - 1e-4 else 'standard large'


class Person(VariantHuman):
    def __init__(self, number, kind, pose):
        left, right, self.tall, self.thick = person_of(number, pose)
        super().__init__(LEFT_ARM_JOINTS + RIGHT_ARM_JOINTS, both_arms(left, right), BodySize(), {})
        self.number, self.kind = number, kind

    def _own(self, gender):
        if self.kind == 'real':
            arms, trunk, legs, neck, shoulders = sizes.body(self.number, gender)
            self.size = BodySize(shape='real', height_scale=self.tall, arms=arms, trunk=trunk, legs=legs, neck=neck, shoulders=shoulders)
        else:
            self.size = BodySize(mass=scaled_mass(gender, self.tall, self.thick), radius_scale=self.thick, height_scale=self.tall, shape='real')

    def add_to_scene(self, spec, gender):
        self._own(gender)
        super().add_to_scene(spec, gender)

    def bind(self, sim, gender):
        self._own(gender)
        super().bind(sim, gender)


def arm_radius(number, kind, gender):
    """m, as a tape measure gives it."""
    return sizes.ARM[gender] / (200 * np.pi) * (sizes.body(number, gender)[0] if kind == 'real' else person_of(number)[3])


def size_for(radius):
    return next((s for s in SIZES if 0.11 * s >= ROOM * radius), SIZES[-1])


class Scene(GownEnv):
    """What stays the same for everybody; ``scene_of`` makes one for each person."""
    WHO, WIDE, FRONT, BACK, LINING, CUFF, FABRIC, ARMS = None, 1.0, None, None, 0.0, None, 'cotton', None

    @classmethod
    def make_human(cls):
        return Person(*cls.WHO)

    @classmethod
    def add_task_objects(cls, spec):
        g = CottonGown(cls.FABRIC, cls.WIDE, cls.FRONT, cls.BACK, cls.LINING, cls.CUFF)
        if cls.ARMS is None:
            g.add_hands(spec)
        else:
            cls.ARMS(spec, g)
        g.add_cloth(spec)
        g.add_neck(spec, body_name('neck'))
        for b in spec.bodies:
            if b.name.startswith((HUMAN, Wheelchair.prefix)):
                for x in b.geoms:
                    if x.contype or x.conaffinity:
                        x.contype |= 4                          # the cloth feels them
        spare = [x for b in spec.bodies if b.name.startswith('robot/') for x in b.geoms]
        assert spare
        for x in spare:                                         # the scene's own robot isn't used, and stands where the left arm of ours works
            x.contype = x.conaffinity = 0
            x.rgba = [0, 0, 0, 0]

    def _resolve_ids(self):
        super(GownEnv, self)._resolve_ids()
        self.gown = CottonGown(self.FABRIC, self.WIDE, self.FRONT, self.BACK, self.LINING, self.CUFF)
        self.gown.bind(self.sim)


def scene_of(number, kind='usual', pose='level', wide=1.0, fabric='cotton', arms=None, front=None, back=None, lining=0.0, cuff=None):
    assert number not in LOCKED, 'locked for the final test'
    name = 'Cotton_%d_%s_%s_%g_%g_%g_%g_%g' % (number, kind, pose, wide, front or wide, back or wide, lining, cuff or 0)
    return type(name, (Scene,), dict(WHO=(number, kind, pose), WIDE=wide, FRONT=front, BACK=back, LINING=lining, CUFF=cuff, FABRIC=fabric, ARMS=arms, __module__=__name__, __qualname__=name))


class Alone(Scene):
    """The person in the chair, without gown and tools."""

    @classmethod
    def add_task_objects(cls, spec):
        pass

    def _resolve_ids(self):
        super(GownEnv, self)._resolve_ids()


def at_rest(number, kind, pose, seconds=3.0):
    """Where the person's joints are after sitting for so long. A thick person starts partly inside the chair or the trunk and is pushed out by up to 10 cm: that has to be over before a robot looks (cards #421, #424)."""
    e = type('Alone_%d_%s_%s' % (number, kind, pose), (Alone,), dict(WHO=(number, kind, pose), __module__=__name__))()
    e.reset(seed=number)
    for _ in range(round(10 * seconds)):
        e.update_human_targets()
        e.sim.step()
    m, d = e.sim.model, e.sim.data
    ends = np.append(m.jnt_qposadr, m.nq)
    return {m.joint(j).name: d.qpos[ends[j]:ends[j + 1]].copy() for j in range(m.njnt) if m.joint(j).name.startswith(HUMAN)}
