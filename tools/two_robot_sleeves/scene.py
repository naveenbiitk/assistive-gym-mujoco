"""Two real robot models, one on each side of the seated person, each holding one of two separate sleeves.

The person, the sleeves, the start and the path are those of tools/two_arm_gown (``Gown`` with no front panel); here two
of the port's robots hold the sleeves instead of ideal hands. During an episode they are moved only through their servos,
with the port's gains and force limits, and the anchor of each sleeve follows its robot's end effector.
Letting the two robots collide with each other but not with themselves is Dot's idea (tools/dual_stretch, PR 28).
"""
import json
import os

import mujoco
import numpy as np
from gymnasium.envs.registration import register, registry

from assistive_mujoco.core.ik import SiteIK
from assistive_mujoco.core.transforms import quat_from_euler
from assistive_mujoco.envs.agents.jaco import Jaco
from assistive_mujoco.envs.agents.panda import Panda
from assistive_mujoco.envs.agents.sawyer import Sawyer
from assistive_mujoco.envs.agents.stretch import Stretch
from assistive_mujoco.envs.dressing import DressingEnv
from assistive_mujoco.envs.env import AssistiveMujocoEnv
from tools.rl_teachers import _damped_pos_ik
from tools.two_arm_gown.gown import SIDES, Gown, GownSawyerEnv

ROBOTS = dict(jaco=Jaco, panda=Panda, sawyer=Sawyer, stretch=Stretch)
BASES = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'results', 'bases.json')     # written by reach.py
SEE = 0.10                    # m: distances to the person, the chair and the other robot are measured up to this


class PairEnv(GownSawyerEnv):
    """The dressing scene with ``robot_class`` for the person's left arm and ``right_class`` for the right one."""
    PANEL, CLOTH, right_class = 0, True, None

    @classmethod
    def second(cls):
        return cls.right_class(prefix='robot2/')

    @classmethod
    def add_task_objects(cls, spec):
        r = cls.second()
        r.add_to_scene(spec, cls.task_name, *cls.robot_base_pose(r))
        # the port gives a robot without self-collision contype 2, conaffinity 1: two of them would pass through each other
        for prefix, own, other in (('robot/', 2, 8), ('robot2/', 8, 2)):
            for b in spec.bodies:
                if b.name.startswith(prefix):
                    for g in b.geoms:
                        if (g.contype, g.conaffinity) == (2, 1):
                            g.contype, g.conaffinity = own, 1 | other
        if cls.CLOTH:
            super().add_task_objects(spec)

    @classmethod
    def finalize_task_model(cls, model):
        super().finalize_task_model(model)
        r = cls.second()
        r.finalize(model)
        r.contact_settings(model)

    def _resolve_ids(self):
        if self.CLOTH:
            super()._resolve_ids()
        else:
            AssistiveMujocoEnv._resolve_ids(self)
        self.robot2 = self.second()
        self.robot2.bind(self.sim)

    def reset(self, *, seed=None, options=None):
        """The person only, with the draws of the port's reset; :class:`TwoRobots` places the robots."""
        AssistiveMujocoEnv.reset(self, seed=seed, options=options)
        self._clear_senses()
        self.draws = self.reset_assistive_env(options)
        self.robot2.set_floor_friction(self.draws['floor_friction'])
        self.sim.data.qvel[:] = 0
        self.sim.kinematics()


def pair_id(left, right, cloth=True):
    name = 'Pair_%s_%s%s' % (left, right, '' if cloth else '_bare')
    if 'two_arm/%s-v0' % name not in registry:
        globals()[name] = type(name, (PairEnv,), dict(robot_class=ROBOTS[left], right_class=ROBOTS[right], CLOTH=cloth, __module__=__name__))
        register(id='two_arm/%s-v0' % name, entry_point='%s:%s' % (__name__, name), max_episode_steps=300)
    return 'two_arm/%s-v0' % name


