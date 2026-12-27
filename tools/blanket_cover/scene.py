"""Two mobile Stretch robots pull a blanket over a person in bed, let go and move away.

The task, the staging and the first controller are Dot's (OpenAI; dot-tasks PR 85). Here every person is drawn at random (man or
woman, size, place, sleep pose), the robots' motors have the port's own speed and force limits, and what counts is the share of
the body, seen from straight above, that has blanket over it.

Not real: the grip (each robot holds one corner by an equality constraint until it lets go; nothing slips), the start (the
blanket lies ready on a tray at the foot end, its front corners in the grippers), the blanket passes through the robots, the
person does not move and the robots know the body's shape.
"""
import math
from dataclasses import dataclass, replace
from typing import Optional

import mujoco
import numpy as np

from assistive_mujoco.core import contact, scene
from assistive_mujoco.core.sim import SimulationUnstable, Simulator
from assistive_mujoco.core.transforms import quat_from_euler
from assistive_mujoco.envs.agents.furniture import Bed
from assistive_mujoco.envs.agents.stretch import ARM_SEGMENTS, Stretch
from assistive_mujoco.envs.bed_task import LyingHuman
from assistive_mujoco.envs.human_creation import BodySize, SeatedPoser, add_human
from assistive_mujoco.envs.human_setups import BedSettler, human_gravcomp

DT, SUBSTEPS = 0.01, 10                    # physics step; physics steps per control step (0.1 s)
CELL = 0.1                                 # the cloth's net, m (card 510 also runs 0.05)
CENTRE, START_Y = -0.15, -1.30             # the bed's middle line; where the front edge starts, beyond the feet
DENSITY = 0.8 / (0.9 * 1.3)                # kg per square metre, Dot's blanket
MATTRESS = 0.76                            # height of the mattress at the person's sides, m
CLOTH_BIT = 4
HIGHEST = 1.115                            # the highest a Stretch holds its hand here, m
FAST, REACHES = 0.3, 0.1                  # another method's orders: the largest speed (m/s) and the largest way at once (m)

# name: (roll about the long axis of the bed, joint angles) in degrees; the first two are the plain and the spread-arm pose of PR 85
POSES = {
    'on the back': (0, {}),
    'arms apart': (0, dict(right_elbow=-50, left_elbow=-35, right_shoulder_x=20, left_shoulder_x=-15)),
    'knees bent': (0, dict(right_hip_x=-20, left_hip_x=-20, right_knee=40, left_knee=40)),
    'left side': (85, dict(right_hip_x=-20, left_hip_x=-20, right_knee=35, left_knee=35, right_shoulder_x=15, left_shoulder_x=-15, right_elbow=-25, left_elbow=-25)),
    'right side': (-85, dict(right_hip_x=-20, left_hip_x=-20, right_knee=35, left_knee=35, right_shoulder_x=15, left_shoulder_x=-15, right_elbow=-25, left_elbow=-25)),
    'one knee bent': (0, dict(right_hip_x=-30, right_knee=60, left_hip_x=0, left_knee=0)),
    'curled up': (75, dict(right_hip_x=-45, left_hip_x=-45, right_knee=65, left_knee=65, right_shoulder_x=25, left_shoulder_x=-25, right_elbow=-45, left_elbow=-45)),
}
JITTER = ('right_hip_x', 'left_hip_x', 'right_knee', 'left_knee', 'right_shoulder_x', 'left_shoulder_x', 'right_elbow', 'left_elbow')


@dataclass(frozen=True)
class Way:
    """How the blanket is brought. Dot's way is the default; ``None`` means: the same for everybody, as there."""
    width: float = 0.9
    length: float = 1.3
    below_head: Optional[float] = None     # the front edge stops this far (m) below the person's head and neck; None: at y = 0.29
    edge: Optional[float] = None           # instead: go on until the blanket's own front edge, over the neck, is this far below the head
    above_body: Optional[float] = None     # carry height above the highest point of the body it passes; None: at 1.075 m
    lay: Optional[float] = None            # the corners are let go this far above the mattress; None: at 0.99 m
    spread: float = 0.0                    # the hands go this far apart (m, each) while they go down
    leave: str = 'up'                      # after letting go: 'up' through the blanket, or 'out' to the side and then up
    speed: float = 0.20                    # m/s along the bed
    near: float = 0.0                      # slower (a quarter of the speed) for the last piece of the way of this length, m: it stops more exactly
    inset: float = 0.0                     # the hands hold the front edge this far inside its corners: a shorter span sags less
    back: bool = False                     # while they go down the hands move back to the line where the edge should lie: it straightens then
    smooth: bool = False                   # a smooth tray (friction 0.2 instead of 0.8): less pull in the blanket
    taut: float = 0.0                      # and pull this far (m, each) outwards
    centre: bool = False                   # the hands' middle goes to the middle of the body (it is off the bed's middle line on the side)
    feel: Optional[float] = None           # stop lowering as soon as one hand feels more pull than this, N
    ridge: Optional[float] = None          # the same as taut, for a body that lies higher than the hands can go (on the side)
    lay_ridge: Optional[float] = None      # the same as lay, for such a body
    wrong: float = 0.0                     # the robots take the person to be this far (m) from where the person is, in a random direction
    sees: Optional[float] = None           # a camera sees the blanket's edge and the chin in one picture, wrong by this much (m); None: the stop relies on `wrong`
    density: float = 0.8 / (0.9 * 1.3)      # kg per square metre; a cotton hospital blanket has about 0.32
    friction: float = 0.8                  # of the blanket on everything but the mattress; dry skin on a hospital fabric about 0.42
    mattress: Optional[float] = 1.0        # friction of the cloth on the mattress (Naveen's choice, 23 December 2026, card 384); woven cloth on woven cloth: 0.55 to 0.97. None: as before that day, the bed's own 2.5, which holds the person
    give: Optional[float] = None           # the target of a hand that feels more pull than this, N, stops until the pull is smaller; the hand still creeps up to 9 cm further, the other one goes on
    thick: float = 0.0                     # another thickness of trunk and limbs than the person's own (0: as drawn, 0.92 to 1.12)
    tall: float = 0.0                      # another height than the person's own (0: as drawn, 0.92 to 1.08)
    follow: float = 0.0                    # it goes on looking at the cloth's edge while the hands go down, and they go on by up to this much (m) when the edge slides back from where it stopped (card 418)
    early: float = 0.0                     # with ``follow``: the hands start to go down this much (m) before that place and bring the edge there on the way down. The cloth stays straight; else it lies in folds, and they push the edge up to 7 cm on when the hands let go
    bed_down: float = 0.0                  # the bed is let down by at most this (m) for a body that lies higher than the hands can go; a hospital bed's deck goes from about 0.8 to 0.4 m (card 418)
    bed_for: Optional[float] = None        # how far it goes down is reckoned for hands this far (m) above the body, whatever ``above_body`` says: the same bed for every method; None: for the way's own height (card 433)
    bed_side: Optional[float] = None       # the same as bed_down for a person on the side, who lies as high as the hands can go: the cloth then passes over arm, hip and shoulder in place of hooking on them (card 510); None: bed_down
    loosen: tuple = ()                     # for a person on the side: (N, m, times): when one hand feels more pull than this on the way, both go back by so much to loosen the cloth and then go on; after so many times they stop there and lay it down (card 510)
    only_high: bool = False                # but only for a body that lies as high as the hands can go: over a flat body a towel carried higher hangs down behind the hands and catches on the feet (card 418)
    in_bed: bool = False                   # the person starts above the mattress and lies in the middle of the bed; without it a very thick person can fall out of it (card 424)
    yields: Optional[float] = None         # while they go down: a hand that feels more pull than this, N, goes no further, and 5 mm back up; both hands stop going on towards the head (card 424)
    notch: tuple = ()                      # a cut-out for the neck in the middle of the front edge: (depth, half its width at the bottom, half its width at the mouth), m (card 424)
    clear: Optional[float] = None          # the robots stay clear of a wide body: a hand goes down only to this far (m) above what lies under it and under its arm, the bases drive further out where the body reaches over the edge, and a robot that touches the person stops (card 424)
    springs: bool = False                  # with ``edge``, for a person on the back: the hands go no further than to where the edge would spring about to the chin if cloth that is caught on the body came free now. Where the edge then lies too low on the chest they go down until it rests on
                                           # it, bring it on from there, go back to loosen the cloth and go down the rest (card 450)
    retreat: float = 0.0                   # with ``edge``: when the edge lies too near to the chin (``NEAR``), the hands go on back, by at most this much (m), until it does not, and so also while they go down (card 450)
    body: Optional[tuple] = None           # thickness of arms, trunk, legs, neck and shoulders apart (tools/thick_bodies/sizes.py); None: all as ``thick``


