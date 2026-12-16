"""A person lying on the port's bed with the Stretch beside it, and one interface to either human.

The scene is only posed, never stepped. The person has a free base, so MuJoCo does not treat them as part of
the world, and no gravity compensation, so ``mj_rne`` gives the torque that holds the arm up.
"""
from dataclasses import dataclass
from typing import Dict, List, Optional, Sequence, Tuple

import mujoco
import numpy as np

from ..core import scene
from ..core.sim import geoms_of_bodies, subtree_body_ids
from ..envs import human_creation
from ..envs.agents.furniture import Bed
from ..envs.agents.stretch import Stretch
from ..envs.human_params import human_params
from ..envs.human_setups import BedSettler, draw_settle_noise
from .smpl import BodyShape, SmplPose
from .smpl_human import PREFIX, hinge_names, joint_angles, smpl_human_spec

SIDES = ('left', 'right')
# The person lies with the head to +y, so their left is +x. Robot and bed sides are named after the person's.
SIDE_SIGN = {'left': 1.0, 'right': -1.0}
OPPOSITE = {'left': 'right', 'right': 'left'}
BED_SINK = 0.02        # m the SMPL human is let into the bed: the hulls are rigid, a mattress is not


@dataclass(frozen=True)
class ArmDef:
    joints: Tuple[Tuple[str, ...], ...]   # hinges, grouped by body, from the trunk to the hand
    bodies: Tuple[str, ...]               # the bodies they move
    shoulder: str                         # body at the shoulder's centre
    elbow: str
    wrist: str
    hand: str
    palm_normal: Tuple[float, float, float]   # out of the palm, in the hand's frame


@dataclass(frozen=True)
class HumanDef:
    root: str
    trunk: str                            # its ``front`` says which way the person is turned
    head: str
    front: Tuple[float, float, float]     # to the person's front, in the trunk's and the head's frame
    up: Tuple[float, float, float]        # towards the head, in the trunk's frame
    arms: Dict[str, ArmDef]


def _smpl_def() -> HumanDef:
    arms = {}
    for s in SIDES:
        bodies = tuple('%s_%s' % (s, j) for j in ('collar', 'shoulder', 'elbow', 'wrist', 'hand'))
        arms[s] = ArmDef(tuple(tuple(hinge_names(b)) for b in bodies), bodies, shoulder=bodies[1], elbow=bodies[2],
                         wrist=bodies[3], hand=bodies[4], palm_normal=(0.0, -1.0, 0.0))
    return HumanDef('pelvis', 'spine1', 'head', (0.0, 0.0, 1.0), (0.0, 1.0, 0.0), arms)


def _capsule_def() -> HumanDef:
    arms = {}
    params = human_params('male')
    for s in SIDES:
        bodies = tuple('%s_%s' % (s, b) for b in ('pecs', 'upperarm', 'forearm', 'hand'))
        # the hand is a sphere; with the forearm at 0 the palm faces the body
        arms[s] = ArmDef(tuple(tuple(j.name for j in params.body(b).joints) for b in bodies), bodies,
                         shoulder=bodies[1], elbow=bodies[2], wrist=bodies[3], hand=bodies[3],
                         palm_normal=(-SIDE_SIGN[s], 0.0, 0.0))
    return HumanDef('chest', 'chest', 'head', (0.0, -1.0, 0.0), (0.0, 0.0, 1.0), arms)


SMPL_HUMAN = _smpl_def()
CAPSULE_HUMAN = _capsule_def()


