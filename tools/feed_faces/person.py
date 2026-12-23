"""The gym's feeding task with people whose mouth works (``mouth.py``), and food that is only eaten once it is in it."""
import mujoco
import numpy as np

from assistive_mujoco.core.sim import Simulator
from assistive_mujoco.core.transforms import multiply_transforms
from assistive_mujoco.envs.mouth_task import MOUTH_RADIUS
from tools.feed_faces.mouth import Eater, Mouth, eater, finalize, put_on


def spoon_front(env):
    """The spoon's front end (world)."""
    d, s = env.sim.data, env.tool_tip_site
    return d.site_xpos[s] + d.site_xmat[s].reshape(3, 3) @ env.SPOON_FRONT


def with_mouths(base):
    class Env(base):
        SPOON_FRONT = np.array([0.0, base.tool_class.RIM - 0.002, -base.tool_class.FRONT])      # in the spoon's own frame
        TIME_STEP, N_SUBSTEPS = 0.005, 20                       # finer than the gym's, for thin things between lips
        WAY = {}                                                # changes to how the person eats, for checks
        EATER = Eater                                           # how the person moves the mouth (card 399 has others)

        def reset(self, *, seed=None, options=None):
            self.face = Mouth(seed)
            self.way = {**eater(seed), **self.WAY}
            self.eater = None
            out = super().reset(seed=seed, options=options)
            m = self.sim.model
            m.geom_rgba[m.body_mocapid[m.geom_bodyid] == self.target_mocap, 3] = 0.0
            if self.face.hair is not None:
                m.geom_rgba[mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_GEOM, 'human/head_hair'), :3] = self.face.hair_colour
            colour = m.geom_rgba[next(g for g in self.human.visual_geoms if m.geom_group[g] == 1)]
            m.skin_rgba[mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_SKIN, 'person_skin')] = colour
            if 'stiff' in self.way:                                 # a check: lips that give way less
                for side in ('upper', 'lower'):
                    for i in range(5):
                        for k in 'xy':
                            j = mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_JOINT, 'human/j_%s_%d_%s' % (side, i, k))
                            m.jnt_stiffness[j] *= self.way['stiff']
                            m.dof_damping[m.jnt_dofadr[j]] *= np.sqrt(self.way['stiff'])
            self.eater = self.EATER(self.sim, self.face, self.way, self.head_id)
            self.near = np.zeros(self.particles.count, bool)    # by the gym's rule
            return out

        def _simulator(self, gender, variant=None):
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
            put_on(spec, cls._face)

        @classmethod
        def finalize_task_model(cls, model):
            super().finalize_task_model(model)
            finalize(model)

        def update_targets(self):
            head = self.sim.body_pose(self.head_id)
            self.target_pos = multiply_transforms(*head, self.face.mouth, [1, 0, 0, 0])[0]
            self.sim.data.mocap_pos[self.target_mocap] = self.target_pos

        def take_step(self, action):
            self.eater.step(spoon_front(self), self.control_dt)
            return super().take_step(action)

        def particle_events(self):
            """Nothing is taken away: food counts when it lies in the mouth. The gym's own rule is noted beside it."""
            self.sim.kinematics()
            p = self.particles.positions()
            self.near |= np.linalg.norm(p - self.target_pos, axis=1) < MOUTH_RADIUS
            self.task_success = int(self.eater.inside(p).sum())
            return 0.0, [], 0.0

    Env.__name__ = Env.__qualname__ = 'Mouth' + base.__name__
    return Env