@dataclass(frozen=True)
class Person:
    seed: int
    gender: str
    height: float
    radius: float
    pose: str
    roll: float
    angles: tuple
    place: tuple


def person(seed: int) -> Person:
    """The person of this seed: the poses take turns, everything else is drawn."""
    rng = np.random.default_rng([321, seed])
    name = list(POSES)[seed % len(POSES)]
    roll, angles = POSES[name]
    return Person(seed, ('female', 'male')[int(rng.integers(2))], float(rng.uniform(0.92, 1.08)), float(rng.uniform(0.92, 1.12)), name, roll + float(rng.uniform(-8, 8)),
                  tuple((j, angles.get(j, 0.0) + float(rng.uniform(-8, 8))) for j in JITTER), tuple(rng.uniform(-0.04, 0.04, 2)))


class SizedLyingHuman(LyingHuman):
    def __init__(self, size):
        super().__init__()
        self.size = size

    def add_to_scene(self, spec, gender):
        add_human(spec, gender, self.live_joints, pose={}, size=self.size, gravcomp=human_gravcomp('lying'))

    def bind(self, sim, gender):
        self._posers[gender] = SeatedPoser(gender, sim.model, self.live_joints, pose=self.pose, size=self.size)
        super().bind(sim, gender)


class Forces:
    """The contact forces after a physics step, read all at once. Same numbers as ``Simulator.contacts`` and ``flex_contacts``, to rounding."""
    def __init__(self, sim, **groups):
        self.sim, n = sim, sim.model.ngeom
        self.is_in = {k: np.isin(np.arange(n + 1), list(g)) for k, g in groups.items()}      # the last entry stands for "no geom" (-1)

    def read(self):
        m, d = self.sim.model, self.sim.data
        c, n = d.contact, d.ncon
        self.geom, self.flex, start, dim = c.geom[:n], c.flex[:n].max(axis=1) >= 0, c.efc_address[:n], c.dim[:n]
        self.normal, self.size = np.zeros(n), np.zeros(n)
        k = np.flatnonzero((start >= 0) & (dim == 3)) if m.opt.cone == mujoco.mjtCone.mjCONE_PYRAMIDAL else np.zeros(0, int)
        if len(k):
            e, mu = d.efc_force[start[k, None] + np.arange(4)], c.friction[k]
            self.normal[k] = e.sum(axis=1)
            self.size[k] = np.sqrt(self.normal[k] ** 2 + ((e[:, 0] - e[:, 1]) * mu[:, 0]) ** 2 + ((e[:, 2] - e[:, 3]) * mu[:, 1]) ** 2)
        for i in np.flatnonzero(start >= 0) if len(k) < (start >= 0).sum() else ():            # contacts of another kind, one by one
            if dim[i] == 3 and len(k):
                continue
            f = np.zeros(6)
            mujoco.mj_contactForce(m, d, i, f)
            self.normal[i], self.size[i] = f[0], np.linalg.norm(f[:3])

    def cloth(self, group):
        """Sum of the cloth's forces on these geoms, friction included, N."""
        return float(self.size[self.flex & self.is_in[group][self.geom.max(axis=1, initial=-1)]].sum())

    def between(self, a, b):
        """Sum of the normal forces between two groups of geoms, N."""
        g, A, B = self.geom, self.is_in[a], self.is_in[b]
        return float(self.normal[(A[g[:, 0]] & B[g[:, 1]]) | (A[g[:, 1]] & B[g[:, 0]])].sum())

    def grip(self, equalities):
        """The largest force of these equality constraints, N."""
        d = self.sim.data
        kind, who, f = d.efc_type[:d.ne], d.efc_id[:d.ne], d.efc_force[:d.ne]
        return float(max(np.linalg.norm(f[(kind == 0) & (who == e)]) for e in equalities))


def resized(p, way):
    """The same person with the way's height and thickness, if it sets them."""
    return replace(p, radius=way.thick or p.radius, height=way.tall or p.height)


def size_of(p, way):
    parts = {} if way.body is None else dict(zip(('arms', 'trunk', 'legs', 'neck', 'shoulders'), way.body))
    return BodySize(radius_scale=p.radius, height_scale=p.height, **parts)


def shift(seed, far):
    """A step of ``far`` metres in a random direction, the same direction for the same person."""
    e = np.random.default_rng(770000 + seed).normal(size=3)
    return far * e / np.linalg.norm(e)


