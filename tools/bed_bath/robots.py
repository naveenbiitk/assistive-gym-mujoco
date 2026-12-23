"""Two KUKA LBR iiwa 14 arms beside the bed take the place of the ideal hands (card #362).

Same plan, same gripper, same cuff as in ``hands.py``. What changes: the gripper and the cuff sit on the flanges of two real arms, which have their real reach, joint
ranges, joint speeds and motor torques, stand on the floor, and must not press on the person with any of their links. Why this arm: holding a limp arm up takes 40 to 60 N
at the hand, more than a Franka Panda (3 kg) or a Sawyer (4 kg) may carry; this one carries 14 kg, reaches 0.82 m, feels the load in every joint, and there is a version
of it for medical use.
"""
import math

import mujoco
import numpy as np

import arm
import hands
import hug
from hands import TICK, ease
from scene import EDGE, PREFIX, Bath

STIFF = np.array([4000, 4000, 3000, 3000, 2000, 1000, 1000.0])         # Nm/rad: the joints' position control
INERTIA = np.array([4.0, 4.0, 1.5, 1.5, 0.3, 0.15, 0.05])              # kg m2, roughly what each joint moves
ROTOR = 0.05                                                           # kg m2
CAREFUL = 0.8                                                          # of the joints' top speeds
PAYLOAD = 1.2                                                          # kg: the gripper's motor, force sensor and mount; and the cuff's
WASH = dict(base=(-0.79, 0.29, 0.21), long=0.065, rest=(0, 0.07, 0, -1.5, 0, 0.7, 0))
HOLD = dict(base=(-0.95, 1.05, 0.40), long=0.10, down=(0.3, -0.3, -1.0), rest=(0, 0.6, 0, -1.5, 0, 0.7, 0))
UPRIGHT = np.array([[0, 0, 1], [1, 0, 0], [0, 1.0, 0]])                # the gripper on the flange: its y (towards the limb) is the flange's z


