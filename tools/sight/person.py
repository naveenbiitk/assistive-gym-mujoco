"""The gym's drinking task with people who have different faces and, for some, a head that turns during the drink."""
import mujoco
import numpy as np

from assistive_mujoco.core import contact
from assistive_mujoco.core.sim import Simulator
from assistive_mujoco.core.transforms import multiply_transforms
from assistive_mujoco.envs.mouth_task import HEAD_LIVE
from tools.drinking.grip import GripEnv
from tools.sight import faces


def hide_target(env):
    """The gym shows a green ball in the mouth. A camera must not see it."""
    m = env.sim.model
    m.geom_rgba[m.body_mocapid[m.geom_bodyid] == env.target_mocap, 3] = 0.0


def gym_heads(base):
    """``base`` with the gym's own two heads, which are not from the face model the robot knows."""

    class Env(base):
        def reset(self, *, seed=None, options=None):
            out = super().reset(seed=seed, options=options)
            hide_target(self)
            return out

    Env.__name__ = Env.__qualname__ = 'Seen' + base.__name__
    return Env


def with_faces(base):
    """``base`` (a drinking or feeding env) with a new head for every seed."""

    class Env(base):
        TURNS_HEAD = False

        def reset(self, *, seed=None, options=None):
            self.face = faces.Face(seed)
            out = super().reset(seed=seed, options=options)
            hide_target(self)
            m = self.sim.model
            if self.face.hair is not None:        # the gym has painted it like skin
                m.geom_rgba[mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_GEOM, 'human/head_hair'), :3] = self.face.hair_colour
            return out

        def model_variant(self, draws):
            variant = super().model_variant(draws)
            if self.TURNS_HEAD and variant is None:
                variant = HEAD_LIVE
                self.human = self._humans[variant]
            return variant

        def _simulator(self, gender, variant=None):
            """A model of its own for every person; only the last one is kept."""
            for sim in self._sims.values():
                getattr(sim, 'close', lambda: None)()
            for human in self._humans.values():
                human._posers = {}
            self._sims.clear()
            type(self)._face = self.face
            model = self.build_model(gender) if variant is None else self.build_model(gender, variant)
            sim = self._sims[gender if variant is None else (gender, variant)] = Simulator(
                model, self.time_step, (0.0, 0.0, self.gravity), self.n_substeps)
            return sim

        @classmethod
        def add_task_objects(cls, spec):
            super().add_task_objects(spec)
            faces.put_on(spec, cls._face)

        def pose_human(self, draws):
            super().pose_human(draws)
            self.head_rest, self.turn = None, None
            if self.TURNS_HEAD:
                self.turn = head_turn(self.face.seed, np.asarray(draws['head_angles'], float))

        def update_human_targets(self):
            """A person who turns the head once in the middle of the drink, and leaves it there."""
            if self.turn is not None:
                if self.head_rest is None:
                    self.head_rest = np.array(self.human.target_angles, float)
                start, seconds, by = self.turn
                u = np.clip((self.iteration * self.control_dt - start) / seconds, 0, 1)
                self.human.target_angles = self.head_rest + by * (0.5 - 0.5 * np.cos(np.pi * u))
                self.sim.data.ctrl[self.human.actuators] = self.human.target_angles
            super().update_human_targets()

        def update_targets(self):
            head = self.sim.body_pose(self.head_id)
            self.target_pos = multiply_transforms(*head, self.face.mouth, [1, 0, 0, 0])[0]
            self.sim.data.mocap_pos[self.target_mocap] = self.target_pos

    Env.__name__ = Env.__qualname__ = 'Faces' + base.__name__
    return Env


def head_turn(seed, angles):
    """(start in s, duration in s, change of the joints neck, nod, lean, turn in rad): 12 to 25 degrees to the side, a
    small nod with it, towards the middle for people who already look far to one side."""
    rng = np.random.default_rng([364, 2, seed])
    side = rng.uniform(12, 25) * rng.choice([-1, 1])
    if abs(np.degrees(angles[2]) + side) > 35:
        side = -side
    by = np.radians([0.0, rng.uniform(-6, 6), 0.0, side])
    return float(rng.uniform(7, 12)), float(rng.uniform(0.7, 1.5)), by


def turning(base):
    """``base`` with new heads, and a person who turns the head once in the middle of the drink."""
    return type('Turning' + base.__name__, (with_faces(base),), {'TURNS_HEAD': True})


FacesGripEnv = with_faces(GripEnv)
TurningGripEnv = turning(GripEnv)