BED_MIDDLE, FLAT = -0.11, (-0.52, 0.32)     # the mattress itself (measured, card 424): its middle line, and the flat part between its rounded edges


def settle(p: Person, size: BodySize, in_bed: bool = False):
    """The body comes to rest on the mattress with weak springs that hold its pose and a weak support of its roll (Dot's five-pose settle).

    ``in_bed``: it starts just above the mattress whatever its thickness, and is laid again further to one side until it lies in the middle of the bed, as a nurse would
    do. Without that every body starts with its chest at 1.06 m: a very thick one then starts up to 13 cm inside the mattress, is thrown up, and some fall out of bed (card 424)."""
    if not in_bed:
        return _settle(BedSettler(p.gender, size), p)
    x, hold, arm, best = 0.0, 1.0, False, None
    for _ in range(10):
        try:
            r, off, bad, props = _settle(BedSettler(p.gender, size, timestep=0.01), p, x, hold, arm)
        except SimulationUnstable:
            x += 0.01
            continue
        if best is None or bad + abs(off) < best[0]:
            best = bad + abs(off), r
        if props and not arm:
            arm = True                                                   # the trunk hangs on the arm under it: that arm goes to the front first
        elif bad and hold < 4:
            hold += 1.0                                                  # a pillow behind a heavy back
        elif abs(off) >= 0.03:
            x += float(np.clip(off, -0.25, 0.25))
        else:
            break
    return best[1]


def _settle(s, p, aside=0.0, above=0.0, arm=False):
    """``above``: how strongly the back is held, and start above the mattress; 0: as before card 424."""
    m, d = s.model, s.sim.data
    s.sim.reset()
    q = np.zeros(len(s.hinge_names))
    for k, v in p.angles:
        q[s.hinge_names.index('j_' + k)] = math.radians(v)
    q = np.clip(q, s.range0[:, 0], s.range0[:, 1])
    adr, dof = m.jnt_qposadr[s.hinge_ids], m.jnt_dofadr[s.hinge_ids]
    d.qpos[adr] = m.qpos_spring[adr] = q
    m.jnt_stiffness[s.hinge_ids], m.dof_damping[dof] = 2.0, 1.0
    if abs(p.roll) > 45:                    # on the side: no springs in the arms, so that they come to rest on the body and the bed
        m.jnt_stiffness[[j for j, n in zip(s.hinge_ids, s.hinge_names) if any(k in n for k in ('shoulder', 'elbow', 'forearm', 'wrist', 'pecs'))]] = 0.0
    if arm and abs(p.roll) > 45:
        k = s.hinge_names.index('j_%s_shoulder_y' % ('left' if p.roll > 0 else 'right'))
        d.qpos[adr[k]] = m.qpos_spring[adr[k]] = -math.radians(75)
        m.jnt_stiffness[s.hinge_ids[k]] = 5.0
    want = np.zeros(4)
    mujoco.mju_mulQuat(want, quat_from_euler([0, math.radians(p.roll), 0]), quat_from_euler([-np.pi / 2, 0, 0]))
    d.qpos[s.free_qadr:s.free_qadr + 7] = [CENTRE + p.place[0], 0.2 + p.place[1], 1.06, *want]
    if above:
        d.qpos[s.free_qadr] += BED_MIDDLE - CENTRE + aside
        bed = np.array([m.geom(g).name.startswith('furniture/bed') for g in range(m.ngeom)])
        for _ in range(60):
            mujoco.mj_forward(m, d)
            g = d.contact.geom[:d.ncon]
            if not len(g) or not (bed[g].any(axis=1) & (d.contact.dist[:d.ncon] < 0)).any():
                break
            d.qpos[s.free_qadr + 2] += 0.01
    mujoco.mj_forward(m, d)
    free, err = m.jnt_dofadr[m.joint('human/base').id], np.zeros(3)
    hold = above or 1.0
    n, start = round(20.0 / m.opt.timestep), d.xpos[s.root_body].copy()
    for i in range(n):
        mujoco.mju_subQuat(err, want, d.xquat[s.root_body])
        if above:                                                       # helpers keep the body from sliding away while it sinks in, and then let go
            d.xfrc_applied[s.root_body, :2] = np.clip(200 * (start - d.xpos[s.root_body]) - 40 * d.qvel[free:free + 3], -40, 40)[:2] if i < n // 2 else 0.0
        d.xfrc_applied[s.root_body, 3:] = np.clip(hold * (12 * d.xmat[s.root_body].reshape(3, 3) @ err - 4 * d.qvel[free + 3:free + 6]), -8 * hold, 8 * hold)
        s.sim.step()
    mujoco.mj_forward(m, d)
    r = dict(root_pos=d.xpos[s.root_body].copy(), root_quat=d.xquat[s.root_body].copy(), q=dict(zip(s.hinge_names, np.clip(d.qpos[adr], s.range0[:, 0], s.range0[:, 1]))))
    if not above:
        return r
    lo, hi, heavy, low, side = {}, {}, 0.0, 0.0, 0.0
    for b in range(1, m.nbody):
        name = m.body(b).name.split('/')
        if name[0] != 'human':
            continue
        heavy, low, side = heavy + m.body_mass[b], low + m.body_mass[b] * (d.xipos[b, 2] < 0.65), side + m.body_mass[b] * (d.xipos[b, 0] - BED_MIDDLE)
        part = 'trunk' if name[1] in TRUNK else 'legs' if name[1].endswith(('thigh', 'shin', 'foot')) else 'other'
        for g in np.flatnonzero((m.geom_bodyid == b) & (m.geom_contype > 0)):
            R = d.geom_xmat[g].reshape(3, 3)
            at, half = d.geom_xpos[g, 0] + R[0] @ m.geom_aabb[g, :3], np.abs(R[0]) @ m.geom_aabb[g, 3:]
            lo[part], hi[part] = min(lo.get(part, 9), at - half), max(hi.get(part, -9), at + half)
    a, b = min(lo['trunk'], lo['legs']), max(hi['trunk'], hi['legs'])
    want_quat = want
    want = BED_MIDDLE + p.place[0] - (a + b) / 2                         # trunk and legs together in the middle, but the trunk stays on the flat part where it can
    room = FLAT[0] - lo['trunk'], FLAT[1] - hi['trunk']
    want = float(np.clip(want, *room)) if room[0] <= room[1] else sum(room) / 2
    mujoco.mju_subQuat(err, want_quat, np.array(r['root_quat']))
    trunk = [g for g in range(m.ngeom) if m.geom_contype[g] and m.body(int(m.geom_bodyid[g])).name in ('human/chest', 'human/waist', 'human/hips')]
    props = min(mujoco.mj_geomDistance(m, d, g, h, 0.3, None) for g in trunk for h in np.flatnonzero(bed) if m.geom_contype[h]) > PROPPED
    return r, want, float(low / heavy > 0.03) + float(np.linalg.norm(err) > ROLLED) + float(abs(side / heavy) > 0.25) + float(props), props


