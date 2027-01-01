"""Two mobile Stretch robots lay an open bib on the chest of a person in a wheelchair, let go and move away.

The task, the bib and the first controller are Dot's (OpenAI; dot-tasks PR 87). Here every person is drawn at random (man or woman,
size, posture), the robots' motors have the port's own speed and force limits, and what counts is the share of the chest, seen from
the front, that has the bib over it.

Not real: the grip (each robot holds one shoulder strap by an equality constraint until it lets go; nothing slips), the start (the
bib hangs ready between the grippers), the bib passes through the robots, the person does not move and the robots know the body's shape.
"""
import math
from dataclasses import dataclass
from typing import Optional

import mujoco
import numpy as np

from assistive_mujoco.closed import ask
from assistive_mujoco.core import contact, scene
from assistive_mujoco.core.sim import Simulator
from assistive_mujoco.core.transforms import quat_from_euler
from assistive_mujoco.envs.agents.furniture import Wheelchair
from assistive_mujoco.envs.agents.human import Human
from assistive_mujoco.envs.agents.stretch import ARM_SEGMENTS, Stretch
from assistive_mujoco.envs.human_creation import SITTING_POSE, SeatedPoser, add_human
from tools.blanket_cover.scene import Base, Forces, LetGo, follow, orders, raster, resized, shift, size_of

DT, SUBSTEPS = 0.005, 20                   # physics step; physics steps per control step (0.1 s)
DX = 0.05                                  # the bib's mesh, m
CLOTH_BIT = 4
TAB, CATCH, HOLD = 0.006, 0.008, 6.0        # tabs: radius (m); their magnets catch below this gap (m) and hold up to this force (N, Dot's value)
HEADREST, BACKREST = 0.15, 1.07          # beside the headrest (m from the chair's middle) and above the backrest (height, m) a clip is clear of them
REACH = 1.115                              # the highest a Stretch holds its hand, m

# name: (lean forward, lean to the person's left, head nods down) in degrees
POSTURES = {
    'upright': (0, 0, 0),
    'leaning forward': (12, 0, 0),
    'leaning back': (-10, 0, 0),
    'leaning left': (0, 10, 0),
    'leaning right': (0, -10, 0),
    'head down': (4, 0, 25),
}


class NoForce(ArithmeticError):
    """A force was read that is no number, or below 0 N. No RuntimeError: tools/classic/beds.py takes those for a robot that is stuck, a miss."""


def a_force(name, newtons):
    """This reading, N. max() would pass over one that is no number and keep the largest before it, and the magnet would hold."""
    if not (np.isfinite(newtons) and newtons >= 0):
        raise NoForce('%s: %s N' % (name, newtons))
    return float(newtons)


@dataclass(frozen=True)
class Way:
    """The bib and how it is brought. The default is Dot's V4; ``None`` means: the same place for everybody, as there."""
    width: float = 0.4
    panel: float = 0.40                    # length of the closed part, m
    straps: float = 0.25                   # length of the open part: the two shoulder straps, m
    neck: float = 0.125                    # half the width of the opening, m
    mass: Optional[float] = 0.14            # kg; None: ``density`` times the area
    density: float = 0.64                  # kg per square metre, as Dot's
    weights: float = 0.10                  # extra weight in the ends of the straps, kg together
    inner: int = 0                         # the hands hold the straps this many mesh columns inside their outer edge
    above: Optional[float] = None          # the hands pass this far above the shoulders, at most as high as they reach; None: at 1.123 m
    behind: Optional[float] = None         # and stop this far behind the neck's middle; None: at y = 0.25 m
    collar: Optional[float] = None         # instead: go on until the lowest point of the opening is this far below the neck's base; negative: above it
    apart: Optional[float] = None          # the hands' distance from the neck's middle over the shoulders, m; None: as they start
    clear: Optional[float] = None          # while they pass the head they stay at least this far beside it, m
    close: Optional[float] = None          # behind it they come together to this distance from the neck's middle, m
    ahead: float = 0.0                     # a neck this far ahead of the chair's middle (m, times this number) moves ``collar`` back: leaning forward
    chair: bool = False                    # the clips keep clear of the wheelchair: beside its headrest and above its backrest
    lower: Optional[float] = None          # they let go this far above the shoulders; None: at 1.105 m
    speed: float = 0.10
    rod: Optional[tuple] = None            # the strap is held by a clip on a rod that reaches this far (inwards, up; m) from the hand
    wrong: float = 0.0                     # the robots take the person to be this far (m) from where the person is, in a random direction
    tabs: Optional[float] = None           # a stiff tab with a magnet in the hem of each strap reaches this far inwards from the clip (m); they catch each other behind the neck
    pass_by: float = 0.03                  # with tabs: their tips pass the head this far beside it, m
    hold: float = HOLD                     # the magnets let go above this force, N; 0: same tabs and movement, but nothing holds them together
    corridor: float = 0.4                  # and meet behind the neck, at this share of the room in front of the headrest
    high: float = 0.09                     # and this far above the base of the neck, m (the hands stay above the shoulders where they can reach)
    over: float = 0.0                      # they pass the head this much (m) higher and only go down to that height behind it: the straps do not rub over the shoulders on the way (card 415)
    down: float = 0.0                      # and are lowered by this much before the hands let go, m
    friction: float = 0.9                  # of the bib on everything on everything; dry skin on a hospital fabric about 0.42
    thick: float = 0.0                     # another thickness of trunk and limbs than the person's own (0: as drawn, 0.92 to 1.12)
    tall: float = 0.0                      # another height than the person's own (0: as drawn, 0.92 to 1.08)
    body: Optional[tuple] = None           # thickness of arms, trunk, legs, neck and shoulders apart (tools/thick_bodies/sizes.py); None: all as ``thick``