class Robot:
    """One arm on its pedestal: turns the place that its tool should have into joint angles, 100 times a second, and lets the joints' motors follow."""

    def __init__(self, name, base, long, turn, rest, spin=False):
        self.name, self.base, self.long, self.turn, self.spin = name, np.array(base), long, np.asarray(turn), spin
        yaw = math.atan2(0.30 - base[1], -0.45 - base[0])
        self.B = np.array([[math.cos(yaw), -math.sin(yaw), 0], [math.sin(yaw), math.cos(yaw), 0], [0, 0, 1]])
        self.rest = np.array(rest, float)
        self.k = arm.Kinematics(long, turn)

    def build(self, s):
        x, y, z = self.base
        s.worldbody.add_geom(name=self.name + '_stand', type=mujoco.mjtGeom.mjGEOM_CYLINDER, pos=[x, y, z / 2], size=[0.11, z / 2, 0], rgba=[0.75, 0.77, 0.80, 1], contype=0, conaffinity=0)
        f = s.worldbody.add_frame(pos=self.base, quat=hands.quat(self.B))
        child = arm.load()
        for b in child.bodies:
            b.gravcomp = 1.0                                           # its own controller carries its own weight
        for g in child.geoms:
            if g.type != mujoco.mjtGeom.mjGEOM_MESH:
                g.contype, g.conaffinity = 8, 1 | 8                    # its links touch the person, the bed, the other robot
                g.rgba = [0, 0, 0, 0]
        for i in range(7):
            j = child.joint('joint%d' % (i + 1))
            j.armature = ROTOR
            a = child.add_actuator(name='joint%d' % (i + 1), trntype=mujoco.mjtTrn.mjTRN_JOINT, target=j.name)
            kv = 2 * math.sqrt(STIFF[i] * INERTIA[i])
            a.gaintype, a.biastype = mujoco.mjtGain.mjGAIN_FIXED, mujoco.mjtBias.mjBIAS_AFFINE
            a.gainprm[0], a.biasprm[1], a.biasprm[2] = STIFF[i], -STIFF[i], -kv
            a.forcelimited, a.forcerange = True, [-arm.TORQUE[i], arm.TORQUE[i]]
        s.attach(child, prefix=self.name + '/', frame=f)
        q = hands.quat(self.turn)
        t = s.body(self.name + '/link7').add_body(name=self.name + '_flange', pos=[0, 0, arm.FLANGE + self.long], quat=q, gravcomp=1.0)
        t.add_geom(type=mujoco.mjtGeom.mjGEOM_CYLINDER, fromto=[*(self.turn.T @ [0, 0, -self.long]), *(self.turn.T @ [0, 0, -0.01])], size=[0.028, 0, 0], mass=PAYLOAD, contype=0, conaffinity=0,
                   rgba=[0.25, 0.27, 0.30, 1])
        return t

    def bind(self, m):
        j = [m.joint('%s/joint%d' % (self.name, i + 1)) for i in range(7)]
        self.adr, self.dof = np.array([x.qposadr[0] for x in j]), np.array([x.dofadr[0] for x in j])
        self.act = np.array([m.actuator('%s/joint%d' % (self.name, i + 1)).id for i in range(7)])
        self.kv = -m.actuator_biasprm[self.act, 2]
        self.links = [g for g in range(m.ngeom) if m.geom(g).name == '' and m.body(m.geom_bodyid[g]).name.startswith(self.name + '/') and m.geom_contype[g]]
        self.q0 = self.q1 = None
        self.load, self.tick, self.tried, self.off = np.zeros(6), 0, np.zeros(7), 0.0

    def inside(self, x, R):
        return self.B.T @ (x - self.base), self.B.T @ R

    def step(self, q, x, R, dt, n=1):
        for _ in range(n):
            q, e, w = self.k.move(q, *self.inside(x, R), self.rest, self.spin, most=arm.FASTEST * CAREFUL * dt / n)
        return q, e, w

    def put(self, d, q):
        d.qpos[self.adr] = q
        self.q0 = self.q1 = np.array(q)

    def lead(self, d, x, R, dt):
        """Called at every physics step with where the tool should be now."""
        if self.tick % TICK == 0:
            self.q0 = self.q1
            self.q1, self.off, _ = self.step(self.q1, x, R, TICK * dt)
        self.drive(d, dt)

    def lead_joints(self, d, q, dt):
        if self.tick % TICK == 0:
            self.q0, self.q1 = self.q1, np.array(q)
        self.drive(d, dt)

    def drive(self, d, dt):
        u = (self.tick % TICK + 1) / TICK
        q, v = self.q0 + u * (self.q1 - self.q0), (self.q1 - self.q0) / (TICK * dt)
        if self.tick % TICK == 0:                                      # it feels the load at its flange (torque sensors in all joints) and holds against it
            self.k.fk(d.qpos[self.adr])
            mujoco.mj_jac(self.k.m, self.k.d, self.k.jp, self.k.jr, self.k.d.xpos[self.k.tool], self.k.tool)
            self.torque = self.k.jp.T @ (self.B.T @ self.load[:3])
        d.ctrl[self.act] = q + (self.kv * v + self.torque) / STIFF
        self.tried = np.maximum(self.tried, np.abs(d.actuator_force[self.act]) / arm.TORQUE)
        self.tick += 1


class Robots(hands.Hug):
    """The whole washing by the two arms."""

    def carrier(self, s, name, pos, size):
        if not hasattr(self, 'robot'):
            self.robot = {}
        if name == 'washer':
            r = Robot('washer', WASH['base'], WASH['long'], UPRIGHT, WASH['rest'])
        else:
            r = Robot('holder', HOLD['base'], HOLD['long'], np.eye(3), HOLD['rest'], spin=True)
        self.robot[name] = r
        return r.build(s)
