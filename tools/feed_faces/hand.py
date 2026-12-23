"""An ideal hand gives the bite: the spoon moves by itself, held softly, no robot (card 374).

The scene is the gym's, as a feeding robot would find it after the reset (person, head, spoon, settled food), without the robot.
"""
import mujoco
import numpy as np
from scipy.spatial.transform import Rotation

from assistive_mujoco.core import contact, scene
from assistive_mujoco.core.sim import Simulator
from assistive_mujoco.envs.agents.furniture import Wheelchair
from assistive_mujoco.envs.agents.tool import Spoon
from assistive_mujoco.envs.feeding import FeedingEnv
from assistive_mujoco.envs.mouth_task import HEAD_JOINTS, HEAD_LIVE, MOUTH_RADIUS, TARGET_BODY
from tools.feed_faces.bite import Smooth, steer
from tools.feed_faces.mouth import put_on
from tools.feeding_ladder.spoon_only import SpoonOnly


STIFF, DAMP = 12.0, 0.03          # 1/s towards its place; s in which it takes up the wanted speed


class Hand(SpoonOnly):
    """``SpoonOnly`` (gym PR 31) with a person whose mouth works, and a hand that follows a smooth path 50 times a second."""
    STEP = 4                      # physics steps
    ALONG = 0.0                   # N/m: 0: soft in every direction alike; else this stiff along the handle, damped (card 399)

    def build_for(self, src, human):
        spec = scene.new_world(src.TIME_STEP, (0, 0, FeedingEnv.GRAVITY), name='hand')
        scene.add_floor(spec)
        spec.worldbody.add_light(pos=[0, -1, 3], dir=[0, 0.3, -1], diffuse=[0.8, 0.8, 0.8])
        Wheelchair.add_to_scene(spec, arm_mount=False)
        human.add_to_scene(spec, src.gender)
        tool = src.tool_class
        scene.attach_asset(spec, tool.ASSET, tool.prefix, (0, 0, 3))
        if hasattr(tool, 'shape'):
            tool.shape(spec)
        spoon = spec.body(tool.BODY)
        spoon.add_freejoint(name='spoon_free')
        spoon.gravcomp = 1.0
        FeedingEnv.add_task_objects(spec)
        put_on(spec, src.face)
        model = spec.compile()
        contact.apply(model)
        type(src).finalize_task_model(model)
        return model

    def reset_from(self, src):
        human = FeedingEnv.make_human(HEAD_JOINTS if src.impairment == 'tremor' else ())
        sim = Simulator(self.build_for(src, human), src.TIME_STEP, (0, 0, FeedingEnv.GRAVITY), self.STEP)
        self._sims = {(src.gender, HEAD_LIVE if src.impairment == 'tremor' else None): (sim, human, src.tool_class(), FeedingEnv.make_particles())}
        self.face, self.way = src.face, src.way
        self.eater = src.EATER(sim, src.face, src.way, mujoco.mj_name2id(sim.model, mujoco.mjtObj.mjOBJ_BODY, 'human/head'))
        self.near, self.SPOON_FRONT = np.zeros(self.PARTICLE_COUNT, bool), src.SPOON_FRONT
        super().reset_from(src)
        m = sim.model
        m.geom_rgba[m.body_mocapid[m.geom_bodyid] == self.target_mocap, 3] = 0.0
        self.level(src)

    def level(self, src):
        """The hand holds the spoon level at the start and the food is put on it there (a robot's spoon starts a little tilted)."""
        d, m = self.sim.data, self.sim.model
        p, R = self.spoon_pose()
        h = R.as_matrix()[:, 2] * [1, 1, 0]
        h /= np.linalg.norm(h)
        R = np.column_stack([np.cross([0, 0, 1.0], h), [0, 0, 1.0], h])
        q = m.jnt_qposadr[mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_JOINT, 'spoon_free')]
        site = m.site_pos[self.tool.tip_site]
        turn = np.zeros(4)
        S = np.zeros(9)
        mujoco.mju_quat2Mat(S, m.site_quat[self.tool.tip_site])
        body = R @ S.reshape(3, 3).T
        mujoco.mju_mat2Quat(turn, body.ravel())
        d.qpos[q:q + 7] = np.r_[p - body @ site, turn]
        d.qvel[:] = 0
        self.sim.forward()
        food = src.food_on(self.particles.radius, *self.sim.site_pose(self.tool.tip_site)[:1], R)
        for k, x in enumerate(food):
            a = self.particles.qadr[k]
            d.qpos[a:a + 7] = np.r_[x, 1, 0, 0, 0]
        self.sim.forward()
        self.path = Smooth(p, R, 0.5)
        for _ in range(25):                                     # it settles
            self.follow(p, np.zeros(3), R)

    def front(self):
        p, R = self.spoon_pose()
        return p + R.apply(self.SPOON_FRONT)

    def update_targets(self):
        d = self.sim.data
        self.target_pos = d.xpos[self.head_id] + d.xmat[self.head_id].reshape(3, 3) @ self.face.mouth

    def particle_events(self):
        self.sim.kinematics()
        p = self.particles.positions()
        self.near |= np.linalg.norm(p - self.target_pos, axis=1) < MOUTH_RADIUS
        self.task_success = int(self.eater.inside(p).sum())
        return 0.0, [], 0.0

    def follow(self, goal, speed, R, most=5.0, twist=0.2):
        """One step: the hand pushes the spoon to ``goal`` (m, world) moving at ``speed`` and turned to ``R``, with limited force."""
        d, m, body, v0 = self.sim.data, self.sim.model, self.tool.body, self.vadr
        capped = lambda v, most: v * min(1.0, most / max(np.linalg.norm(v), 1e-12))
        want, inertia = Rotation.from_matrix(R), Rotation.from_quat(np.roll(m.body_iquat[body], -1))

        def drive():
            tip, rot = self.spoon_pose()
            v = capped(speed + STIFF * (goal - tip), 0.3)
            w = capped(STIFF * (want * rot.inv()).as_rotvec(), 1.0)
            force = m.body_mass[body] * (v - d.qvel[v0:v0 + 3]) / DAMP
            if self.ALONG:
                h = rot.as_matrix()[:, 2]
                pull = self.ALONG * (goal - tip) @ h + 2 * np.sqrt(self.ALONG * m.body_mass[body]) * (speed - d.qvel[v0:v0 + 3]) @ h
                force += (pull - force @ h) * h
            d.xfrc_applied[body, :3] = capped(force, most)
            local = rot.inv().apply(w) - d.qvel[v0 + 3:v0 + 6]
            torque = rot.apply(inertia.apply(m.body_inertia[body] * inertia.inv().apply(local)) / DAMP)
            d.xfrc_applied[body, 3:] = capped(torque, twist)

        def after():
            self.touched()
            drive()

        if self.impairment == 'tremor':
            self.human.drive_tremor(int(round(d.time / 0.1)))       # the gym's tremor: ten times a second
        drive()
        self.sim.on_substep = after
        self.sim.step()
        self.sim.on_substep = None
        self.update_targets()
        self.particle_events()

    def touched(self):
        """Hook: called after every physics step."""

    def move(self, bite):
        """One step of the person and of the hand that follows ``bite``."""
        dt = self.sim.control_dt
        self.eater.step(self.front(), dt)
        self.follow(*steer(bite, self.path, self.sim.data.time, dt, self.spoon_pose()[0]))