# With ``springs`` (card 450), for a person on the back and hands so far (m) above the chest. When caught cloth comes free, the edge comes to lie 5 cm before hands high above the chest. In 139 practice runs without these stops they would have stopped 22 in which
# nothing swung (9 with the edge more than 7 cm from the chin), and all 12 in which the edge swung over more than 5 % of the head
ABOVE = (0.08, 0.12, 0.17, 0.22)
PAST = (0.085, 0.07, 0.04, 0.005)           # the hands go at most so far (m) past the chin
TIGHT = (4.4, 4.2, 3.8, 3.4)                # N on one hand: the cloth is caught, and the hands go no further than to
SAFE = (0.03, 0.0, -0.03, -0.04)            # here (m past the chin)
RESTS, TUG = 0.15, 4.6                      # hands so far (m) above the chest: the edge between them rests on it; and they bring it no further on when one feels so much, N
NEAR = {True: (0.035, 0.06), False: (0.01, 0.015)}      # with ``retreat``: an edge nearer to the chin than the first is brought back to the second, m; on the back (True) more, because there it falls forwards by up to 3 cm when the hands go down
ROLLED, PROPPED = math.radians(30), 0.04     # further than this from how the person should lie, m of air under the whole trunk: laid again
TRUNK = ('chest', 'waist', 'hips', 'neck', 'right_pecs', 'left_pecs')


class Base:
    """One Stretch: wheels, lift and telescopic arm follow a goal of the gripper, with the port's motor speed and force limits."""

    def __init__(self, sim, robot, sign):
        self.sim, self.robot, self.sign = sim, robot, sign           # sign 1: at the person's right, faces the head end
        m = sim.model
        self.q = m.jnt_qposadr[m.actuator_trnid[robot.actuators, 0]]
        self.rate = np.asarray(robot.servo_rate, dtype=float)
        sim.set_servos(robot.actuators, self.rate, robot.servo_force_limit)
        self.x0, self.yaw0, self.jac = robot.base_pose()[0][0], sign * math.pi / 2, np.zeros((3, m.nv))
        self.dofs = [m.jnt_dofadr[m.joint(robot.n(j)).id] for j in (robot.lift_joint, *ARM_SEGMENTS)]

    def tip(self):
        return self.sim.data.site_xpos[self.robot.ee_site].copy()

    def command(self, goal, along, drive=True):
        """``along``: speed (m/s) along the bed that the goal itself has."""
        m, d, r = self.sim.model, self.sim.data, self.robot
        (x, _, _), w = r.base_pose()
        yaw = math.atan2(2 * (w[0] * w[3] + w[1] * w[2]), 1 - 2 * (w[2] ** 2 + w[3] ** 2))
        err = goal - self.tip()
        turn = self.yaw0 + float(np.clip((x - self.x0) * 2 * self.sign, -0.12, 0.12)) - yaw
        v = float(np.clip(along + 1.1 * err[1], -0.3, 0.3)) * self.sign if drive else 0.0
        spin = float(np.clip(2 * math.atan2(math.sin(turn), math.cos(turn)), -0.5, 0.5)) if drive else 0.0
        mujoco.mj_jacSite(m, d, self.jac, None, r.ee_site)
        J = np.column_stack([self.jac[:, self.dofs[0]], self.jac[:, self.dofs[1:]].sum(axis=1)])
        lift, arm = np.linalg.lstsq(J[[0, 2]], err[[0, 2]], rcond=None)[0]
        speed = np.array([(v + spin * 0.158) / 0.0508, (v - spin * 0.158) / 0.0508, np.clip(3 * lift, -0.15, 0.15), *[np.clip(3 * arm, -0.05, 0.05)] * 4, 0.0])
        q = d.qpos[self.q] + speed / self.rate                        # the servo's speed is rate x distance to its target
        q[2], q[3:7], q[7] = np.clip(q[2], 0, 1.1), np.clip(q[3:7], 0, 0.13), 0.0
        d.ctrl[r.actuators] = q


class LetGo(Exception):
    """Another method wants the hands to open now."""


def orders(task, goal, along, drive, over=False, rod=0.0):
    """The script's orders of this step as numbers from -1 to 1. For each hand: its speed along the bed (or towards the chair's back), and how far it shall go sideways and up; then 1 to let go."""
    out = []
    for b, g in zip(task.bases, goal - rod):
        err = g - b.tip()
        out += [np.clip(along + 1.1 * err[1], -FAST, FAST) / FAST if drive else 0.0, np.clip(err[0] / REACHES, -1, 1), np.clip(err[2] / REACHES, -1, 1)]
    return np.array([*out, 1.0 if over else -1.0])


def follow(task, order):
    """Moves the hands as ordered, with the same motors and limits as the script's."""
    if order is None or len(order) > 6 and order[6] > 0:
        raise LetGo
    for b, (along, side, up) in zip(task.bases, np.clip(np.asarray(order[:6], float), -1, 1).reshape(2, 3)):
        b.command(b.tip() + [REACHES * side, 0.0, REACHES * up], FAST * along)


