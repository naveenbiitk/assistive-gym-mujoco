"""Feeding without a robot: a free spoon, held by a compliant weld, on the scenes the robots get.

Step 1 of the feeding ladder (robot-free, then a scripted robot, no learning). A normal Feeding env is
reset with a seed; the person, head pose, spoon pose and settled food are then copied into a scene that has
no robot. The spoon is a free body moved by a hand that is a velocity servo with a capped force and torque. Food, spill and success rules are the env's
own code (``MouthTaskEnv.particle_events``).
"""
import numpy as np
import mujoco
from scipy.spatial.transform import Rotation

from assistive_mujoco.core import contact, scene
from assistive_mujoco.core.sim import Simulator
from assistive_mujoco.envs.agents.furniture import Wheelchair
from assistive_mujoco.envs.agents.tool import Spoon
from assistive_mujoco.envs.feeding import FeedingEnv
from assistive_mujoco.envs.mouth_task import HEAD_JOINTS, HEAD_LIVE, TARGET_BODY, MouthTaskEnv

MAX_FORCE = 5.0            # N the hand may apply to the 1 kg spoon
MAX_TORQUE = 0.2           # N m
GAIN = 8.0                 # 1/s: commanded velocity per metre (or rad) of error
MAX_TURN = 1.0             # rad/s


class SpoonOnly:
    MOUTH_REWARD, SPILL_PENALTY = FeedingEnv.MOUTH_REWARD, FeedingEnv.SPILL_PENALTY
    PARTICLE_COUNT = FeedingEnv.PARTICLE_COUNT
    EPISODE_STEPS = FeedingEnv.EPISODE_STEPS
    in_tool = MouthTaskEnv.in_tool
    far_from_tool = MouthTaskEnv.far_from_tool
    particle_events = MouthTaskEnv.particle_events
    update_targets = MouthTaskEnv.update_targets

    def __init__(self):
        self._sims = {}

    @staticmethod
    def build(gender, human):
        spec = scene.new_world(FeedingEnv.TIME_STEP, (0, 0, FeedingEnv.GRAVITY), name='spoon_only_' + gender)
        scene.add_floor(spec)
        spec.worldbody.add_light(pos=[0, -1, 3], dir=[0, 0.3, -1], diffuse=[0.8, 0.8, 0.8])
        Wheelchair.add_to_scene(spec, arm_mount=False)
        human.add_to_scene(spec, gender)
        scene.attach_asset(spec, Spoon.ASSET, Spoon.prefix, (0, 0, 3))
        spoon = spec.body(Spoon.BODY)
        spoon.add_freejoint(name='spoon_free')
        spoon.gravcomp = 1.0
        FeedingEnv.add_task_objects(spec)
        model = spec.compile()
        contact.apply(model)
        FeedingEnv.finalize_task_model(model)
        return model

    def reset_from(self, src):
        """Copy the scene ``src`` (a Feeding env just reset) without its robot."""
        self.gender, self.impairment = src.gender, src.impairment
        variant = HEAD_LIVE if self.impairment == 'tremor' else None
        key = (self.gender, variant)
        if key not in self._sims:
            human = FeedingEnv.make_human(HEAD_JOINTS if variant else ())
            sim = Simulator(self.build(self.gender, human), FeedingEnv.TIME_STEP, (0, 0, FeedingEnv.GRAVITY),
                            FeedingEnv.N_SUBSTEPS)
            self._sims[key] = (sim, human, Spoon(), FeedingEnv.make_particles())
        self.sim, self.human, self.tool, self.particles = self._sims[key]
        sim, m = self.sim, self.sim.model
        d = sim.data
        self.human.bind(sim, self.gender)
        self.tool.bind(sim)
        self.particles.bind(sim)
        sim.reset()
        draws = src.human_draws
        angles = dict(zip(HEAD_JOINTS[1:], np.asarray(draws['head_angles'], dtype=float)))
        tremors = draws['tremors'] if self.impairment == 'tremor' else np.zeros(len(self.human.live_joints))
        self.human.setup_joints(draws['limit_scale'], self.impairment, tremors, angles)
        d.qpos[self.human.qadr] = src.sim.data.qpos[src.human.qadr]
        if len(self.human.actuators):
            sim.set_servos(self.human.actuators, *src.human_servo_settings(draws['strength']))
        self.head_id, self.human_geoms = self.human.head_id, self.human.geoms
        self.tool_geoms = self.tool.geoms
        self.tool_geom_ids = np.array(sorted(self.tool.geoms), dtype=int)
        self.target_mocap = m.body_mocapid[mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_BODY, TARGET_BODY)]
        joint = mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_JOINT, 'spoon_free')
        q, self.vadr = m.jnt_qposadr[joint], m.jnt_dofadr[joint]
        s = src.sim.data
        d.qpos[q:q + 3], d.qpos[q + 3:q + 7] = s.xpos[src.tool_body], s.xquat[src.tool_body]
        self.particles.reset()
        for k in range(self.particles.count):
            a, b = self.particles.qadr[k], src.particles.qadr[k]
            d.qpos[a:a + 7] = s.qpos[b:b + 7]
        self.np_random = src.np_random
        self.task_success, self.iteration = 0, 0
        self.particles_in_play = list(range(self.particles.count))
        self.particles_active = list(range(self.particles.count))
        sim.forward()
        self.update_targets()
        self.start_target_gap = float(np.linalg.norm(self.target_pos - src.target_pos))

    # what a planner may read: the same quantities a robot env gives
    def spoon_pose(self):
        d, site = self.sim.data, self.tool.tip_site
        return d.site_xpos[site].copy(), Rotation.from_matrix(d.site_xmat[site].reshape(3, 3).copy())

    def tool_force(self):
        return float(sum(f for _, _, _, f in self.sim.contacts(self.tool_geoms, self.human_geoms)))

    def step(self, goal, rotation, speed):
        """One control step: the hand drives the spoon towards ``goal`` (m, world) and ``rotation`` at up to
        ``speed`` m/s. Returns the tool's force on the person (N): at the end of the step, as the envs report it,
        and the largest over the physics steps."""
        d, m, body, v0 = self.sim.data, self.sim.model, self.tool.body, self.vadr
        self.iteration += 1
        tau = 2 * self.sim.timestep
        forces = []

        def capped(v, limit):
            return v * min(1.0, limit / max(np.linalg.norm(v), 1e-12))

        def drive():
            tip, rot = self.spoon_pose()
            v = capped(GAIN * (goal - tip), speed)
            w = capped(GAIN * (rotation * rot.inv()).as_rotvec(), MAX_TURN)
            d.xfrc_applied[body, :3] = capped(m.body_mass[body] * (v - d.qvel[v0:v0 + 3]) / tau, MAX_FORCE)
            local = rot.inv().apply(w) - d.qvel[v0 + 3:v0 + 6]            # a free joint's spin is in the body frame
            torque = rot.apply(inertia.apply(m.body_inertia[body] * inertia.inv().apply(local)) / tau)
            d.xfrc_applied[body, 3:] = capped(torque, MAX_TORQUE)

        inertia = Rotation.from_quat(np.roll(m.body_iquat[body], -1))

        def after():
            forces.append(self.tool_force())
            drive()

        if self.impairment == 'tremor':
            self.human.drive_tremor(self.iteration)
        drive()
        self.sim.on_substep = after
        self.sim.step()
        self.sim.on_substep = None
        self.update_targets()
        end = self.tool_force()
        self.particle_events()
        return end, max(forces)
