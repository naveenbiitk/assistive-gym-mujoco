"""One Baxter pulls both sleeves, one with each arm, standing behind the wheelchair.

Person, sleeves, path and grip are those of tools/two_robot_sleeves; there two robots hold the sleeves, here the two arms of
one robot. Its arms move only through their servos, with the port's gains and force limits. The arms can push each other,
the person and the chair. As in the port, the robot's arms pass through its own trunk; the preview looks for arm poses that
do not need that (the upper arm, which rests against the trunk in most poses, is not counted).
"""
import mujoco
import numpy as np
from gymnasium.envs.registration import register, registry

from assistive_mujoco.envs.agents.baxter import Baxter
from assistive_mujoco.envs.env import AssistiveMujocoEnv
from tools.two_arm_gown.gown import SIDES, GownSawyerEnv
from tools.two_robot_sleeves.scene import SEE, Arm, TwoRobots

BASES = [(x, 0.80, 0.925, -np.pi / 2) for x in (0.0, 0.1, -0.1)]     # behind the chair, facing the person's back; the port's height for Baxter. Tried in this order
HANDS = ('right', 'left')                     # the order of the port's arm='both'
UPPER = ('upper_shoulder', 'lower_shoulder', 'upper_elbow', 'upper_elbow_visual')


class BaxterEnv(GownSawyerEnv):
    PANEL, robot_class, robot_kwargs = 0, Baxter, {'arm': 'both'}

    def reset(self, *, seed=None, options=None):
        """The person only, with the draws of the port's reset; :class:`OneRobot` places the robot."""
        AssistiveMujocoEnv.reset(self, seed=seed, options=options)
        self._clear_senses()
        self.draws = self.reset_assistive_env(options)
        self.sim.data.qvel[:] = 0
        self.sim.kinematics()


if 'one_robot/Baxter-v0' not in registry:
    register(id='one_robot/Baxter-v0', entry_point=__name__ + ':BaxterEnv', max_episode_steps=300)


class Half:
    """One arm of the robot, with what two_robot_sleeves' ``Arm`` reads from a robot."""

    def __init__(self, robot, h, m):
        n = len(robot.arm_joints) // 2
        k = slice(h * n, (h + 1) * n)
        self.ee_site = robot.ee_sites[h]
        for name in ('arm_joints', 'actuators', 'joint_ids', 'lower', 'upper', 'duplication', 'servo_force_limit', 'servo_rate', 'action_scale'):
            setattr(self, name, getattr(robot, name)[k])
        self.wheel_joints, self.duplicates_actions, self.mobile, self.pybullet_timestep = [], False, False, robot.pybullet_timestep
        top, self.geoms = m.jnt_bodyid[self.joint_ids[0]], []
        for g in robot.geoms:
            b = m.geom_bodyid[g]
            while b and b != top:
                b = m.body_parentid[b]
            if b:
                self.geoms.append(g)
        self.set_base_pos_orient = robot.set_base_pos_orient


class Reach(Arm):
    """Starts where the hand comes within 3 cm of the usual point (the same as allowed on the path): the tallest people's is just out of reach."""

    def start(self, rng, pos):
        q, err, _ = self.ik.solve(pos, None, self.ik.sample_lower + (self.ik.sample_upper - self.ik.sample_lower) * rng.random(len(self.dofs)))
        return q if err < 0.03 else None