class Cover:
    def __init__(self, seed: int, way: Way = Way()):
        self.way, self.person = way, resized(person(seed), way)
        self.nx, self.ny = round(way.width / CELL) + 1, round(way.length / CELL) + 1
        self._build()
        self._stage()
        self.area = Area(self)
        self.off = shift(seed, way.wrong)                                # where the robots take the person to be, minus where the person is
        self.eye = self.off if way.sees is None else shift(seed + 10 ** 6, way.sees)      # the same for the place where the edge has to stop
        self.peak = dict.fromkeys(('cloth', 'robot_person', 'robot_bed', 'robots', 'grip'), 0.0)
        self.now = self.pull = 0.0
        self.acted = False                                               # ``springs`` or ``retreat`` changed something in this run: where not, it is the run without them, step for step (card 493)
        self.forces, self.sim.on_substep = None, self._feel

    def _build(self):
        w, p = self.way, self.person
        s = scene.new_world(DT, (0, 0, -9.81), name='blanket_cover')
        scene.add_floor(s)
        s.worldbody.add_light(pos=[0, -1, 3], dir=[0, 0.3, -1], diffuse=[0.8, 0.8, 0.8])
        Bed.add_to_scene(s)
        size = size_of(p, w)
        self.human = SizedLyingHuman(size)
        self.human.add_to_scene(s, p.gender)
        self.robots = [Stretch(), Stretch(prefix='robot2/')]
        for robot, sign in zip(self.robots, (1, -1)):
            robot.add_to_scene(s, 'bed_bathing', np.array([CENTRE - sign * (w.width / 2 - w.inset + 0.55), START_Y - sign * 0.085, 0.09]), quat_from_euler([0, 0, sign * math.pi / 2]))
        for b in s.bodies:                                              # the robots touch each other, the person and the bed, not the blanket
            if b.name.startswith(('robot/', 'robot2/')):
                own, other = (2, 8) if b.name.startswith('robot/') else (8, 2)
                for g in b.geoms:
                    if (g.contype, g.conaffinity) == (2, 1):
                        g.contype, g.conaffinity = own, 1 | other
            elif b.name.startswith(('human/', 'furniture/')):
                for g in b.geoms:
                    if g.contype or g.conaffinity:
                        g.contype |= CLOTH_BIT
        if w.mattress is not None:                                      # the bed's shape a second time, only for the blanket; the person lies on the first, as before
            for b in s.bodies:
                for g in [g for g in b.geoms if g.name.startswith('furniture/bed_collision')]:
                    g.contype &= ~CLOTH_BIT
                    b.add_geom(name=g.name.replace('bed_collision', 'cloth_bed'), type=g.type, meshname=g.meshname, pos=g.pos, quat=g.quat, group=3, contype=CLOTH_BIT, conaffinity=0, density=0)
        kind, mass = 'type="grid" count="%d %d 1" spacing="%g %g %g"' % (self.nx, self.ny, CELL, CELL, CELL), w.density * w.width * w.length
        self.short = np.zeros(self.nx)                                  # how much shorter each strip of the sheet is
        if w.notch:                                                     # the same net, its strips in the middle shorter: a clean edge and no thin triangles
            deep, bottom, mouth = w.notch
            across, along = np.linspace(-w.width / 2, w.width / 2, self.nx), np.linspace(-w.length / 2, w.length / 2, self.ny)
            self.short = np.interp(np.abs(across), [bottom, mouth], [deep, 0.0])
            points = [(x, -w.length / 2 + (y + w.length / 2) * (1 - c / w.length), 0.0) for x, c in zip(across, self.short) for y in along]
            cells = [c for i in range(self.nx - 1) for j in range(self.ny - 1) for a in [i * self.ny + j] for c in ((a, a + self.ny, a + self.ny + 1), (a, a + self.ny + 1, a + 1))]
            kind = 'type="direct" point="%s" element="%s"' % (' '.join('%g' % v for q in points for v in q), ' '.join('%d' % v for c in cells for v in c))
            mass *= 1 - float(np.trapezoid(self.short, across)) / (w.width * w.length)
        xml = ('<mujoco><worldbody><flexcomp name="sheet" %s pos="%g %g 0.755" radius="0.008" dim="2" mass="%g" rgba="0.36 0.56 0.86 1">'
               '<edge equality="true" damping="0.02"/><contact condim="3" solref="0.01 1" selfcollide="none" contype="0" conaffinity="%d" friction="%g"/></flexcomp></worldbody></mujoco>'
               % (kind, CENTRE, START_Y - w.length / 2, mass, CLOTH_BIT, w.friction))
        s.attach(mujoco.MjSpec.from_string(xml), frame=s.worldbody.add_frame(), prefix='blanket/')
        tray = s.worldbody.add_body(name='tray', pos=[CENTRE, START_Y - 0.05 - w.length / 2, 0.70])
        tray.add_geom(name='tray', type=mujoco.mjtGeom.mjGEOM_BOX, size=[w.width / 2 + 0.02, w.length / 2 - 0.01, 0.035], rgba=[0.45, 0.48, 0.5, 1], contype=1 | CLOTH_BIT, conaffinity=1)
        k = round(w.inset / CELL)
        self.corners = [(k + 1) * self.ny - 1, (self.nx - k) * self.ny - 1]              # the held points of the front edge, at the person's right and left
        for i, (robot, v) in enumerate(zip(self.robots, self.corners)):
            e = s.add_equality(name='grip%d' % i, type=mujoco.mjtEq.mjEQ_CONNECT, objtype=mujoco.mjtObj.mjOBJ_BODY, name1=robot.n(robot.end_effector_body), name2='blanket/sheet_%d' % v, active=False)
            e.solref, e.solimp = [0.02, 1], [0.9, 0.95, 0.001, 0.5, 2]
        m = s.compile()
        for robot in self.robots:
            robot.finalize(m)
        contact.apply(m)
        Bed.set_friction(m)
        for g in [g for g in range(m.ngeom) if m.geom(g).name.startswith('furniture/cloth_bed')]:
            m.geom_condim[g], m.geom_friction[g], m.geom_priority[g] = 4, w.mattress, 1      # all but the number as Bed.set_friction
        for robot in self.robots:
            robot.contact_settings(m)
        if w.smooth:
            g = m.geom('tray').id
            m.geom_friction[g, 0], m.geom_priority[g] = 0.2, 1
        self.sim = sim = Simulator(m, DT, [0, 0, -9.81], SUBSTEPS)
        self.human.bind(sim, p.gender)
        lies = settle(p, size, w.in_bed)
        self.human.lie(lies, 1.0, 'none', np.zeros(0))
        self.low = 0.0
        down = w.bed_side if w.bed_side is not None and abs(p.roll) > 45 else w.bed_down
        if down:
            sim.forward()
            top = Area(self).highest(np.inf)                             # as high as the hands have to go over it, against as high as they go
            missing = top + ((w.above_body or 0.0) if w.bed_for is None else w.bed_for) - HIGHEST
            self.low = float(min(missing, down)) if (top > HIGHEST - 0.03 if w.only_high else missing >= 0.05) else 0.0      # for less than 5 cm nobody moves a bed
            for b in range(1, m.nbody):
                if m.body_parentid[b] == 0 and (m.body(b).name == 'tray' or m.body(b).name.startswith('furniture/')):
                    m.body_pos[b, 2] -= self.low
            self.human.lie(dict(lies, root_pos=lies['root_pos'] - [0, 0, self.low]), 1.0, 'none', np.zeros(0))
        for robot in self.robots:
            robot.bind(sim)
            for j, v in ((robot.lift_joint, 1.025), *((a, 0.05) for a in ARM_SEGMENTS), ('joint_wrist_yaw', 0)):
                sim.data.qpos[m.jnt_qposadr[m.joint(robot.n(j)).id]] = v
            robot.set_floor_friction(0.8)
        sim.forward()
        self.aside = np.zeros(2)
        if w.clear is not None:                                         # the arm is let out as far as the base stands further out, so the hand is where it was
            shape = Area(self)
            for i, (robot, sign) in enumerate(zip(self.robots, (1, -1))):
                reach = float((sign * (CENTRE - shape.x[(shape.top > 0).any(axis=1)])).max())
                self.aside[i] = np.clip(reach + 0.10 - (w.width / 2 - w.inset + 0.55 - 0.17), 0.0, 0.24)      # 17 cm: from the base's middle to its side
                sim.data.qpos[robot.base_free_qadr] -= sign * self.aside[i]
                for a in ARM_SEGMENTS:
                    sim.data.qpos[m.jnt_qposadr[m.joint(robot.n(a)).id]] += self.aside[i] / 4
            sim.forward()
        self.bases = [Base(sim, robot, sign) for robot, sign in zip(self.robots, (1, -1))]
        self.grips = [m.equality('grip%d' % i).id for i in range(2)]
        self.triangles = np.array([t for i in range(self.nx - 1) for j in range(self.ny - 1) for a in [i * self.ny + j] for t in ((a, a + self.ny, a + self.ny + 1), (a, a + self.ny + 1, a + 1))])
        self.robot_geoms = [list(r.geoms) for r in self.robots]
        self.bed_geoms = [g for g in range(m.ngeom) if m.geom(g).name.startswith('furniture/bed_collision') or m.geom(g).name == 'tray']

    def _stage(self):
        """Before the first step: the blanket slopes from the tray up to the grippers, which hold its front corners."""
        m, d = self.sim.model, self.sim.data
        tips, old = np.array([b.tip() for b in self.bases]), d.flexvert_xpos.copy()
        back = 0.745 - self.low
        up = float(tips[:, 2].mean()) - back
        run, front = math.sqrt(self.way.length ** 2 - up ** 2), float(tips[:, 1].mean())
        for i, x in enumerate(np.linspace(tips[0, 0] - self.way.inset, tips[1, 0] + self.way.inset, self.nx)):
            for j, t in enumerate(np.linspace(0, 1, self.ny)):
                k = i * self.ny + j
                a = m.jnt_qposadr[m.body_jntadr[int(m.flex_vertbodyid[k])]]
                q = t * (1 - self.short[i] / self.way.length)       # a shorter strip ends before the hands' line
                d.qpos[a:a + 3] += np.array([x, front - run * (1 - q), back + up * q]) - old[k]
        self.sim.forward()
        for robot, e, v in zip(self.robots, self.grips, self.corners):
            b = m.body(robot.n(robot.end_effector_body)).id
            m.eq_data[e, :3], m.eq_data[e, 3:6] = d.xmat[b].reshape(3, 3).T @ (d.flexvert_xpos[v] - d.xpos[b]), 0.0
            d.eq_active[e] = True
        self.sim.forward()

    def _feel(self):
        """Forces after every physics step: sums of the contacts' sizes, N."""
        if self.forces is None:
            self.forces = Forces(self.sim, both=self.robot_geoms[0] + self.robot_geoms[1], one=self.robot_geoms[0], two=self.robot_geoms[1], person=self.human.geoms, bed=self.bed_geoms)
        f = self.forces
        f.read()
        self.now, self.pull = f.cloth('person'), f.grip(self.grips)
        for k, v in dict(cloth=self.now, robot_person=f.between('both', 'person'), robot_bed=f.between('both', 'bed'), robots=f.between('one', 'two'), grip=self.pull).items():
            self.peak[k] = max(self.peak[k], float(v))

    def pulls(self):
        """The force on each robot's hand from the blanket, N."""
        return np.array([self.forces.grip([e]) for e in self.grips])

    def under(self, b, tip):
        """The highest point of the person under a robot's hand and arm, where the robot takes the person to be; -9 where there is none."""
        a = self.area
        across, along = b.sign * (tip[0] - a.x - self.off[0]), a.y + self.off[1] - tip[1]
        z = a.top[(across > -0.10) & (across < 0.60)][:, np.abs(along) < 0.13]
        return float(z.max() + self.off[2]) if z.size and z.max() > 0 else -9.0

    def gap(self):
        """The smallest distance (m, along the bed) from the blanket's front edge to the head, over the head's whole width; below 0: under or past its chin."""
        V = self.sim.data.flexvert_xpos[self.ny - 1::self.ny]
        k = np.argsort(V[:, 0])
        return float((self.area.chin + self.eye[1] - np.interp(self.area.chin_x + self.eye[0], V[k, 0], V[k, 1])).min())

    def chest(self):
        """The chest's highest point in the 20 cm below the head, m."""
        a = self.area
        return float(a.top[a.body & (np.abs(a.x[:, None] - a.middle) < 0.25) & (a.y[None, :] > a.head_y - 0.20) & (a.y[None, :] < a.head_y)].max())

    def stops(self, high):
        """For hands at this height: how far (y) they go at most, how far when they feel that the cloth is caught, and which pull says so, N."""
        chin, over = self.area.head_y + self.eye[1], high - self.chest() - self.off[2]
        return chin + float(np.interp(over, ABOVE, PAST)), chin + float(np.interp(over, ABOVE, SAFE)), float(np.interp(over, ABOVE, TIGHT))

    def run(self, watch=None, pilot=None):
        """One whole try; returns the numbers of a row. ``watch(self, phase)`` is called after every control step.
        ``pilot(self, orders)``: another method moves the hands until they let go; it gets the script's orders and gives its own, or None to let go (card 401)."""
        w, tips = self.way, np.array([b.tip() for b in self.bases])
        goal, seen = tips.copy(), []

        def step(phase, along=0.0, drive=True):
            if w.clear is not None and self.peak['robot_person'] > 2:
                raise RuntimeError('stopped: a robot touched the person, %.0f N' % self.peak['robot_person'])
            if pilot is None or phase == 'let go':
                for b, g in zip(self.bases, goal):
                    b.command(g if w.clear is None else [g[0], g[1], max(g[2], min(self.under(b, b.tip()) + w.clear, HIGHEST))], along, drive)
            else:
                follow(self, pilot(self, orders(self, goal, along, drive, phase == 'hold on')))
            self.sim.step()
            seen.append((phase, *self.area.look(head_only=phase != 'let go' and len(seen) % 5)))
            if watch:
                watch(self, phase)
            if self.peak['cloth'] > 60 or self.peak['robot_bed'] > 60:
                raise RuntimeError('stopped: stuck, cloth %.0f N, robot on the bed %.0f N' % (self.peak['cloth'], self.peak['robot_bed']))

        head_y, highest = self.area.head_y + self.off[1], lambda y: self.area.highest(y - self.off[1]) + self.off[2]
        high_at = lambda y: float(np.clip(highest(y) + w.above_body, 0.95 - self.low, HIGHEST))         # noqa: E731
        flat = abs(self.person.roll) < 45                                # on the back; on the side the chest is as high as the hands, and the edge rests on it all the time
        furthest, safe, tight_n = self.stops(1.075 if w.above_body is None else high_at(head_y)) if w.springs and flat else (head_y + 0.25, np.inf, np.inf)
        end = min(head_y + 0.25, furthest) if w.edge is not None else 0.29 if w.below_head is None else head_y - w.below_head
        high = 1.075 if w.above_body is None else high_at(min(end, head_y))
        self.acted = w.above_body is not None and high != high_at(head_y)      # only ``springs`` stops below the chin
        goal[:, 2] = high
        ridge = highest(head_y) > high - 0.03 or (self.low > 0 and highest(head_y) + self.low > HIGHEST - 0.03)      # a body this high over the mattress, also after the bed went down
        lay = w.lay_ridge if ridge and w.lay_ridge is not None else w.lay
        goal[:, 0] += np.array([-1, 1]) * (w.ridge if ridge and w.ridge is not None else w.taut)
        if w.centre:
            goal[:, 0] += float(np.clip(self.area.middle + self.off[0] - goal[:, 0].mean(), -0.12, 0.12))
        if w.clear is not None:
            for b, x in zip(self.bases, goal[:, 0]):
                over = max(self.under(b, np.array([x, y, 0.0])) for y in np.arange(tips[0, 1], min(end, head_y) + 0.01, 0.05))
                if over > HIGHEST - 0.02:
                    raise RuntimeError('not started: the person lies higher than a hand goes, %.2f m' % over)
        try:
            for _ in range(10):
                step('lift', drive=False)
            again = 0
            for _ in range(400):
                if w.loosen and not flat and self.pull > w.loosen[0] and min(b.tip()[1] for b in self.bases) > 0.0:
                    goal[:, 1] = [b.tip()[1] for b in self.bases]
                    if again >= w.loosen[2]:
                        break
                    again += 1
                    for _ in range(round(w.loosen[1] / 0.02)):
                        goal[:, 1] -= 0.02
                        step('loosen')
                    for _ in range(3):
                        step('loosen')
                v = w.speed * (0.25 if w.near and self.gap() <= w.edge + w.near else 1.0)
                go = np.ones(2, bool) if w.give is None else self.pulls() <= w.give
                goal[go, 1] = np.minimum(goal[go, 1] + v * DT * SUBSTEPS, end)
                self.acted |= bool(w.springs and goal[:, 1].max() >= end)
                step('carry', v if goal[0, 1] < end else 0.0)
                if w.edge is not None and self.gap() <= w.edge + w.early:
                    goal[:, 1] = [b.tip()[1] for b in self.bases]
                    break
                if goal[0, 1] >= end and min(b.tip()[1] for b in self.bases) > end - 0.015:
                    break
                if self.pull > tight_n and min(b.tip()[1] for b in self.bases) > safe:
                    self.acted = True
                    goal[:, 1] = [b.tip()[1] for b in self.bases]
                    break
            line = min(self.area.head_y + self.off[1] - (w.edge or 0.0), goal[0, 1])     # by now a camera may know better where the head is
            last, (near, enough) = line - w.retreat, NEAR[flat]
            if w.back:
                want = near
                for i in range(120 if w.retreat else 60):
                    self.acted |= i >= 60
                    goal[:, 1] = np.maximum(goal[:, 1] - 0.02, line)
                    step('back')
                    if max(b.tip()[1] for b in self.bases) < line + 0.02:
                        if line <= last or self.gap() >= want:
                            break
                        line, want, self.acted = max(line - 0.02, last), enough, True
            goal[:, 2] = 0.99 if lay is None else MATTRESS - self.low + lay
            goal[:, 0] += np.array([-1, 1]) * w.spread
            stop, down = goal[:, 1].copy(), goal[:, 2].copy()
            if w.springs and flat and self.gap() > w.edge + 0.03 and self.chest() + self.off[2] + RESTS < high:
                self.acted = True
                goal[:, 2] = np.maximum(self.chest() + self.off[2] + RESTS, down)
                far = self.area.head_y + self.eye[1] + 0.05              # an edge that rests on the chest springs to 4 cm behind the hands
                for _ in range(60):
                    goal[:, 1] = np.clip(goal[:, 1] + np.clip(self.gap() - w.edge, -0.02, 0.01), last, np.maximum(stop, far))
                    step('lay down')
                    if max(abs(b.tip()[2] - goal[0, 2]) for b in self.bases) < 0.02 and (self.gap() < w.edge + 0.01 or min(b.tip()[1] for b in self.bases) > far - 0.02) or self.pull > TUG:
                        break
                for _ in range(40):                                     # and back, so that they do not go down with the cloth drawn tight
                    goal[:, 1] = np.maximum(goal[:, 1] - 0.02, np.minimum(line, goal[:, 1]))
                    step('lay down')
                    if max(b.tip()[1] for b in self.bases) < line + 0.02:
                        break
                goal[:, 2] = down
            for i in range(60):
                tight = self.pulls() > w.yields if w.yields else np.zeros(2, bool)
                if tight.any():
                    goal[tight, 2] = [b.tip()[2] + 0.005 for b, x in zip(self.bases, tight) if x]
                elif w.retreat and self.gap() < near:
                    self.acted = True
                    goal[:, 1] = np.maximum(goal[:, 1] - 0.02, last)
                elif w.follow:
                    goal[:, 1] = np.clip(goal[:, 1] + np.clip(self.gap() - w.edge, -0.01, 0.01), last if w.retreat else stop - 0.03, stop + w.follow)
                step('lay down')
                if w.feel is not None and self.pull > w.feel:
                    goal[:, 2] = np.maximum(goal[:, 2], [b.tip()[2] for b in self.bases])
                if i >= 14 and (tight.any() and i >= 25 or max(np.abs(b.tip() - (g if w.clear is None else [g[0], g[1], max(g[2], min(self.under(b, b.tip()) + w.clear, HIGHEST))]))[[0, 2]].max() for b, g in zip(self.bases, goal)) < 0.015 and not (w.follow and self.gap() > w.edge + 0.005 and goal[0, 1] < stop[0] + w.follow - 0.001) and not (w.retreat and self.gap() < near and goal[0, 1] > last + 0.001)):
                    break
            while pilot is not None:                                    # the script would let go now
                step('hold on')
        except LetGo:
            goal[:] = [b.tip() for b in self.bases]
        self.sim.data.eq_active[self.grips] = False
        for i in range(40):
            if w.leave == 'out' and i < 12:
                goal[:, 0] = [b.tip()[0] - b.sign * 0.05 for b in self.bases]
            else:
                goal[:, 2] = 1.075
            step('let go', drive=False)
        after = [s for s in seen if s[0] == 'let go']
        if not np.isfinite(self.sim.data.qpos).all():
            raise FloatingPointError('nonfinite')
        over = self.area.last
        return dict(neck_end=float(over[self.area.neck].mean()) if self.area.neck.any() else 0.0, cover_end=after[-1][1], cover_min=min(s[1] for s in after), head_max=max(s[2] for s in seen), head_after=max(s[2] for s in after), cloth_n=self.peak['cloth'], cloth_rest_n=self.now,
                    robot_person_n=self.peak['robot_person'], robot_bed_n=self.peak['robot_bed'], robots_n=self.peak['robots'], grip_n=self.peak['grip'], seconds_task=len(seen) * DT * SUBSTEPS,
                    **self.area.bare())


