"""The gym's drinking task with people who have different faces and, for some, a head that turns during the drink."""
import mujoco
import numpy as np

from assistive_mujoco.core import contact
from assistive_mujoco.core.sim import Simulator
from assistive_mujoco.core.transforms import multiply_transforms
from assistive_mujoco.envs.mouth_task import HEAD_LIVE
from tools.drinking.grip import GripEnv
from tools.sight import faces


def with_faces(base):
    """``base`` (a drinking or feeding env) with a new head for every seed."""

    class Env(base):
        MAKE_HEAD_LIVE = False

        def reset(self, *, seed=None, options=None):
            self.face = faces.Face(seed)
            out = super().reset(seed=seed, options=options)
            m = self.sim.model                    # the gym's green ball in the mouth: a camera must not see it
            m.geom_rgba[m.body_mocapid[m.geom_bodyid] == self.target_mocap, 3] = 0.0
            return out

        def model_variant(self, draws):
            variant = super().model_variant(draws)
            if self.MAKE_HEAD_LIVE and variant is None:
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

        def update_targets(self):
            head = self.sim.body_pose(self.head_id)
            self.target_pos = multiply_transforms(*head, self.face.mouth, [1, 0, 0, 0])[0]
            self.sim.data.mocap_pos[self.target_mocap] = self.target_pos

    Env.__name__ = Env.__qualname__ = 'Faces' + base.__name__
    return Env


FacesGripEnv = with_faces(GripEnv)