class OneRobot(TwoRobots):
    pull_to = None                            # share of the upper arm at which an arm stops; None: the benchmark's threshold
    own_trunk = False                         # 'lower': forearms and hands can press on the robot's own trunk

    def __init__(self, bent=0.0, person=None, places=BASES, starts=48):
        self.places = places
        super().__init__('baxter', 'baxter', bent, person, bases=dict.fromkeys(SIDES, places[0]), starts=starts)

    def held(self, s):
        return super().held(s) if self.pull_to is None else self.far[s] >= self.pull_to

    def step(self, path):
        done = super().step(path)
        if self.pull_to is not None:
            from tools.two_robot_sleeves.end import look
            now = look(self)
            self.far = {s: max(self.far[s], now[s][2]) for s in SIDES}
        return done

    def env_id(self):
        return 'one_robot/Baxter-v0'

    def classify(self):
        m, e = self.env.sim.model, self.env
        halves = {HANDS[h]: Half(e.robot, h, m) for h in (0, 1)}
        self.arms = {s: Reach(e, halves[s], s) for s in SIDES}               # from behind, left takes left
        arms = set(halves['left'].geoms) | set(halves['right'].geoms)
        self.trunk = np.array([g for g in e.robot.geoms if g not in arms])
        self.kind, self.kinds = dict(left=3, right=4), np.zeros(m.ngeom, dtype=int)
        self.kinds[list(e.human_geoms)], self.kinds[list(e.furniture_geoms)] = 1, 2
        for s in SIDES:
            self.kinds[halves[s].geoms] = self.kind[s]
        self.kinds[self.trunk] = 5
        self.solid = {g for g in e.robot.geoms if m.geom_contype[g] or m.geom_conaffinity[g]}
        self.bits(trunk=True)

    def bits(self, trunk):
        """Which parts can touch: arm and arm, person, chair; ``trunk``: also the arms and their own trunk ('lower': without the upper arm)."""
        m, t = self.env.sim.model, 32 if trunk else 0
        for gs, con, aff in ((self.arms['left'].geoms, 2, 1 | 8 | t), (self.arms['right'].geoms, 8, 1 | 2 | t), (self.trunk, 32, 1)):
            for g in gs:
                if g in self.solid:
                    m.geom_contype[g], m.geom_conaffinity[g] = con, aff & ~32 if trunk == 'lower' and self.upper(g) else aff
        for b in range(m.nbody):             # MuJoCo filters pairs of bodies first, with bits summed when it compiled the model
            on = np.flatnonzero(m.geom_bodyid == b)
            m.body_contype[b] = np.bitwise_or.reduce(m.geom_contype[on]) if len(on) else 0
            m.body_conaffinity[b] = np.bitwise_or.reduce(m.geom_conaffinity[on]) if len(on) else 0

    def upper(self, g):
        m = self.env.sim.model
        return m.body(m.geom_bodyid[g]).name.split('/')[-1].partition('_')[2] in UPPER

    def nearest(self, arm, other=None):
        """(person, chair, own trunk without the upper arm, other arm), m, up to SEE."""
        m, d = self.env.sim.model, self.env.sim.data
        mine, margin = self.kind[arm.side], m.geom_margin[arm.geoms].copy()
        m.geom_margin[arm.geoms] = SEE
        mujoco.mj_collision(m, d)
        m.geom_margin[arm.geoms] = margin
        out = np.full(4, SEE)
        for g, x in zip(d.contact.geom[:d.ncon], d.contact.dist[:d.ncon]):
            if (g < 0).any():
                continue
            k = self.kinds[g]
            for a, b in ((0, 1), (1, 0)):
                i = {1: 0, 2: 1, 5: 2, 7 - mine: 3}.get(k[b]) if k[a] == mine else None
                if i is None or (i == 2 and self.upper(g[a])):
                    continue
                out[i] = min(out[i], x)
        return out

    def follow(self, s, goals, q0, every=5):
        """One arm alone: the other one is out of the way, both together are checked by ``between``."""
        o = 'right' if s == 'left' else 'left'
        self.arms[o].set_q(np.array([0, -1.0, 0, 0, 0, 0, 0]))
        real = self.nearest
        self.nearest = lambda a, other=None: np.r_[real(a)[:3], SEE]
        try:
            return super().follow(s, goals, q0, every)
        finally:
            del self.nearest

    def tries(self, s, rng, n, enough=3):
        """Starts whose whole path stays within 3 cm and touches nothing; it looks for up to ``enough`` in ``n`` random arm poses."""
        a, out, goals = self.arms[s], [], self.planned(s)
        for _ in range(n):
            q0 = a.start(rng, self.hands[s])
            if q0 is not None:
                err, near, qs = self.follow(s, goals, q0)
                if qs is not None and err < 0.03 and (near[:3] > 0).all():
                    out.append((min(near[:2].min(), 0.05) - err, err, near, qs))
                    if len(out) == enough:
                        break
        return sorted(out, key=lambda t: -t[0])

    def choose(self, rng, keep=3):
        """The first place where both arms have a clean start and stay 2 cm apart. Without one the robot does not start."""
        for place in self.places:
            self.bases = dict.fromkeys(SIDES, place)
            found = super().choose(rng, keep)
            if found is not None and found['gap'] > 0.02:
                return found
        return None

    def _take_hold(self):
        self.far = dict.fromkeys(SIDES, 0.0)
        super()._take_hold()
        self.bits(trunk=self.own_trunk)
        self.trunk_steps, self.peak_every = 0, 0.0

    def _feel(self):
        """Also: in how many physics steps an arm presses on its own trunk, and the cloth's peak force on the person over every
        physics step (``peak`` reads it once every 0.1 s)."""
        super()._feel()
        d, e = self.env.sim.data, self.env
        self.peak_every = max(self.peak_every, sum(float(np.linalg.norm(c[2])) for k in self.flexes for c in e.sim.flex_contacts(k, e.human_geoms)))
        g = d.contact.geom[:d.ncon]
        k = np.where(g >= 0, self.kinds[g], 0)
        self.trunk_steps += bool(((k.max(axis=1, initial=0) == 5) & np.isin(k.min(axis=1, initial=9), (3, 4)) & (d.contact.efc_address[:d.ncon] >= 0)).any())
