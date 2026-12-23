"""The Jaco holds the cup with its own three fingers (card 360).

In the gym the cup is welded to the hand and the fingers are fixed. Here the fingers are driven and the cup is a
free body: nothing but the fingers and the palm holds it, it has the weight of a plastic cup and can slip, turn or
fall. Hand and cup have the gym's own low friction (0.25 for everything in its scene).
"""
from dataclasses import dataclass

import mujoco
import numpy as np

from assistive_mujoco.core.scene import attach_asset, freeze_joints
from assistive_mujoco.envs.agents.jaco import Jaco
from assistive_mujoco.envs.drinking_envs import DrinkingJacoEnv
from tools.drinking.cups import SlantedCup

TIPS = ['j2s7s300_joint_finger_tip_%d' % i for i in (1, 2, 3)]
CUP_KG = 0.12                 # a plastic cup of this size; the gym's weighs 1 kg and has its weight taken away
FINGER_NM, TIP_NM = 0.8, 0.4  # N m at the base and at the tip joint of every finger


class GrippingJaco(Jaco):
    """The Jaco with its three fingers driven."""

    def add_to_scene(self, spec, task, base_pos, base_quat):
        attach_asset(spec, self.asset, self.prefix, base_pos, base_quat)
        stack = [spec.body(self.n(self.base_body))]
        while stack:
            b = stack.pop()
            b.gravcomp = 1.0
            stack.extend(b.bodies)
        for name in self.arm_joints:
            joint = spec.joint(self.n(name))
            act = spec.add_actuator(name=self.n('servo_' + name), target=self.n(name), trntype=mujoco.mjtTrn.mjTRN_JOINT)
            act.set_to_position(kp=1.0, kv=1.0)
            act.ctrlrange = list(joint.range)
            act.ctrllimited = mujoco.mjtLimited.mjLIMITED_TRUE
            act.forcerange = [-self.motor_force_limit, self.motor_force_limit]
            act.forcelimited = mujoco.mjtLimited.mjLIMITED_TRUE
        for i in (1, 2, 3):           # the finger tips bend too (Kinova's j2s7s300_joint_finger_tip_1..3), about the same axis
            spec.body(self.n('j2s7s300_link_finger_tip_%d' % i)).add_joint(
                name=self.n(TIPS[i - 1]), type=mujoco.mjtJoint.mjJNT_HINGE, axis=[0, 0, 1], range=[0, 2],
                limited=mujoco.mjtLimited.mjLIMITED_TRUE)
        for name in self.gripper_joints + TIPS:
            joint = spec.joint(self.n(name))
            joint.damping[0], joint.armature = 0.05, 0.002
            act = spec.add_actuator(name=self.n('finger_' + name), target=self.n(name), trntype=mujoco.mjtTrn.mjTRN_JOINT)
            act.set_to_motor()


class HeldCup(SlantedCup):
    @classmethod
    def attach_to_robot(cls, spec, robot, task, hand=None):
        attach_asset(spec, cls.ASSET, cls.prefix, [-0.2, -0.5, 1.1], [1, 0, 0, 0], parent=spec.worldbody)
        cls.carve(spec)
        cup = spec.body(cls.BODY)
        cup.add_freejoint(name='tool/free')
        cup.mass, cup.inertia = CUP_KG, np.array(cup.inertia) * CUP_KG
        weld = spec.add_equality(name='tool/weld', type=mujoco.mjtEq.mjEQ_WELD, objtype=mujoco.mjtObj.mjOBJ_BODY,
                                 name1=robot.n(robot.tool_body), name2=cls.BODY)
        pos, quat = robot.tool_pose_in_body(task)
        weld.data[:11] = [0, 0, 0, *pos, *quat, 1.0]
        for finger in ('finger_1', 'finger_2', 'finger_3', 'finger_tip_1', 'finger_tip_2', 'finger_tip_3'):
            for g in spec.body(robot.n('j2s7s300_link_' + finger)).geoms:
                if g.contype:
                    g.condim, g.priority = 4, 1
        for g in spec.body(robot.n('j2s7s300_link_7')).geoms:         # the palm, which the fingers pull the cup against
            if g.contype:
                g.condim, g.priority = 4, 1


class GripEnv(DrinkingJacoEnv):
    """Drinking with the Jaco and the slanted cup, the cup held by the fingers."""
    robot_class = GrippingJaco
    tool_class = HeldCup
    FRICTION = None               # between hand and cup, to try another one; None: the gym's 0.25
    KG = None                     # another weight of the cup; None: CUP_KG

    @classmethod
    def finalize_task_model(cls, model):
        super().finalize_task_model(model)
        model.opt.impratio = 10.0                 # friction as stiff as the push, so that a held thing does not creep
        body = lambda n: mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, n)
        if cls.FRICTION is not None:
            n = cls.robot_class.prefix + 'j2s7s300_link_'
            hand = [body(n + part) for part in ('7', 'finger_1', 'finger_2', 'finger_3', 'finger_tip_1', 'finger_tip_2', 'finger_tip_3')]
            model.geom_friction[np.isin(model.geom_bodyid, hand), 0] = cls.FRICTION
        if cls.KG is not None:
            cup = body(HeldCup.BODY)
            model.body_inertia[cup] *= cls.KG / model.body_mass[cup]
            model.body_mass[cup] = cls.KG
            mujoco.mj_setConst(model, mujoco.MjData(model))

    def place_task_objects(self, draws):
        """Close the fingers round the cup while something else still holds it; then let go of it for good."""
        m, d = self.sim.model, self.sim.data
        name = lambda kind, n: mujoco.mj_name2id(m, kind, n)
        J, A = mujoco.mjtObj.mjOBJ_JOINT, mujoco.mjtObj.mjOBJ_ACTUATOR
        joints = self.robot.gripper_joints + TIPS
        self.fingers = np.array([name(A, self.robot.n('finger_' + j)) for j in joints])
        finger_q = np.array([m.jnt_qposadr[name(J, self.robot.n(j))] for j in joints])
        free = name(J, 'tool/free')
        hand = name(mujoco.mjtObj.mjOBJ_BODY, self.robot.n(self.robot.tool_body))
        weld = name(mujoco.mjtObj.mjOBJ_EQUALITY, 'tool/weld')
        d.qpos[finger_q] = [0.3] * 3 + [0.1] * 3
        mujoco.mj_kinematics(m, d)
        pos, quat = self.robot.tool_pose_in_body(self.task)
        R = d.xmat[hand].reshape(3, 3)
        q = np.zeros(4)
        mujoco.mju_mulQuat(q, d.xquat[hand], np.asarray(quat, dtype=float))
        a = m.jnt_qposadr[free]
        d.qpos[a:a + 7] = np.r_[d.xpos[hand] + R @ pos, q]
        d.eq_active[weld] = 1
        self.start_servos(draws['strength'])
        d.ctrl[self.fingers] = [FINGER_NM] * 3 + [TIP_NM] * 3
        for _ in range(10):
            self.sim.step()
        d.eq_active[weld] = 0
        self.fingers_closed = d.qpos[finger_q].copy()