def raster(T, xs, ys, only=None):
    """Triangles (n x 3 corners x 3) drawn on the grid xs, ys: the largest third coordinate over each cell, -9 where there is none."""
    z = np.full((len(xs), len(ys)), -9.0)
    lo, hi = T.min(axis=1), T.max(axis=1)
    x, y = (xs, ys) if only is None else (xs[only.any(axis=1)], ys[only.any(axis=0)])
    k = (hi[:, 0] >= x[0]) & (lo[:, 0] <= x[-1]) & (hi[:, 1] >= y[0]) & (lo[:, 1] <= y[-1])
    cells = np.stack([np.searchsorted(xs, lo[:, 0]), np.searchsorted(xs, hi[:, 0]), np.searchsorted(ys, lo[:, 1]), np.searchsorted(ys, hi[:, 1])], axis=1)
    A, B, C = T[:, 0], T[:, 1], T[:, 2]
    D = (B[:, 0] - A[:, 0]) * (C[:, 1] - A[:, 1]) - (C[:, 0] - A[:, 0]) * (B[:, 1] - A[:, 1])
    k &= (cells[:, 0] < cells[:, 1]) & (cells[:, 2] < cells[:, 3]) & (np.abs(D) >= 1e-12)
    for (a, b, c), (i0, i1, j0, j1), det in zip(T[k].tolist(), cells[k].tolist(), D[k].tolist()):
        X, Y = xs[i0:i1, None] - a[0], ys[None, j0:j1] - a[1]
        u, v = (X * (c[1] - a[1]) - Y * (c[0] - a[0])) / det, (Y * (b[0] - a[0]) - X * (b[1] - a[1])) / det
        h_ = np.where((u >= 0) & (v >= 0) & (u + v <= 1), a[2] + u * (b[2] - a[2]) + v * (c[2] - a[2]), -9.0)
        z[i0:i1, j0:j1] = np.maximum(z[i0:i1, j0:j1], h_)
    return z