class HandoverScene:
    """The compiled scene and the ids the search needs. ``data.qpos`` holds the person's start pose."""

    def __init__(self, spec: mujoco.MjSpec, human: HumanDef, robot: bool = True):
        self.human = human
        self.robot = Stretch() if robot else None
        if robot:
            self.robot.add_to_scene(spec, 'bed_bathing', [-3.0, 0.0, 0.09], [1.0, 0.0, 0.0, 0.0])
        self.model = m = spec.compile()
        if robot:
            self.robot.finalize(m)
        self.data = mujoco.MjData(m)
        self.root = self.body(human.root)
        self.human_geoms = geoms_of_bodies(m, subtree_body_ids(m, self.root))
        self.bed_geoms = geoms_of_bodies(m, [m.body('furniture/bed').id])
        self.pose_error: Dict[str, float] = {}
        mujoco.mj_kinematics(m, self.data)
        boxes = np.array([self._extent(g) for g in self.bed_geoms])
        self.bed_min, self.bed_max = boxes[:, 0].min(axis=0), boxes[:, 1].max(axis=0)

    # ------------------------------------------------------------------ building
    @staticmethod
    def _world() -> mujoco.MjSpec:
        spec = scene.new_world(0.02, (0.0, 0.0, -9.81), name='handover')
        scene.add_floor(spec)
        spec.worldbody.add_light(pos=[0, -1, 3], dir=[0, 0.3, -1], diffuse=[0.8, 0.8, 0.8])
        Bed.add_to_scene(spec)
        return spec

    @classmethod
    def smpl(cls, shape: BodyShape, pose: SmplPose, mass: Optional[float] = None, robot: bool = True) -> 'HandoverScene':
        """The SMPL human in ``pose`` (clipped to the joint limits; ``pose_error`` says by how much), let down
        onto the bed without changing the pose."""
        spec = cls._world()
        spec.attach(smpl_human_spec(shape, mass), prefix=PREFIX, frame=spec.worldbody.add_frame())
        self = cls(spec, SMPL_HUMAN, robot)
        angles, self.pose_error = joint_angles(pose.body_pose)
        for name, value in angles.items():
            self.data.qpos[self.qadr(name)] = value
        free = self.model.jnt_qposadr[self.joint('base')]
        quat = np.zeros(4)
        angle = np.linalg.norm(pose.global_orient)
        axis = pose.global_orient / angle if angle > 0 else np.array([1.0, 0.0, 0.0])
        mujoco.mju_axisAngle2Quat(quat, axis, angle)
        self.data.qpos[free:free + 7] = [0.0, 0.0, 2.0, *quat]
        self._lay_down(free)
        return self

    @classmethod
    def capsule(cls, gender: str = 'male', size=None, seed: int = 0, robot: bool = True) -> 'HandoverScene':
        """The port's own human, settled on the bed as BedBathing does it."""
        params = human_creation.params_for(gender, size)
        spec = cls._world()
        human_creation.add_human(spec, gender, params.joint_names(), pose={}, size=size, gravcomp=0.0, servos=False,
                                 free_base=True)
        self = cls(spec, CAPSULE_HUMAN, robot)
        settler = BedSettler(gender, size)
        try:
            settled = settler.settle(draw_settle_noise(np.random.default_rng(seed)))
            for name, value in zip(settler.hinge_names, settled.q):
                self.data.qpos[self.qadr(name)] = value
        finally:
            settler.close()
        free = self.model.jnt_qposadr[self.joint('base')]
        self.data.qpos[free:free + 7] = [*settled.root_pos, *settled.root_quat]
        mujoco.mj_kinematics(self.model, self.data)
        return self

    def _lay_down(self, free: int):
        """Centre the person on the bed and lower them until they are ``BED_SINK`` deep in it."""
        m, d = self.model, self.data
        mujoco.mj_kinematics(m, d)
        boxes = np.array([self._extent(g) for g in self.human_geoms])
        centre = (boxes[:, 0].min(axis=0) + boxes[:, 1].max(axis=0)) / 2.0
        d.qpos[free:free + 2] += ((self.bed_min + self.bed_max) / 2.0 - centre)[:2]

        def deepest(z):
            d.qpos[free + 2] = z
            mujoco.mj_kinematics(m, d)
            return max((p for _, _, p in self.penetrations(self.human_geoms, self.bed_geoms)), default=0.0)

        high = 2.0 + self.bed_max[2]
        low = float(self.bed_min[2])
        for _ in range(30):
            mid = (low + high) / 2.0
            if deepest(mid) > BED_SINK:
                low = mid
            else:
                high = mid
        deepest(high)

    # ------------------------------------------------------------------ ids
    def body(self, name: str) -> int:
        return self.model.body(PREFIX + name).id

    def joint(self, name: str) -> int:
        return self.model.joint(PREFIX + name).id

    def qadr(self, name: str) -> int:
        return int(self.model.jnt_qposadr[self.joint(name)])

    def body_geoms(self, names: Sequence[str]) -> List[int]:
        return geoms_of_bodies(self.model, [self.body(n) for n in names])

    def palm(self, side: str) -> Tuple[np.ndarray, np.ndarray]:
        """The middle of the hand (its centre of mass) and the direction out of the palm, in the world."""
        arm = self.human.arms[side]
        b = self.body(arm.hand)
        return self._com(b), self.data.xmat[b].reshape(3, 3) @ np.array(arm.palm_normal)

    def _com(self, b: int) -> np.ndarray:
        return self.data.xpos[b] + self.data.xmat[b].reshape(3, 3) @ self.model.body_ipos[b]

    def front(self, body: str) -> np.ndarray:
        return self.data.xmat[self.body(body)].reshape(3, 3) @ np.array(self.human.front)

    # ------------------------------------------------------------------ geometry
    def _extent(self, g: int) -> Tuple[np.ndarray, np.ndarray]:
        """World box around a geom, from its local box."""
        R = self.data.geom_xmat[g].reshape(3, 3)
        centre = self.data.geom_xpos[g] + R @ self.model.geom_aabb[g, :3]
        half = np.abs(R) @ self.model.geom_aabb[g, 3:]
        return centre - half, centre + half

    def penetrations(self, geoms_a, geoms_b, skip=frozenset()) -> List[Tuple[int, int, float]]:
        """Overlapping pairs (geom a, geom b, depth in m > 0), read from the shapes, so MuJoCo's contact
        filters do not matter. ``skip``: pairs left out, smaller id first. Needs the kinematics only."""
        m, d = self.model, self.data
        a, b = np.asarray(geoms_a, dtype=int), np.asarray(geoms_b, dtype=int)
        if not len(a) or not len(b):
            return []
        gap = np.linalg.norm(d.geom_xpos[a][:, None] - d.geom_xpos[b][None], axis=2)
        near = gap < m.geom_rbound[a][:, None] + m.geom_rbound[b][None]
        boxes_a, boxes_b = [self._extent(g) for g in a], [self._extent(g) for g in b]
        out, seen = [], set()
        for i, j in np.argwhere(near):
            ga, gb = int(a[i]), int(b[j])
            key = (min(ga, gb), max(ga, gb))
            if ga == gb or key in seen or key in skip:
                continue
            seen.add(key)
            if (boxes_a[i][0] > boxes_b[j][1]).any() or (boxes_b[j][0] > boxes_a[i][1]).any():
                continue
            depth = -mujoco.mj_geomDistance(m, d, key[0], key[1], 0.001, None)
            if depth > 0:
                out.append((key[0], key[1], float(depth)))
        return out

    # ------------------------------------------------------------------ which hand, which side
    def choose_sides(self, hand: Optional[str] = None) -> Tuple[str, str]:
        """(hand, side of the bed for the robot), the fork's rule (``get_robot_and_hand_config``); a given
        ``hand`` is kept and only the robot's side chosen:

        * the person lies on their side (trunk turned more than 45 degrees): the robot goes where they face
          and they use the upper arm;
        * otherwise the hand on the side they look to (head turned more than 30 degrees), or else the hand
          nearer its edge of the bed; the robot goes to that shoulder's side of the bed."""
        turned = self._turned_to(self.human.trunk, np.deg2rad(45.0))
        shoulder = {s: self.data.xpos[self.body(self.human.arms[s].shoulder)] for s in SIDES}
        if turned is not None:
            return hand or max(SIDES, key=lambda s: shoulder[s][2]), turned
        hand = hand or self._turned_to(self.human.head, np.deg2rad(30.0))
        if hand is None:
            hand = min(SIDES, key=lambda s: abs(self.palm(s)[0][0] - self.bed_edge(s)))
        middle = (self.bed_min[0] + self.bed_max[0]) / 2.0
        return hand, 'left' if shoulder[hand][0] > middle else 'right'

    def bed_edge(self, side: str) -> float:
        return float(self.bed_max[0] if side == 'left' else self.bed_min[0])

    def _turned_to(self, body: str, threshold: float) -> Optional[str]:
        """The side the body's front leans to, if by more than ``threshold``. Only the lean to a side counts:
        looking down at one's feet is not looking to a side."""
        f = self.front(body)
        face_down = f[2] < 0 and abs(f[0]) > abs(f[1])         # rolled past the side, not bent forward
        if np.arctan2(abs(f[0]), np.hypot(f[1], f[2])) <= threshold and not face_down:
            return None
        return 'left' if f[0] > 0 else 'right'