class Arm:
    """One robot at one side: its base, joints, controller and servos."""

    def __init__(self, env, robot, side):
        self.env, self.robot, self.side = env, robot, side
        m = env.sim.model
        self.site, self.geoms = robot.ee_site, np.array(robot.geoms)
        ends = np.cumsum(robot.duplication)
        joints = m.actuator_trnid[robot.actuators, 0]
        self.dofs = [m.jnt_dofadr[joints[b - n:b]] for b, n in zip(ends, robot.duplication)]          # per action
        self.qadr = [m.jnt_qposadr[joints[b - n:b]] for b, n in zip(ends, robot.duplication)]
        self.moves = np.array([j not in robot.wheel_joints for j in robot.arm_joints])                 # wheels stay braked
        # the port's servo gains and force limits for the dressing task (DressingEnv.robot_servo_settings)
        n = env.BULLET_SUBSTEPS
        self.force = np.broadcast_to(robot.servo_force_limit * n, (len(joints),))
        self.rate = robot.servo_rate if robot.duplicates_actions else env.MOTOR_GAIN / robot.pybullet_timestep * n
        self.rate = np.broadcast_to(self.rate, (len(joints),))
        self.scale = env.ACTION_REPEAT * env.ACTION_SCALE * robot.action_scale
        # share of a commanded step that the servo has covered when the next command comes, 0.33 for the arms
        self.share = 1 - np.exp(-self.rate[ends - 1] * env.control_dt)
        self.jac = np.zeros((3, m.nv))
        self.ik = None if robot.mobile else SiteIK(m, env.sim.data, self.site, robot.joint_ids)

    def q(self):
        return self.env.sim.data.qpos[[a[0] for a in self.qadr]].copy()

    def set_q(self, q):                   # only before an episode
        for a, v in zip(self.qadr, q):
            self.env.sim.data.qpos[a] = v

    def ee(self):
        return self.env.sim.data.site_xpos[self.site].copy()

    def place(self, base):
        x, y, z, yaw = base
        self.robot.set_base_pos_orient(np.array([x, y, z]), quat_from_euler([0, 0, yaw]))

    def action(self, goal):
        """tools/dressing_path's command towards ``goal``: position only. The Stretch's slower servos get proportionally
        longer steps, so that every robot asks for the same share of the error per step."""
        mujoco.mj_jacSite(self.env.sim.model, self.env.sim.data, self.jac, None, self.site)
        cols = np.stack([self.jac[:, d].sum(axis=1) if on else np.zeros(3) for d, on in zip(self.dofs, self.moves)], axis=1)
        return _damped_pos_ik(cols, 2.5 * (goal - self.ee()), self.scale * self.share / (1 - np.exp(-0.4)))

    def targets(self, action):            # AssistiveMujocoEnv.take_step's joint targets
        return np.clip(self.q() + action * self.scale, self.robot.lower, self.robot.upper)

    def command(self, goal):
        a = np.zeros(len(self.dofs)) if goal is None else self.action(goal)
        self.env.sim.data.ctrl[self.robot.actuators] = np.repeat(self.targets(a), self.robot.duplication)

    def start(self, rng, pos):
        """A random arm pose with the end effector at ``pos``; None if this start does not get there."""
        r = self.robot
        if self.ik is not None:
            q, err, _ = self.ik.solve(pos, None, self.ik.sample_lower + (self.ik.sample_upper - self.ik.sample_lower) * rng.random(len(self.dofs)))
            return q if err < 0.01 else None
        lo, hi = np.where(self.moves, r.lower, 0.0), np.where(self.moves, r.upper, 0.0)
        self.set_q(lo + (hi - lo) * rng.random(len(lo)))
        for _ in range(200):
            self.env.sim.kinematics()
            mujoco.mj_comPos(self.env.sim.model, self.env.sim.data)
            if np.linalg.norm(pos - self.ee()) < 0.005:
                return self.q()
            self.set_q(np.clip(self.q() + self.action(pos) * self.scale * self.share, r.lower, r.upper))
        return None


