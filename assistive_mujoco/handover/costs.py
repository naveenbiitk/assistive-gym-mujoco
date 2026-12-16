"""What makes an arm pose good for receiving an object, and the search's cost.

The terms and weights are the fork's (``train_utils.cost_func``, ``params/param_1509.yaml``), with each comfort
term brought to [0, 1] so that the weights compare: docs/handover.md lists the changes. Every term is
evaluated at the same joint angles.
"""
from dataclasses import asdict, dataclass, replace
from typing import Dict, List, Optional

import mujoco
import numpy as np

from .cmaes import minimise
from .robot import RobotPose, StretchPlacer
from .scene import SIDE_SIGN, SIDES, HandoverScene

NEW_OVERLAP = 0.005      # m of overlap ignored beyond the start pose's (the fork's 'new' threshold)
FINGER = 0.035           # m the gripper reaches beside the point between its fingertips
CANE_OFFSET = 0.05       # m outside the bed's edge where a cane is taken


@dataclass(frozen=True)
class Weights:
    dist: float = 2.0              # per m the hand moves from where it lies
    manipulability: float = 2.0
    energy: float = 8.0
    torque: float = 2.0
    mid_angle: float = 0.5
    bedside: float = 0.0           # per m from the bed's edge (cane)
    self_penetration: float = 100.0    # per m
    env_penetration: float = 100.0
    robot_distance: float = 10.0       # per m
    robot_penetration: float = 10.0
    visibility: float = 0.0        # the fork's add-on branches; 10 there
    reba: float = 0.0


@dataclass(frozen=True)
class HandoverObject:
    palm_offset: float             # m from the middle of the hand to the gripper, along the palm's normal, at least
    weights: Weights


OBJECTS: Dict[str, HandoverObject] = {
    'pill': HandoverObject(0.05, Weights()),
    'cup': HandoverObject(0.10, Weights(dist=1.0, energy=10.0)),
    'cane': HandoverObject(0.08, Weights(dist=1.0, bedside=50.0)),
}


@dataclass
class Evaluation:
    cost: float
    feasible: bool
    dist: float                    # m
    manipulability: float          # m^3, sqrt(det(J J^T)) of the hand's translation
    energy: float                  # J, the arm's potential energy above the start pose's
    torque: float                  # N m, sum over the arm's bodies of the gravity torque's size
    mid_angle: float               # 0 at the middle of every range, 1 at the limits
    gaze_angle: float              # rad between the head's front and the direction to the hand
    reba_arm: int                  # 3 (best) to 8
    self_penetration: float        # m beyond the start pose's
    env_penetration: float
    bedside: float                 # m from where a cane is taken, at the robot's edge of the bed
    robot: Optional[RobotPose] = None

    def numbers(self) -> dict:
        out = asdict(self)
        out.pop('robot')
        if self.robot is not None:
            out.update(robot_distance=self.robot.distance, robot_penetration=self.robot.penetration)
        return out


def _angle(a, b) -> float:
    return float(np.arccos(np.clip(a @ b / max(np.linalg.norm(a) * np.linalg.norm(b), 1e-12), -1.0, 1.0)))