@dataclass(frozen=True)
class Person:
    seed: int
    gender: str
    height: float
    radius: float
    posture: str
    lean: tuple                            # degrees: forward, left, head down
    arms: tuple                            # changes of the arm angles, degrees


def person(seed: int) -> Person:
    """The person of this seed: the postures take turns, everything else is drawn."""
    ask(seed)
    rng = np.random.default_rng([323, seed])
    name = list(POSTURES)[seed % len(POSTURES)]
    return Person(seed, ('female', 'male')[int(rng.integers(2))], float(rng.uniform(0.92, 1.08)), float(rng.uniform(0.92, 1.12)), name,
                  tuple(v + float(rng.uniform(-3, 3)) for v in POSTURES[name]), tuple(rng.uniform(-10, 10, 4)))


class Seated(Human):
    def __init__(self, size):
        super().__init__(live_joints=())
        self.size = size

    def add_to_scene(self, spec, gender):
        add_human(spec, gender, self.live_joints, size=self.size)

    def bind(self, sim, gender):
        self._posers[gender] = SeatedPoser(gender, sim.model, self.live_joints, size=self.size)
        super().bind(sim, gender)

    def sit(self, p: Person):
        """The chest leans about the hips, which stay where they are: the waist joints take the lean back."""
        poser = self.poser
        m, d = poser.ref, poser.ref_data
        angles = dict(SITTING_POSE)
        for k, v in zip(('j_right_shoulder_x', 'j_left_shoulder_x', 'j_right_elbow', 'j_left_elbow'), p.arms):
            angles[k] = angles.get(k, 0.0) + math.radians(v)
        angles['j_head_x'] = math.radians(p.lean[2])
        rng = poser.joint_ranges(1.0)
        q = np.clip(poser.configuration(angles), rng[:, 0], rng[:, 1])
        d.qpos[m.jnt_qposadr] = q
        mujoco.mj_kinematics(m, d)
        hips, chest = m.body('hips').id, m.body('chest').id
        at, turn, start = d.xpos[hips].copy(), d.xquat[hips].copy(), m.body_pos[chest].copy()
        root = quat_from_euler([math.radians(p.lean[0]), math.radians(p.lean[1]), 0])
        waist = [poser.ref_index[j] for j in ('j_waist_x', 'j_waist_y', 'j_waist_z')]

        def off(w):
            q[waist] = w
            poser.apply_configuration(q, 1.0, start, root)
            keep = m.body_quat[chest].copy()
            m.body_quat[chest] = root
            mujoco.mj_kinematics(m, d)
            m.body_quat[chest] = keep
            e = np.zeros(3)
            mujoco.mju_subQuat(e, turn, d.xquat[hips])
            return e
        w = np.zeros(3)
        for _ in range(8):                                             # Newton steps with a numeric derivative
            e = off(w)
            J = np.column_stack([(off(w + 1e-4 * np.eye(3)[k]) - e) / 1e-4 for k in range(3)])
            w = np.clip(w - np.linalg.lstsq(J, e, rcond=None)[0], rng[waist, 0], rng[waist, 1])
        self.left = float(np.linalg.norm(off(w)))                       # what the waist's range does not allow, rad
        poser.apply_configuration(q, 1.0, start + at - d.xpos[hips], root)