class Area:
    """The body seen from straight above on a 1 cm grid, and which part of it has blanket over it."""
    PARTS = dict(bare_chest=('chest', 'pecs'), bare_arms=('upperarm', 'forearm', 'hand'), bare_middle=('waist', 'hips', 'thigh'), bare_shins=('shin',), bare_feet=('foot',))

    def __init__(self, cover, cell=0.01):
        self.cover = cover
        m, d = cover.sim.model, cover.sim.data
        geoms = list(cover.human.geoms)
        P, R = d.geom_xpos[geoms], m.geom_rbound[geoms]
        self.x, self.y = np.arange((P[:, 0] - R).min(), (P[:, 0] + R).max(), cell), np.arange((P[:, 1] - R).min(), (P[:, 1] + R).max(), cell)
        self.top, who = np.full((len(self.x), len(self.y)), -9.0), np.full((len(self.x), len(self.y)), -1)
        down = np.array([0, 0, -1.0])
        for k, g in enumerate(geoms):
            pos, mat, size, kind = P[k].copy(), d.geom_xmat[g].copy(), m.geom_size[g].copy(), int(m.geom_type[g])
            for i in np.flatnonzero(abs(self.x - pos[0]) <= R[k]):
                for j in np.flatnonzero(abs(self.y - pos[1]) <= R[k]):
                    at = np.array([self.x[i], self.y[j], 3.0])
                    t = mujoco.mj_rayMesh(m, d, g, at, down, None) if kind == mujoco.mjtGeom.mjGEOM_MESH else mujoco.mju_rayGeom(pos, mat, size, at, down, kind, None)
                    if t >= 0 and 3 - t > self.top[i, j]:
                        self.top[i, j], who[i, j] = 3 - t, k
        self.part = np.array([m.body(int(m.geom_bodyid[g])).name.split('/')[-1] for g in geoms] + [''])[who]
        self.head, self.neck = self.part == 'head', self.part == 'neck'
        self.body = (who >= 0) & ~self.head & ~self.neck
        self.head_y = float(self.y[self.head.any(axis=0)].min())
        wide = self.head.any(axis=1)
        self.chin_x, self.chin = self.x[wide], np.array([self.y[c].min() for c in self.head[wide]])      # the head's lower outline
        across = self.x[self.body.any(axis=1)]
        self.middle = float(across[0] + across[-1]) / 2
        self.last = None

    def highest(self, before):
        """The body's highest point on the way to ``before`` (y)."""
        return float(self.top[:, self.y < before][self.body[:, self.y < before]].max())

    def sheet(self, only=None):
        """Height of the blanket over each cell, -9 where there is none; ``only``: just around these cells."""
        return raster(self.cover.sim.data.flexvert_xpos[self.cover.triangles], self.x, self.y, only)

    def look(self, head_only=False):
        """(share of the body without head and neck that is covered, share of the head that is covered)."""
        over = self.sheet(self.head if head_only else None) > self.top - 0.01
        if not head_only:
            self.last = over
        return None if head_only else float(over[self.body].mean()), float(over[self.head].mean())

    def bare(self):
        """Which parts are bare at the end, as shares of the whole body's area."""
        n = self.body.sum()
        return {k: float((self.body & ~self.last & np.array([[q.endswith(v) for q in row] for row in self.part])).sum() / n) for k, v in self.PARTS.items()}