class ArmEvaluator:
    """Scores poses of one arm. ``x`` in [0, 1]^n is each hinge's place in its range."""

    def __init__(self, scene: HandoverScene, hand: str, robot_side: str, obj: str, weights: Optional[Weights] = None,
                 use_robot: bool = True):
        if hand not in SIDES or robot_side not in SIDES:
            raise ValueError("hand and robot_side must be 'left' or 'right'")
        self.scene, self.hand, self.robot_side = scene, hand, robot_side
        self.object = OBJECTS[obj]
        self.weights = self.object.weights if weights is None else weights
        m, d = scene.model, scene.data
        arm = self.arm = scene.human.arms[hand]
        self.names = [j for group in arm.joints for j in group]
        ids = np.array([scene.joint(j) for j in self.names])
        self.qadr, self.dofs = m.jnt_qposadr[ids], m.jnt_dofadr[ids]
        self.lower, self.upper = m.jnt_range[ids, 0].copy(), m.jnt_range[ids, 1].copy()
        ends = np.cumsum([len(g) for g in arm.joints])
        self.groups = [np.arange(e - len(g), e) for g, e in zip(arm.joints, ends)]
        self.arm_bodies = np.array([scene.body(b) for b in arm.bodies])
        self.hand_body = scene.body(arm.hand)
        self.arm_geoms = scene.body_geoms(arm.bodies)
        self.skip = self._neighbours()
        self._jac, self._bias = np.zeros((3, m.nv)), np.zeros(m.nv)
        self.q_start = np.clip(d.qpos[self.qadr], self.lower, self.upper)
        self.x_start = (self.q_start - self.lower) / (self.upper - self.lower)
        self._pose(self.q_start)
        self.offset = max(self.object.palm_offset, self._hand_thickness() + FINGER)
        self.palm_start = scene.palm(hand)[0]
        self.energy_start = self._energy()
        self.self_start = self._depths(scene.human_geoms)
        self.env_start = self._depths(scene.bed_geoms)
        self._scale()
        self.placer = StretchPlacer(scene, robot_side) if use_robot else None
        self._pose(self.q_start)

    # ------------------------------------------------------------------ measurements at the current pose
    def _pose(self, q):
        m, d = self.scene.model, self.scene.data
        d.qpos[self.qadr] = q
        mujoco.mj_kinematics(m, d)
        mujoco.mj_comPos(m, d)

    def _energy(self) -> float:
        m, d = self.scene.model, self.scene.data
        return float(-m.opt.gravity[2] * m.body_mass[self.arm_bodies] @ d.xipos[self.arm_bodies, 2])

    def _torque(self) -> float:
        """Torque to hold the arm still: ``mj_rne`` at zero velocity, which leaves gravcomp out."""
        m, d = self.scene.model, self.scene.data
        d.qvel[:] = 0.0
        mujoco.mj_comVel(m, d)
        mujoco.mj_rne(m, d, 0, self._bias)
        tau = self._bias[self.dofs]
        return float(sum(np.linalg.norm(tau[g]) for g in self.groups))

    def _manipulability(self) -> float:
        m, d = self.scene.model, self.scene.data
        mujoco.mj_jacBodyCom(m, d, self._jac, None, self.hand_body)
        J = self._jac[:, self.dofs]
        return float(np.sqrt(max(np.linalg.det(J @ J.T), 0.0)))

    def _hand_thickness(self) -> float:
        """m from the middle of the hand to its surface on the palm's side."""
        s, (palm, normal) = self.scene, self.scene.palm(self.hand)
        out = 0.0
        for g in s.body_geoms([self.arm.hand]):
            R, box = s.data.geom_xmat[g].reshape(3, 3), s.model.geom_aabb[g]
            centre = s.data.geom_xpos[g] + R @ box[:3]
            out = max(out, float((centre - palm) @ normal + np.abs(normal @ R) @ box[3:]))
        return out

    def _neighbours(self):
        """Pairs whose overlap is how the joint is made: geoms of one body, or of two bodies a joint connects."""
        m = self.scene.model
        body, parent = m.geom_bodyid, m.body_parentid
        return frozenset((min(g, h), max(g, h)) for g in self.arm_geoms for h in self.scene.human_geoms
                         if body[g] == body[h] or parent[body[g]] == body[h] or parent[body[h]] == body[g])

    def _depths(self, others) -> Dict[tuple, float]:
        """Deepest overlap per pair of bodies. The bed is one body of some 40 convex pieces, most of them
        mattress: an arm that slides from one piece to the next, no deeper than it lay, adds no overlap."""
        bodyid = self.scene.model.geom_bodyid
        out: Dict[tuple, float] = {}
        for a, b, depth in self.scene.penetrations(self.arm_geoms, others, self.skip):
            key = tuple(sorted((int(bodyid[a]), int(bodyid[b]))))
            out[key] = max(out.get(key, 0.0), depth)
        return out

    @staticmethod
    def _excess(now: Dict[tuple, float], start: Dict[tuple, float]) -> float:
        return float(sum(max(0.0, depth - start.get(pair, 0.0) - NEW_OVERLAP) for pair, depth in now.items()))

    def gaze_angle(self) -> float:
        head = self.scene.data.xpos[self.scene.body(self.scene.human.head)]
        return _angle(self.scene.front(self.scene.human.head), self.scene.palm(self.hand)[0] - head)

    def reba_arm(self) -> int:
        """REBA's upper arm (1-4), lower arm (1-2) and wrist (1-2) scores (Hignett and McAtamney 2000), from
        the angles between segments; its adjustments (raised shoulder, abduction, twist, support) are left out."""
        d, s = self.scene.data, self.scene
        at = {k: d.xpos[s.body(getattr(self.arm, k))] for k in ('shoulder', 'elbow', 'wrist')}
        upper, lower = at['elbow'] - at['shoulder'], at['wrist'] - at['elbow']
        hand = s.palm(self.hand)[0] - at['wrist']
        down = -(d.xmat[s.body(s.human.trunk)].reshape(3, 3) @ np.array(s.human.up))
        raised, bent, wrist = (np.rad2deg(_angle(a, b)) for a, b in ((down, upper), (upper, lower), (lower, hand)))
        return (1 + int(np.searchsorted([20.0, 45.0, 90.0], raised)) + (1 if 60.0 <= bent <= 100.0 else 2)
                + (1 if wrist <= 15.0 else 2))

    # ------------------------------------------------------------------ scales
    SCALE_STARTS = 6

    def _scale(self):
        """The largest torque and manipulability and the range of the energy over the joint limits: the best of
        a search from the middle and from random poses. The same for every seed of the handover search, so
        costs of different seeds compare."""
        rng = np.random.default_rng(0)
        n = len(self.names)
        starts = [np.full(n, 0.5)] + [rng.random(n) for _ in range(self.SCALE_STARTS - 1)]

        def extreme(fn, sign):
            def cost(x):
                self._pose(self.angles(x))
                return sign * fn()
            return sign * min(minimise(cost, x, rng)[1] for x in starts)
        self.torque_max = extreme(self._torque, -1.0)
        self.manipulability_max = extreme(self._manipulability, -1.0)
        self.energy_min, self.energy_max = extreme(self._energy, 1.0), extreme(self._energy, -1.0)

    def angles(self, x) -> np.ndarray:
        return np.clip(self.lower + np.asarray(x) * (self.upper - self.lower), self.lower, self.upper)

    # ------------------------------------------------------------------ the cost
    def gripper_target(self) -> np.ndarray:
        palm, normal = self.scene.palm(self.hand)
        return palm + self.offset * normal

    def bedside_distance(self) -> float:
        """m from a line just outside the robot's edge of the bed; a tenth of that beyond it (the fork's)."""
        sign = SIDE_SIGN[self.robot_side]
        beyond = sign * (self.scene.palm(self.hand)[0][0] - self.scene.bed_edge(self.robot_side)) - CANE_OFFSET
        return float(0.1 * beyond if beyond > 0 else -beyond)

    def evaluate(self, x) -> Evaluation:
        w = self.weights
        q = self.angles(x)
        self._pose(q)
        energy, torque, manipulability = self._energy(), self._torque(), self._manipulability()
        dist = float(np.linalg.norm(self.scene.palm(self.hand)[0] - self.palm_start))
        mid = float(np.sqrt(np.mean((2.0 * np.clip(x, 0.0, 1.0) - 1.0) ** 2)))
        gaze, reba = self.gaze_angle(), self.reba_arm()
        bedside = self.bedside_distance()
        self_pen = self._excess(self._depths(self.scene.human_geoms), self.self_start)
        env_pen = self._excess(self._depths(self.scene.bed_geoms), self.env_start)
        cost = (w.dist * dist + w.manipulability * (1.0 - manipulability / self.manipulability_max)
                + w.energy * (energy - self.energy_min) / (self.energy_max - self.energy_min)
                + w.torque * torque / self.torque_max + w.mid_angle * mid + w.bedside * bedside
                + w.visibility * gaze / np.pi + w.reba * (reba - 3) / 5.0
                + w.self_penetration * self_pen + w.env_penetration * env_pen)
        feasible = self_pen == 0.0 and env_pen == 0.0
        robot = None
        if self.placer is not None:
            robot = self.placer.place(self.gripper_target())
            cost += w.robot_distance * robot.distance + w.robot_penetration * robot.penetration
            feasible = feasible and robot.valid
        return Evaluation(float(cost), feasible, dist, manipulability, energy - self.energy_start, torque, mid, gaze,
                          reba, self_pen, env_pen, bedside, robot)


def weights_for(obj: str, **changes) -> Weights:
    return replace(OBJECTS[obj].weights, **{k: v for k, v in changes.items() if v is not None})


__all__ = ['ArmEvaluator', 'Evaluation', 'HandoverObject', 'OBJECTS', 'Weights', 'weights_for']