class Bib:
    def __init__(self, seed: int, way: Way = Way()):
        self.way, self.person = way, resized(person(seed), way)
        self._shape()
        self._build()
        self.view, self.off = View(self), shift(seed, way.wrong)
        self._stage()
        self.peak = dict.fromkeys(('cloth', 'neck', 'robot_person', 'robot_chair', 'robots', 'grip'), 0.0)
        self.forces, self.sim.on_substep = None, self._feel

    def _shape(self):
        """The flat bib: x across, z up from the lower edge; the opening is cut out of the upper part."""
        w = self.way
        nx, nz, rows = round(w.width / DX) + 1, round((w.panel + w.straps) / DX) + 1, round(w.straps / DX)
        x = (np.arange(nx) - (nx - 1) / 2) * DX
        at, self.flat, tri = {}, [], []
        for i in range(nx):
            for j in range(nz):
                strap = j >= nz - rows
                if strap and abs(x[i]) < w.neck - 0.03:
                    continue
                at[i, j] = len(self.flat)
                self.flat.append([math.copysign(w.neck, x[i]) if strap and abs(x[i]) < w.neck + 0.02 else x[i], 0.0, j * DX])
        for i in range(nx - 1):
            for j in range(nz - 1):
                if all(k in at for k in ((i, j), (i + 1, j), (i, j + 1), (i + 1, j + 1))):
                    a, b, c, e = at[i, j], at[i + 1, j], at[i, j + 1], at[i + 1, j + 1]
                    tri += [(a, b, e), (a, e, c)]
        self.flat, self.triangles = np.array(self.flat), np.array(tri)
        area = sum(np.linalg.norm(np.cross(self.flat[b] - self.flat[a], self.flat[c] - self.flat[a])) / 2 for a, b, c in tri)
        self.mass = w.density * area if w.mass is None else w.mass
        self.held = [at[w.inner, nz - 1], at[nx - 1 - w.inner, nz - 1]]
        self.ends = [k for (i, j), k in at.items() if j >= nz - 2]
        self.sewn = [at[w.inner + 2, nz - 1], at[nx - 3 - w.inner, nz - 1]]                             # where a tab's other end is sewn to the hem
        self.rim = [k for (i, j), k in at.items() if j == nz - rows - 1 and abs(x[i]) < w.neck - 0.03]     # the lowest edge of the opening

    def _build(self):
        w, p = self.way, self.person
        s = scene.new_world(DT, (0, 0, -9.81), name='bib_place')
        scene.add_floor(s)
        s.worldbody.add_light(pos=[0, -2, 3], dir=[0, 0.3, -1], diffuse=[0.9, 0.9, 0.9])
        Wheelchair.add_to_scene(s, arm_mount=False)
        self.human = Seated(size_of(p, w))
        self.human.add_to_scene(s, p.gender)
        self.robots = [Stretch(), Stretch(prefix='robot2/')]
        for robot, sign in zip(self.robots, (1, -1)):
            robot.add_to_scene(s, 'dressing', np.array([-0.95 * sign, -0.45 - 0.085 * sign, 0.09]), quat_from_euler([0, 0, sign * math.pi / 2]))
        self.rod = np.zeros((2, 3)) if w.rod is None else np.array([[w.rod[0], 0, w.rod[1]], [-w.rod[0], 0, w.rod[1]]])
        if w.rod is not None:
            for robot in self.robots:
                s.body(robot.n(robot.end_effector_body)).add_geom(name=robot.n('rod'), type=mujoco.mjtGeom.mjGEOM_CAPSULE, size=[0.006, math.hypot(*w.rod) / 2 - 0.01, 0], mass=0, contype=2, conaffinity=1, rgba=[0.25, 0.25, 0.28, 1])
        for b in s.bodies:                                              # the robots touch each other, the person and the chair, not the bib
            if b.name.startswith(('robot/', 'robot2/')):
                own, other = (2, 8) if b.name.startswith('robot/') else (8, 2)
                for g in b.geoms:
                    if (g.contype, g.conaffinity) == (2, 1):
                        g.contype, g.conaffinity = own, 1 | other
            elif b.name.startswith(('human/', 'furniture/')):
                for g in b.geoms:
                    if g.contype or g.conaffinity:
                        g.contype |= CLOTH_BIT
        xml = ('<mujoco><worldbody><flexcomp name="bib" type="direct" dim="2" point="%s" element="%s" pos="0 -.7 .45" radius=".004" mass="%g" rgba=".17 .60 .81 1"><edge equality="true" damping=".02"/>'
               '<contact condim="3" solref=".01 1" selfcollide="none" contype="0" conaffinity="%d" friction="%g"/></flexcomp></worldbody></mujoco>'
               % (' '.join(map(str, self.flat.ravel())), ' '.join(map(str, self.triangles.ravel())), self.mass, CLOTH_BIT, w.friction))
        s.attach(mujoco.MjSpec.from_string(xml), frame=s.worldbody.add_frame(), prefix='cloth/')
        def tie(name, one, two):
            e = s.add_equality(name=name, type=mujoco.mjtEq.mjEQ_CONNECT, objtype=mujoco.mjtObj.mjOBJ_BODY, name1=one, name2=two, active=False)
            e.solref, e.solimp = [0.015, 1], [0.9, 0.95, 0.001, 0.5, 2]
        for i, (robot, v) in enumerate(zip(self.robots, self.held)):
            hand = robot.n(robot.end_effector_body)
            if w.tabs is None:
                tie('grip%d' % i, hand, 'cloth/bib_%d' % v)
                continue
            b = s.worldbody.add_body(name='tab%d' % i)                  # its outer end is held by the gripper at two points 3 cm apart
            b.add_freejoint()
            b.add_geom(name='tab%d' % i, type=mujoco.mjtGeom.mjGEOM_CAPSULE, fromto=[0, 0, 0, (1 - 2 * i) * w.tabs, 0, 0], size=[TAB, 0, 0], mass=0.012, contype=0, conaffinity=CLOTH_BIT, friction=[w.friction, 0.005, 0.0001], rgba=[0.95, 0.35, 0.2, 1])
            tie('grip%d' % i, hand, 'tab%d' % i)
            tie('pinch%d' % i, hand, 'tab%d' % i)
            tie('hem%d' % i, 'tab%d' % i, 'cloth/bib_%d' % v)
            tie('sewn%d' % i, 'tab%d' % i, 'cloth/bib_%d' % self.sewn[i])
        if w.tabs is not None:
            tie('magnet', 'tab0', 'tab1')
        m = s.compile()
        for robot in self.robots:
            robot.finalize(m)
        for k in self.ends:
            m.body_mass[int(m.flex_vertbodyid[k])] += w.weights / len(self.ends)
        mujoco.mj_setConst(m, mujoco.MjData(m))
        contact.apply(m)
        for robot in self.robots:
            robot.contact_settings(m)
        self.sim = sim = Simulator(m, DT, [0, 0, -9.81], SUBSTEPS)
        self.human.bind(sim, p.gender)
        self.human.setup_joints(1.0, 'none', np.zeros(0))
        self.human.sit(p)
        for robot in self.robots:
            robot.bind(sim)
            for j, v in ((robot.lift_joint, 1.1), *((a, float(np.clip((0.6 - abs(self.flat[self.held[0], 0]) - abs(self.rod[0, 0])) / 4, 0, 0.13))) for a in ARM_SEGMENTS), ('joint_wrist_yaw', 0)):
                sim.data.qpos[m.jnt_qposadr[m.joint(robot.n(j)).id]] = v
            robot.set_floor_friction(0.8)
        sim.forward()
        if w.rod is not None:
            for robot, r in zip(self.robots, self.rod):
                b, g, way = m.body(robot.n(robot.end_effector_body)).id, m.geom(robot.n('rod')).id, np.zeros(4)
                R = sim.data.xmat[b].reshape(3, 3)
                m.geom_pos[g] = R.T @ (sim.data.site_xpos[robot.ee_site] + r / 2 - sim.data.xpos[b])
                mujoco.mju_quatZ2Vec(way, R.T @ (r / np.linalg.norm(r)))
                m.geom_quat[g], m.geom_sameframe[g] = way, 0                # else MuJoCo leaves it at the body's own frame
            sim.forward()
        self.bases = [Base(sim, robot, sign) for robot, sign in zip(self.robots, (1, -1))]
        self.grips = [m.equality('grip%d' % i).id for i in range(2)]
        self.tab_geoms, self.caught, self.magnet_n = [], False, 0.0
        if w.tabs is not None:
            self.grips += [m.equality('pinch%d' % i).id for i in range(2)]
            self.tab_geoms, self.magnet = [m.geom('tab%d' % i).id for i in range(2)], m.equality('magnet').id
        self.robot_geoms = [sorted({*r.geoms, *([m.geom(r.n('rod')).id] if w.rod is not None else [])}) for r in self.robots]
        name = lambda g: m.body(int(m.geom_bodyid[g])).name                                             # noqa: E731
        self.neck_geoms = [g for g in self.human.geoms if name(g) in ('human/head', 'human/neck')]
        self.chair_geoms = [g for g in range(m.ngeom) if m.geom(g).name.startswith('furniture/wheelchair_collision')]

    def clips(self):
        """Where the straps are held."""
        return np.array([b.tip() for b in self.bases]) + self.rod

    def _stage(self):
        """Before the first step: the straps lie level in front of the grippers, the closed part hangs down."""
        m, d = self.sim.model, self.sim.data
        tips, old = self.clips(), d.flexvert_xpos.copy()
        top, level = self.flat[:, 2].max(), self.way.straps + 0.02
        for k, (x, _, z) in enumerate(self.flat):
            far = top - z
            new = np.array([np.interp(x, self.flat[self.held, 0], tips[:, 0], left=tips[0, 0] + x - self.flat[self.held[0], 0], right=tips[1, 0] + x - self.flat[self.held[1], 0]),
                            tips[:, 1].mean() - min(far, level), tips[:, 2].mean() - max(0.0, far - level)])
            a = m.jnt_qposadr[m.body_jntadr[int(m.flex_vertbodyid[k])]]
            d.qpos[a:a + 3] += new - old[k]
        if self.tab_geoms:
            for i, v in enumerate(self.held):
                a = m.jnt_qposadr[m.body_jntadr[m.body('tab%d' % i).id]]
                d.qpos[a:a + 7] = [*(d.qpos[a:a + 3] * 0 + tips[i]), 1, 0, 0, 0]
        self.sim.forward()
        for i, (robot, v) in enumerate(zip(self.robots, self.held)):
            b, at = m.body(robot.n(robot.end_effector_body)).id, d.flexvert_xpos[v].copy()
            if not self.tab_geoms:
                self.fasten(self.grips[i], b, m.flex_vertbodyid[v], at)
                continue
            t, inwards = m.body('tab%d' % i).id, np.array([0.03 * (1 - 2 * i), 0, 0])
            self.fasten(self.grips[i], b, t, d.xpos[t])
            self.fasten(self.grips[i + 2], b, t, d.xpos[t] + inwards)
            self.fasten(m.equality('hem%d' % i).id, t, m.flex_vertbodyid[v], at)
            self.fasten(m.equality('sewn%d' % i).id, t, m.flex_vertbodyid[self.sewn[i]], d.flexvert_xpos[self.sewn[i]])
        self.sim.forward()

    def fasten(self, e, one, two, at):
        """Tie two bodies together at this point, where they are now."""
        m, d = self.sim.model, self.sim.data
        for k, b in ((0, one), (3, two)):
            m.eq_data[e, k:k + 3] = d.xmat[int(b)].reshape(3, 3).T @ (at - d.xpos[int(b)])
        d.eq_active[e] = True

    def tab_tips(self):
        d, L = self.sim.data, self.way.tabs
        return np.array([d.xpos[self.sim.model.body('tab%d' % i).id] + d.xmat[self.sim.model.body('tab%d' % i).id].reshape(3, 3) @ [(1 - 2 * i) * L, 0, 0] for i in range(2)])

    def _magnet(self):
        """The magnets catch when the tips of the tabs come close, and give way above their holding force."""
        d = self.sim.data
        if not self.caught:
            tips = self.tab_tips()
            if tips[0, 1] > self.view.neck[1] and np.linalg.norm(tips[1] - tips[0]) - 2 * TAB < CATCH:
                self.fasten(self.magnet, self.sim.model.body('tab0').id, self.sim.model.body('tab1').id, tips.mean(axis=0))
                self.caught = True
        elif d.eq_active[self.magnet]:
            n = a_force('magnet', self.forces.grip([self.magnet]))
            self.magnet_n = max(self.magnet_n, n)
            if n > self.way.hold:
                d.eq_active[self.magnet] = False

    def _feel(self):
        """Forces after every physics step: sums of the contacts' sizes, N."""
        if self.forces is None:
            self.forces = Forces(self.sim, both=self.robot_geoms[0] + self.robot_geoms[1], one=self.robot_geoms[0], two=self.robot_geoms[1], person=self.human.geoms,
                                 neck=self.neck_geoms, chair=self.chair_geoms, tabs=self.tab_geoms)
        f = self.forces
        f.read()
        self.now, neck = f.cloth('person'), f.cloth('neck')
        if self.tab_geoms:                                              # the tabs belong to the bib
            self.now, neck = self.now + f.between('tabs', 'person'), neck + f.between('tabs', 'neck')
            self._magnet()
        for k, v in dict(cloth=self.now, neck=neck, robot_person=f.between('both', 'person'), robot_chair=f.between('both', 'chair'), robots=f.between('one', 'two'),
                         grip=f.grip(self.grips)).items():
            self.peak[k] = max(self.peak[k], a_force(k, v))

    def collar(self):
        """How far (m) the lowest point of the opening hangs below the base of the neck."""
        return float(self.view.neck[2] + self.off[2] - self.sim.data.flexvert_xpos[self.rim, 2].min())

    def run(self, watch=None, pilot=None):
        """One whole try; returns the numbers of a row. ``watch(self, phase)`` is called after every control step; ``pilot``: another method moves the hands, see the blanket's scene."""
        w, v = self.way, Seen(self.view, self.off)
        goal, seen = self.clips(), []                                   # goals are of the clips
        reach = REACH + self.rod[0, 2]

        def step(phase, along=0.0, drive=True):
            if pilot is None or phase == 'let go':
                for b, g in zip(self.bases, goal - self.rod):
                    b.command(g, along, drive)
            else:
                follow(self, pilot(self, orders(self, goal, along, drive, phase == 'hold on', self.rod)))
            self.sim.step()
            seen.append((phase, *v.look()))
            if watch:
                watch(self, phase)
            if self.peak['cloth'] > 40 or self.peak['robot_chair'] > 60 or self.peak['robot_person'] > 20:
                raise RuntimeError('stopped: cloth %.0f N, robot on the chair %.0f N, on the person %.0f N' % (self.peak['cloth'], self.peak['robot_chair'], self.peak['robot_person']))

        try:
            self._bring(step, goal, v, reach)
            while pilot is not None:                                    # the script would let go now
                step('hold on')
        except LetGo:
            goal[:] = self.clips()
        return self._let_go(step, goal, seen, reach)

    def _bring(self, step, goal, v, reach):
        """Until the hands let go."""
        w = self.way
        for _ in range(10):
            step('hold', drive=False)
        if w.apart is not None:
            goal[:, 0] = v.neck[0] + np.array([-1, 1]) * w.apart
        if w.clear is not None:
            goal[:, 0] = min(goal[0, 0], v.head_x[0] - w.clear), max(goal[1, 0], v.head_x[1] + w.clear)
        if w.tabs is not None:
            return self._close(step, goal, v, reach)
        beside = lambda x: np.array([min(x[0], -HEADREST), max(x[1], HEADREST)]) if w.chair else x       # noqa: E731
        goal[:, 0] = beside(goal[:, 0])
        goal[:, 2] = 1.123 if w.above is None else np.minimum(v.shoulders + w.above, reach)
        if w.rod is not None:                                           # the hand itself, further out and lower, also has to pass over the arm
            hand = np.array([max(v.top(x + o) for o in (-0.04, 0.0, 0.04)) for x in (goal - self.rod)[:, 0]])
            goal[:, 2] = np.minimum(np.maximum(goal[:, 2], hand + 0.07 + self.rod[:, 2]), reach)
        end = 0.25 if w.behind is None else v.neck[1] + w.behind
        collar = None if w.collar is None else w.collar - w.ahead * max(0.0, -float(v.neck[1]))
        for _ in range(300):
            goal[:, 1] = np.minimum(goal[:, 1] + w.speed * DT * SUBSTEPS, end)
            step('carry', w.speed if goal[0, 1] < end else 0.0)
            if collar is not None and goal[0, 1] > v.neck[1] and self.collar() <= collar:
                goal[:, 1] = [b.tip()[1] for b in self.bases]
                break
            if goal[0, 1] >= end and min(b.tip()[1] for b in self.bases) > end - 0.015:
                break
        if w.close is not None:
            goal[:, 0] = beside(v.neck[0] + np.array([-1, 1]) * w.close)
            for _ in range(30):
                step('close', drive=False)
                if np.abs(self.clips() - goal)[:, 0].max() < 0.01:
                    break
        goal[:, 2] = 1.105 if w.lower is None else np.minimum(v.shoulders + w.lower, reach)
        if w.chair:
            goal[:, 2] = np.maximum(goal[:, 2], BACKREST)
        for i in range(40):
            step('lower', drive=False)
            if i >= 14 and np.abs(self.clips() - goal)[:, 2].max() < 0.01:
                break

    def _close(self, step, goal, v, reach):
        """With tabs: past the head with the tips beside it, together behind the neck until the magnets catch, a little down."""
        w, V = self.way, DT * SUBSTEPS
        wide = np.array([min(goal[0, 0], v.head_x[0] - w.pass_by - w.tabs), max(goal[1, 0], v.head_x[1] + w.pass_by + w.tabs)])
        z = min(reach, max(v.neck[2] + w.high, max(v.top(x) for x in v.neck[0] + np.array([-1, 1]) * w.tabs) + 0.03))
        back, front = self.view.room(z - self.off[2])
        end = self.off[1] + back + TAB + w.corridor * (front - back - 2 * TAB)
        goal[:, 0], goal[:, 2] = wide, min(reach, max(z, max(v.top(x) for x in wide) + 0.05) + w.over)
        for _ in range(300):
            goal[:, 1] = np.minimum(goal[:, 1] + w.speed * V, end)
            step('carry', w.speed if goal[0, 1] < end else 0.0)
            if goal[0, 1] >= end and min(b.tip()[1] for b in self.bases) > end - 0.015:
                break
        while w.over and goal[0, 2] > z + 1e-6:                          # behind the head, down again
            goal[:, 2] = np.maximum(goal[:, 2] - 0.05 * V, z)
            step('down', drive=False)
        goal[:, 2] = z
        for _ in range(80):
            goal[:, 0] += np.clip(v.neck[0] + np.array([-1, 1]) * (w.tabs - 0.01) - goal[:, 0], -0.06 * V, 0.06 * V)
            step('close', drive=False)
            if self.caught:
                break
        goal[:] = self.clips()
        for _ in range(round(w.down / 0.05 / V)):
            goal[:, 2] -= 0.05 * V
            step('lower', drive=False)

    def _let_go(self, step, goal, seen, reach):
        w = self.way
        self.sim.data.eq_active[self.grips] = False
        goal[:, 2] = np.minimum(goal[:, 2] + (0.015 if w.rod is None else 0.15), reach)
        for i in range(40):
            if i == (0 if w.rod is None else 8):                        # a rod goes up first, then out
                goal[:, 0] += np.array([-1, 1]) * 0.12
            step('let go', drive=False)
        after = [s for s in seen if s[0] == 'let go']
        if not np.isfinite(self.sim.data.qpos).all():
            raise FloatingPointError('nonfinite')
        return dict(cover_end=after[-1][1], cover_min=min(s[1] for s in after), face_max=max(s[2] for s in after), cloth_n=self.peak['cloth'], cloth_rest_n=self.now, neck_n=self.peak['neck'],
                    robot_person_n=self.peak['robot_person'], robot_chair_n=self.peak['robot_chair'], robots_n=self.peak['robots'], grip_n=self.peak['grip'], collar_end=self.collar(),
                    magnet=float('nan') if w.tabs is None else self.caught + bool(self.caught and self.sim.data.eq_active[self.magnet]), magnet_n=self.magnet_n,       # 0 never caught, 1 gave way, 2 holds
                    seconds_task=len(seen) * DT * SUBSTEPS, lean_left=self.human.left)