class TwoRobots(Gown):
    """:class:`Gown`'s two separate sleeves, held by two robots. ``bases``: {'left': (x, y, z, yaw), 'right': ...} of the
    robots' base frames. Before each episode the robots try out a few arm poses for the start in a preview without physics,
    and take the pair of poses that stays clear of the person, the chair and the other robot; the person's exact
    measures are known to them, as to the path."""

    def __init__(self, left, right, bent=0.0, person=None, bases=None, starts=8, cloth=True):
        self.pair, self.cloth, self.starts = (left, right), cloth, starts
        self.bases = bases
        if bases is None:
            with open(BASES) as f:
                self.bases = {s: b for s, b in json.load(f)['%s+%s' % (left, right)].items() if s in SIDES}
        super().__init__(bent, 0, 0, person)

    def env_id(self):
        return pair_id(*self.pair, self.cloth)

    # ------------------------------------------------------------------ the preview
    def nearest(self, arm, other=None):
        """Distances (m, up to SEE) of ``arm``'s robot from the person, the chair, itself and ``other``'s robot, for the
        current kinematics."""
        m, d = self.env.sim.model, self.env.sim.data
        mine = self.kind[arm.side]
        margin = m.geom_margin[arm.geoms].copy()
        m.geom_margin[arm.geoms] = SEE
        mujoco.mj_collision(m, d)
        m.geom_margin[arm.geoms] = margin
        out = np.full(4, SEE)
        if d.ncon:
            g, dist = d.contact.geom[:d.ncon], d.contact.dist[:d.ncon]
            ok = (g >= 0).all(axis=1)
            k = self.kinds[g[ok]]
            for col in (0, 1):
                hit = k[:, col] == mine
                what, n = k[hit, 1 - col], dist[ok][hit]
                for i, name in enumerate((1, 2, mine, 7 - mine)):
                    v = n[what == name]
                    if len(v):
                        out[i] = min(out[i], v.min())
        out[2] = 0.0 if out[2] < 0 else SEE            # itself: only whether it cuts into itself
        return out

    def classify(self):
        m, e = self.env.sim.model, self.env
        self.kinds, self.kind = np.zeros(m.ngeom, dtype=int), dict(left=3, right=4)
        self.kinds[list(e.human_geoms)], self.kinds[list(e.furniture_geoms)] = 1, 2
        self.arms = {s: Arm(e, r, s) for s, r in zip(SIDES, (e.robot, e.robot2))}
        for s, a in self.arms.items():
            self.kinds[a.geoms] = self.kind[s]

    OFFSET = np.array([0.0, 0.050, 0.233])       # end effector minus sleeve centre after hanging: mean of people 3000-3005, both bends

    def planned(self, s, path='adaptive'):
        """The goals of one end effector, for the arm as it is now."""
        self.offset = {s: self.OFFSET}
        self.centre = lambda side: self.hands[side] - self.OFFSET        # a sleeve that hangs as it should
        goals = np.array([self.goal(s, i, path) for i in range(200)])
        del self.centre
        return goals

    def base_room(self, s):
        """Smallest distance of the parts of a robot that never move from those of the person, the chair and the other
        robot: MuJoCo makes no contacts between two fixed bodies, so :meth:`nearest` does not see them."""
        m, sim = self.env.sim.model, self.env.sim
        still = m.body_weldid[m.geom_bodyid] == 0
        mine = [g for g in self.arms[s].geoms if still[g]]
        return sim.min_distance(mine, np.flatnonzero(still & (self.kinds > 0) & (self.kinds != self.kind[s])), SEE) if mine else SEE

    def follow(self, s, goals, q0, every=5):
        """The controller on ``goals`` without physics: (largest error after step 30, smallest distances, joint angles)."""
        a, sim, qs, err, near = self.arms[s], self.env.sim, [], 0.0, np.full(4, SEE)
        a.set_q(q0)
        for i, goal in enumerate(goals):
            sim.kinematics()
            mujoco.mj_comPos(sim.model, sim.data)
            if i % every == 0:
                near = np.minimum(near, self.nearest(a))
                if near.min() < -0.03:
                    return 9.0, near, None
            qs.append(a.q())
            if i >= 30:
                err = max(err, float(np.linalg.norm(goal - a.ee())))
            a.set_q(np.clip(a.q() + a.action(goal) * a.scale * a.share, a.robot.lower, a.robot.upper))
        return err, near, np.array(qs)

    def tries(self, s, rng, n):
        """Up to ``n`` starts for one robot, best first: (score, error, distances, joint angles)."""
        a, out, goals = self.arms[s], [], self.planned(s)
        for _ in range(n):
            q0 = a.start(rng, self.hands[s])
            if q0 is not None:
                err, near, qs = self.follow(s, goals, q0)
                if qs is not None:
                    out.append(((err < 0.03) + (near[:3] > 0).all() + min(near[:2].min(), 0.05) - min(err, 0.5), err, near, qs))
        return sorted(out, key=lambda t: -t[0])

    def between(self, qs, every=10):
        """Smallest distance between the two robots when both follow their joint angles at the same time."""
        best = SEE
        for i in range(0, 200, every):
            for s in SIDES:
                self.arms[s].set_q(qs[s][i])
            self.env.sim.kinematics()
            best = min(best, self.nearest(self.arms['left'])[3])
        return best

    def choose(self, rng, keep=3):
        """The two starts to use, by the preview: the best sum of both scores, less when the robots come close."""
        self.classify()
        for s in SIDES:
            self.arms[s].place(self.bases[s])
        found = {}
        for s in SIDES:
            found[s] = self.tries(s, rng, self.starts)[:keep]
            if not found[s]:
                return None
        best = None
        for l in found['left']:
            for r in found['right']:
                gap = self.between(dict(left=l[3], right=r[3]))
                score = l[0] + r[0] + (gap > 0.02) + min(gap, 0.05)
                if best is None or score > best['score']:
                    best = dict(score=score, gap=gap, left=l, right=r)
        return best

    # ------------------------------------------------------------------ the episode
    def _take_hold(self):
        e = self.env
        self.preview = self.choose(np.random.default_rng([self.env.np_random.integers(2 ** 31), 5]))
        if self.preview is None:
            raise RuntimeError('no start: a robot cannot get its hand to the sleeve')
        for s in SIDES:
            self.arms[s].set_q(self.preview[s][3][0])
        e.sim.data.qvel[:] = 0
        e.sim.kinematics()
        self.hands = {s: self.arms[s].ee() for s in SIDES}
        for s in SIDES:
            self.arms[s].command(None)
            e.set_servo_gains(self.arms[s].robot.actuators, self.arms[s].rate, self.arms[s].force)
        e.set_servo_gains(e.human_actuators, *e.human_servo_settings(e.draws['strength']))
        self.touch = dict(robots=0.0, person=0.0, chair=0.0)
        e.sim.on_substep = self._feel

    def _move(self):
        """After every physics step each sleeve's anchor goes with its robot's end effector (DressingEnv._follow_gripper)."""
        sim = self.env.sim
        sim.kinematics()
        for s in SIDES:
            self.hands[s] = self.arms[s].ee()
            self.sleeves[s].move_anchor(self.hands[s])

    def _command(self):
        for s in SIDES:
            held = self.best[s] >= self.env.config('task_success_threshold')        # dressed: the robot stays where it is
            self.arms[s].command(None if held else self.goals[s])

    def _feel(self):
        """Peak forces of the robots on each other, the person and the chair, over every physics step."""
        d = self.env.sim.data
        if not d.ncon:
            return
        g = d.contact.geom[:d.ncon]
        k = np.where(g >= 0, self.kinds[g], 0)
        f = dict.fromkeys(self.touch, 0.0)
        for i in np.flatnonzero((k >= 3).any(axis=1)):
            a, b = sorted(k[i])
            what = 'person' if a == 1 else 'chair' if a == 2 else 'robots' if (a, b) == (3, 4) else None
            if what and d.contact.efc_address[i] >= 0:
                mujoco.mj_contactForce(self.env.sim.model, d, i, self.env.sim._force)
                f[what] += float(np.linalg.norm(self.env.sim._force[:3]))
        self.touch = {w: max(self.touch[w], f[w]) for w in f}
