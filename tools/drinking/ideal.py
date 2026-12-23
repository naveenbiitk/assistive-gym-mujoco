"""The cup in an ideal hand: no robot, the cup goes exactly where it is told (card 360).

The person, the cup, the water and the counting are the gym's own; only the robot is taken out of the way (it
stays in the model, invisible and touching nothing). The cup is pulled to where it should be by a spring, so it
gives way when it touches the person, as a careful hand does.
"""
import mujoco
import numpy as np
from scipy.spatial.transform import Rotation

from assistive_mujoco.core.scene import attach_asset
from assistive_mujoco.envs.agents.tool import Cup
from assistive_mujoco.envs.drinking_envs import DrinkingJacoEnv
from tools.drinking.cups import RIM_HEIGHT, RIM_RADIUS, SlantedCup
from tools.drinking.way import Sips, cup_pose



class FreeCup(Cup):
    @classmethod
    def attach_to_robot(cls, spec, robot, task, hand=None):
        attach_asset(spec, cls.ASSET, cls.prefix, [-0.2, -0.5, 1.1], [1, 0, 0, 0], parent=spec.worldbody)
        cup = spec.body(cls.BODY)
        cup.add_freejoint(name='tool/free')
        cup.gravcomp = 1.0


class IdealHandEnv(DrinkingJacoEnv):
    tool_class = FreeCup

    @classmethod
    def finalize_task_model(cls, model):
        super().finalize_task_model(model)
        for g in range(model.ngeom):
            if model.body(model.geom_bodyid[g]).name.startswith('robot/'):
                model.geom_contype[g] = model.geom_conaffinity[g] = 0
                model.geom_rgba[g, 3] = 0

    # a hand that gives way: 1 cm at 10 N, 5.7 degrees at 1 N m; both without swinging
    STIFFNESS, TWIST = 1000.0, 10.0

    def place_task_objects(self, draws):
        m, d = self.sim.model, self.sim.data
        joint = mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_JOINT, 'tool/free')
        self.cup_q, self.cup_v = m.jnt_qposadr[joint], m.jnt_dofadr[joint]
        pos, quat = cup_pose(self.target_ee_pos + [0, 0.05, 0.05], np.array([0.0, 1.0, 0.0]), 0.0)
        d.qpos[self.cup_q:self.cup_q + 7] = np.r_[pos, quat]
        self.wanted = (pos, Rotation.from_quat(quat, scalar_first=True))
        self.path = None
        self.damping = 2 * (self.STIFFNESS * m.body_mass[self.tool_body]) ** 0.5
        self.twist_damping = 2 * (self.TWIST * m.body_inertia[self.tool_body].min()) ** 0.5
        self.sim.substep_hooks = [self.pull]
        self.pull()

    def pull(self):
        """The hand's force on the cup for the next physics step; between two control steps the place it wants moves
        evenly. Water is not compensated: the hand feels it."""
        m, d, body = self.sim.model, self.sim.data, self.tool_body
        speed = turning = np.zeros(3)
        if self.path is not None:
            p0, r0, step, turn = self.path
            self.path_t = min(1.0, self.path_t + 1.0 / self.sim.n_substeps)
            self.wanted = (p0 + step * self.path_t, Rotation.from_rotvec(turn * self.path_t) * r0)
            if self.path_t < 1.0:
                speed, turning = step / self.control_dt, turn / self.control_dt
        q, v = d.qpos[self.cup_q:self.cup_q + 7], d.qvel[self.cup_v:self.cup_v + 6]
        now = Rotation.from_quat(q[3:], scalar_first=True)
        force = self.STIFFNESS * (self.wanted[0] - q[:3]) + self.damping * (speed - v[:3])
        torque = (self.TWIST * (self.wanted[1] * now.inv()).as_rotvec()
                  + self.twist_damping * (turning - now.apply(v[3:])))
        d.xfrc_applied[body, :3], d.xfrc_applied[body, 3:] = force, torque

    def lead(self, pos, quat):
        """Where the hand wants the cup at the end of the next control step."""
        p0, r0 = self.wanted
        r1 = Rotation.from_quat(quat, scalar_first=True)
        self.path = (p0, r0, np.asarray(pos) - p0, (r1 * r0.inv()).as_rotvec())
        self.path_t = 0.0


class FreeSlantedCup(FreeCup, SlantedCup):
    SIDE = (0.0, 0.0, -1.0)       # opposite the pouring lip (``cup_pose``)

    @classmethod
    def attach_to_robot(cls, spec, robot, task, hand=None):
        FreeCup.attach_to_robot.__func__(cls, spec, robot, task, hand)
        cls.carve(spec)


class IdealHandSlantedCupEnv(IdealHandEnv):
    tool_class = FreeSlantedCup


class Hand:
    """The ideal hand follows :class:`Sips`."""

    def __init__(self, env, **kw):
        self.env = env
        pos, turned = env.wanted
        lip = pos + RIM_HEIGHT * turned.apply([0, 1, 0]) + RIM_RADIUS * np.array([0, 1.0, 0])
        self.way = Sips(env, lip, [0, 1.0, 0], **kw)

    def __call__(self):
        self.env.lead(*cup_pose(*self.way.next()))
        return np.zeros(self.env.action_robot_len)