class Seen:
    """The person as the robots take them to be: ``off`` away from where they are."""

    def __init__(self, view, off):
        self.neck, self.shoulders = view.neck + off, view.shoulders + off[2]
        self.head_x = tuple(x + off[0] for x in view.head_x)
        self.top = lambda x: view.top(x - off[0]) + off[2]
        self.look = view.look                                           # what is covered is measured where the person is


class View:
    """The body seen from the front on a 1 cm grid (x, z), and how much of the chest and of the face has the bib before it."""

    def __init__(self, bib, cell=0.01, half=0.12):
        self.bib = bib
        m, d = bib.sim.model, bib.sim.data
        name = lambda g: m.body(int(m.geom_bodyid[g])).name.split('/')[-1]                              # noqa: E731
        body = {n: d.xpos[m.body('human/' + n).id].copy() for n in ('neck', 'chest', 'waist', 'right_upperarm', 'left_upperarm')}
        self.neck, self.waist = body['neck'], body['waist']
        geoms = [g for g in bib.human.geoms if name(g) in ('chest', 'right_pecs', 'left_pecs', 'waist', 'hips', 'neck', 'head')]
        parts = np.array([name(g) for g in geoms] + [''])
        self.x, self.z = np.arange(self.neck[0] - 0.3, self.neck[0] + 0.3, cell), np.arange(self.waist[2] - 0.05, self.neck[2] + 0.35, cell)
        self.front, who = np.full((len(self.x), len(self.z)), -9.0), np.full((len(self.x), len(self.z)), -1)

        def ray(g, at, to):
            if m.geom_type[g] == mujoco.mjtGeom.mjGEOM_MESH:
                return mujoco.mj_rayMesh(m, d, g, at, to, None)
            return mujoco.mju_rayGeom(d.geom_xpos[g], d.geom_xmat[g], m.geom_size[g], at, to, int(m.geom_type[g]), None)
        self.ray = ray
        for k, g in enumerate(geoms):
            for i, x in enumerate(self.x):
                if abs(x - d.geom_xpos[g][0]) > m.geom_rbound[g]:
                    continue
                for j, z in enumerate(self.z):
                    t = ray(g, np.array([x, -2.0, z]), np.array([0, 1.0, 0]))
                    if t >= 0 and 2.0 - t > self.front[i, j]:
                        self.front[i, j], who[i, j] = 2.0 - t, k
        part = parts[who]
        X, Z = np.meshgrid(self.x, self.z, indexing='ij')
        middle = np.interp(Z, sorted((self.waist[2], self.neck[2])), (self.waist[0], self.neck[0]))     # the body's middle line, also when it leans
        self.chest = np.isin(part, ['chest', 'right_pecs', 'left_pecs', 'waist']) & (abs(X - middle) <= half) & (Z > self.waist[2]) & (Z < self.neck[2] - 0.04)
        self.face = part == 'head'
        low = (self.face & (self.z < self.neck[2] + 0.2)).any(axis=1)                                      # the head up to the height of the clips
        self.head_x = float(self.x[low].min()), float(self.x[low].max())
        self.shoulders = np.array([self.top(self.neck[0] + s * 0.13) for s in (-1, 1)])                 # height of the shoulders at the person's right and left

    def top(self, x):
        """The highest point of the shoulder at this x, over the depth of the neck."""
        m, d = self.bib.sim.model, self.bib.sim.data
        best = 0.0
        for g in self.bib.human.geoms:
            if m.body(int(m.geom_bodyid[g])).name.split('/')[-1] in ('head', 'neck'):
                continue
            for y in np.arange(self.neck[1] - 0.08, self.neck[1] + 0.09, 0.02):
                t = self.ray(g, np.array([x, y, 2.5]), np.array([0, 0, -1.0]))
                if t >= 0:
                    best = max(best, 2.5 - t)
        return best

    def room(self, z):
        """Between the back of the neck and head and what is behind them, at this height: (y, y)."""
        m, d = self.bib.sim.model, self.bib.sim.data
        back, front = -9.0, 9.0
        for x in self.neck[0] + np.arange(-0.12, 0.121, 0.03):
            for h in z + np.array([-0.02, 0.0, 0.02]):
                for g in self.bib.neck_geoms:
                    t = self.ray(g, np.array([x, 1.0, h]), np.array([0, -1.0, 0]))
                    back = max(back, 1.0 - t) if t >= 0 else back
                for g in self.bib.chair_geoms:
                    t = self.ray(g, np.array([x, self.neck[1], h]), np.array([0, 1.0, 0]))
                    front = min(front, self.neck[1] + t) if t >= 0 else front
        back = max(back, self.neck[1])
        return back, min(front, back + 0.3)

    def look(self):
        """(share of the chest with the bib before it, share of the face)."""
        V = self.bib.sim.data.flexvert_xpos[:, [0, 2, 1]] * [1, 1, -1]
        over = raster(V[self.bib.triangles], self.x, self.z) > self.front - 0.01
        return float(over[self.chest].mean()), float(over[self.face].mean())
