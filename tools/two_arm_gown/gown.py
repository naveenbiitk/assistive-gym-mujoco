"""Both arms into a hospital gown: two sleeves joined by a front panel, each sleeve held by its own hand.

The person is the dressing task's, with the right arm raised like the left. The gown is two of the port's sleeves and
a sheet between their armholes, open at the back, about the size of upstream's gown mesh (sleeves 0.6 m apart). The
hands are ideal points, as in tools/sleeve_bend: no robot moves. The point is to see whether the path of
tools/dressing_path dresses two arms at once when the sleeves pull on each other.
"""
from types import SimpleNamespace

import mujoco
import numpy as np
from gymnasium.envs.registration import register, registry

from assistive_mujoco.envs.agents.furniture import Wheelchair
from assistive_mujoco.envs.agents.human import Human
from assistive_mujoco.envs.agents.sleeve import CLOTH_CONTACT_BIT, Sleeve
from assistive_mujoco.envs.dressing import LEFT_ARM_JOINTS, dressing_reward
from assistive_mujoco.envs.dressing_envs import DressingSawyerEnv
from assistive_mujoco.envs.human_creation import PREFIX as HUMAN, body_name
from assistive_mujoco.envs.human_params import DRESSING_POSE, RIGHT_ARM_JOINTS, human_params
from assistive_mujoco.envs.util import sleeve_on_arm
from tools.dressing_path.teacher import PATHS, bend

SPEED = 0.25                             # m/s, the most a hand moves
SPACING = 0.055                          # m between the panel's points
ROWS = 9                                 # the panel: 0.44 m down; 8 points across are 0.39 m, as upstream's gown
SIDES = ('left', 'right')


def mirrored(pose):
    """The left arm's joints of ``pose`` on the right arm too: turns about x are mirrored, the elbow's is not."""
    out = dict(pose)
    for j in RIGHT_ARM_JOINTS:
        v = pose.get(j.replace('_right_', '_left_'), 0.0)
        out[j] = v if j == 'j_right_elbow' else -v
    return out


class RightSleeve(Sleeve):
    prefix = 'cloth2/'


class GownSawyerEnv(DressingSawyerEnv):
    PANEL = 8                            # points across, 0: two separate sleeves

    @classmethod
    def make_human(cls) -> Human:
        return Human(LEFT_ARM_JOINTS + RIGHT_ARM_JOINTS, pose=mirrored(DRESSING_POSE))

    @classmethod
    def add_task_objects(cls, spec):
        scene = [b.name for b in spec.bodies if b.name.startswith((HUMAN, Wheelchair.prefix))]
        sleeves = Sleeve(), RightSleeve()
        for s in sleeves:
            s.add_to_scene(spec, scene)
        if not cls.PANEL:
            return
        COLS = cls.PANEL
        # the front panel hangs between the inner sides of the armholes: its first three rows are sewn to them
        left, right = sleeves
        names, pos = [], np.zeros((COLS, ROWS, 3))
        for c in range(COLS):
            for r in range(ROWS):
                pos[c, r] = [(c - (COLS - 1) / 2) * SPACING, 0.0, 3.0 - r * SPACING]
                b = spec.worldbody.add_body(name='panel/p%d_%d' % (c, r), pos=list(pos[c, r]))
                b.explicitinertial, b.mass, b.inertia = True, Sleeve.AREA_DENSITY * SPACING ** 2, [1e-8] * 3
                for axis, k in zip(np.eye(3), 'xyz'):
                    b.add_joint(name='panel/p%d_%d%s' % (c, r, k), type=mujoco.mjtJoint.mjJNT_SLIDE, axis=list(axis))
                names.append(b.name)
        idx = lambda c, r: c * ROWS + r                                                             # noqa: E731
        tri = [t for c in range(COLS - 1) for r in range(ROWS - 1)
               for t in ((idx(c, r), idx(c + 1, r), idx(c, r + 1)), (idx(c + 1, r), idx(c + 1, r + 1), idx(c, r + 1)))]
        f = spec.add_flex(name='panel/sheet', dim=2, radius=Sleeve.RADIUS, vertbody=names, elem=np.array(tri).ravel().tolist())
        f.vert = np.zeros(3 * len(names)).tolist()
        f.selfcollide = int(mujoco.mjtFlexSelf.mjFLEXSELF_NONE)
        f.edgedamping = 0.002
        f.contype, f.conaffinity, f.priority, f.condim = 0, CLOTH_CONTACT_BIT, 1, 3
        f.friction, f.solref, f.rgba = [Sleeve.FRICTION, 0.005, 0.0001], list(Sleeve.SOLREF), list(Sleeve.RGBA)
        e = spec.add_equality(name='panel/edges', type=mujoco.mjtEq.mjEQ_FLEX, objtype=mujoco.mjtObj.mjOBJ_FLEX, name1=f.name)
        e.solref, e.solimp = list(Sleeve.EDGE_SOLREF), list(Sleeve.EDGE_SOLIMP)
        # the person's right is at -x: the panel's first column is sewn to the right sleeve's inner side (+x)
        for c, s, ring in ((0, right, (2, 3, 4)), (COLS - 1, left, (10, 9, 8))):
            for r, k in enumerate(ring):
                q = spec.add_equality(name='panel/sew%d_%d' % (c, r), type=mujoco.mjtEq.mjEQ_CONNECT, objtype=mujoco.mjtObj.mjOBJ_BODY,
                                      name1='panel/p%d_%d' % (c, r), name2=s.n('v%d' % k))
                q.solref, q.solimp = list(Sleeve.EDGE_SOLREF), list(Sleeve.EDGE_SOLIMP)

    def _hang_sleeve(self, strength):
        """Nothing hangs from the robot here: :class:`Gown` places the cloth."""


for _p in (0, 8, 10, 12):
    _n = 'Gown%d' % _p
    if 'two_arm/%s-v0' % _n not in registry:
        globals()[_n + 'Env'] = type(_n + 'Env', (GownSawyerEnv,), {'PANEL': _p, '__module__': __name__})
        register(id='two_arm/%s-v0' % _n, entry_point='%s:%sEnv' % (__name__, _n), max_episode_steps=300)


class Gown:
    """The scene with two hands. ``bent``: how far the elbows are bent beyond the usual 90 degrees, in units of PR 27's 15.
    ``person``: a seed that gives this person their own size (0.92 to 1.08) and, for each arm apart, up to 7 degrees more or less
    at the shoulder and the elbow, and moves each hand's start by up to 5 cm; None is the one usual body.
    ``pull``, ``gain``: how far (m) and how strongly a hand makes up for a sleeve that hangs back.
    ``yield_at``: above this force of the cloth on the person (N) a hand makes up for less, in proportion.
    ``slow``: how many times longer the path takes.
    ``second``: the right hand waits at the start until the left arm is dressed.
    ``panel``: points across the front. ``lag``: steps the right hand starts after the left."""

    reach = None                             # share of the upper arm the path goes on a bent arm; None: as in the path

    def __init__(self, bent=0.0, panel=8, lag=0, person=None, pull=0.05, gain=0.35, second=False, yield_at=None, slow=1.0):
        from tools.generalization import variants
        from tools.generalization.run_split import POSTURE
        delta = {j: -bent * v for j, v in POSTURE.items() if 'left' in j}
        delta.update({j.replace('_left_', '_right_'): v if 'elbow' in j else -v for j, v in delta.items()})
        size, self.start_shift = 1.0, {s: np.zeros(3) for s in SIDES}
        if person is not None:
            rng = np.random.default_rng([person, 77])
            size = float(rng.uniform(0.92, 1.08))
            for s in SIDES:
                for j in ('shoulder_x', 'elbow'):
                    k = 'j_%s_%s' % (s, j)
                    delta[k] = delta.get(k, 0.0) + float(np.radians(rng.uniform(-7, 7)))
                self.start_shift[s] = rng.uniform(-0.05, 0.05, 3)
        self.panel = panel
        self.gym_env = variants.make(self.env_id(), size, size, delta)
        self.env = self.gym_env.unwrapped
        self.lag, self.pull, self.gain, self.second = dict(left=0, right=lag), pull, gain, second
        self.yield_at, self.slow = yield_at, slow

    def env_id(self):
        return 'two_arm/Gown%d-v0' % self.panel

    def start_hands(self, start=0.10):
        """The arms' body ids and where the hands start."""
        m = self.env.sim.model
        self.ids = {s: [m.body(body_name('%s_%s' % (s, j))).id for j in ('shoulder', 'elbow', 'wrist')] for s in SIDES}
        self.hands, self.goals = {}, {}
        r = human_params(self.env.gender).hand_radius
        for s in SIDES:
            a = self.arm(s)
            tip = a.wrist + 2 * r * a.along
            centre = tip + (start + Sleeve.LENGTH / 2) * a.along + self.start_shift[s]
            self.hands[s] = centre + [0, -a.along[1] * 0 - Sleeve.HOLD_OFFSET[1] + Sleeve.LENGTH / 2, Sleeve.BASE_RADIUS - Sleeve.HOLD_OFFSET[2]]

    def reset(self, seed, start=0.10):
        """Hands ``start`` m in front of the person's, sleeves hanging from them for 1.5 s."""
        e = self.env
        e.reset(seed=seed)
        m, d = e.sim.model, e.sim.data
        self.sleeves = dict(left=e.sleeve, right=RightSleeve())
        self.sleeves['right'].bind(e.sim)
        self.start_hands(start)
        self._take_hold()
        for s in SIDES:
            self.sleeves[s].place(self.hands[s])
        if self.panel:
            for q in range(m.neq):         # sewn point on point, whatever the compiled model's distances
                if m.equality(q).name.startswith('panel/sew'):
                    m.eq_data[q, :6] = 0
            top = {s: self.sleeves[s].vertices - self.sleeves[s].top + self.hands[s] + np.array(Sleeve.HOLD_OFFSET) for s in SIDES}
            for c in range(self.panel):
                w = c / (self.panel - 1)
                for q in range(ROWS):
                    k = min(q, 2)
                    p = (1 - w) * top['right'][(2, 3, 4)[k]] + w * top['left'][(10, 9, 8)[k]] - [0, 0, max(q - 2, 0) * SPACING]
                    for i, x in enumerate('xyz'):
                        j = m.joint('panel/p%d_%d%s' % (c, q, x)).id
                        d.qpos[m.jnt_qposadr[j]] = p[i] - m.body('panel/p%d_%d' % (c, q)).pos[i]
                        d.qvel[m.jnt_dofadr[j]] = 0
        self.goals = {s: h.copy() for s, h in self.hands.items()}
        e.sim.substep_hooks[:] = [self._move]
        e.sim.forward()
        self.flexes = [mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_FLEX, n) for n in (['cloth/sleeve', 'cloth2/sleeve'] + (['panel/sheet'] if self.panel else []))]
        for _ in range(15):
            e.sim.step()
        self.offset = {s: self.hands[s] - self.centre(s) for s in SIDES}
        if self.second:
            self.lag['right'] = 0
        self.now = 0.0
        self.best, self.peak, self.step_n = dict.fromkeys(SIDES, -9.0), 0.0, 0
        self.forces = dict.fromkeys(('sleeves', 'panel'), 0.0)

    def _take_hold(self):
        """Who holds the sleeves: ideal hands, so the env's own robot is parked and touches nothing."""
        e = self.env
        for g in e.robot_geoms:
            e.sim.model.geom_contype[g] = e.sim.model.geom_conaffinity[g] = 0

    def _command(self):
        """Before each control step, with ``goals`` set: nothing to do for ideal hands (tools/two_robot_sleeves has robots)."""

    def _move(self):
        e = self.env
        for s in SIDES:
            v = self.goals[s] - self.hands[s]
            self.hands[s] = self.hands[s] + v * min(1.0, SPEED * e.sim.timestep / max(np.linalg.norm(v), 1e-9))
            self.sleeves[s].move_anchor(self.hands[s])

    def arm(self, s):
        x = self.env.sim.data.xpos
        shoulder, elbow, wrist = (x[i].copy() for i in self.ids[s])
        return SimpleNamespace(shoulder=shoulder, elbow=elbow, wrist=wrist, along=(wrist - elbow) / np.linalg.norm(wrist - elbow))

    def centre(self, s):
        return np.concatenate(self.sleeves[s].triangle_points()).mean(axis=0)

    def goal(self, s, step, path, lead=0.015):
        """tools/dressing_path's goal for one arm. The usual script waits 60 steps at the hand; here the wait is 20."""
        a, p = self.arm(s), PATHS[path]
        past, lift, reach, phase = 0.0, 0.0, 0.9, float(np.interp(step, (0, 60, 110, 167, 200), (0, 0, 1, 2, 2)))
        if 'ramp' in p:
            k, w = float(np.interp(bend(a.shoulder, a.elbow, a.wrist), p['ramp'], (0, 1))), PATHS['wide slow']
            past, lift, reach = k * w['past'], k * w['lift'], 0.9 + k * ((self.reach or w['reach']) - 0.9)
            phase += k * (float(np.interp(step, w['steps'], (0, 0, 1, 2, 2))) - phase)
        hand = a.wrist + (2 * human_params(self.env.gender).hand_radius + lead) * a.along
        up = np.array([0, 0, lift])
        corner = a.elbow - past * a.along + up
        target = hand + (corner - hand) * phase if phase <= 1 else corner + (a.shoulder + up - corner) * (phase - 1) * reach
        gap = (self.hands[s] - self.centre(s)) - self.offset[s]
        return target + self.offset[s] + self.gain * (min(1.0, self.yield_at / max(self.now, 1e-9)) if self.yield_at else 1.0) * gap * min(1.0, self.pull / max(np.linalg.norm(gap), 1e-9))

    def held(self, s):
        """This arm has gone far enough: it stays where it is."""
        return self.best[s] >= self.env.config('task_success_threshold')

    def step(self, path):
        e = self.env
        done = {s: self.held(s) for s in SIDES}
        if self.second and not done['left']:
            self.lag['right'] = self.step_n
        for s in SIDES:
            self.goals[s] = self.hands[s].copy() if done[s] else self.goal(s, (self.step_n - self.lag[s]) / self.slow, path)
        self._command()
        e.sim.step()
        self.step_n += 1
        r = human_params(e.gender).hand_radius
        for s in SIDES:
            a = self.arm(s)
            self.best[s] = max(self.best[s], dressing_reward(sleeve_on_arm(*self.sleeves[s].triangle_points(), a.shoulder, a.elbow, a.wrist, r, r, r)))
        f = [sum(float(np.linalg.norm(c[2])) for c in e.sim.flex_contacts(k, e.human_geoms)) for k in self.flexes]
        self.forces = dict(sleeves=max(self.forces['sleeves'], f[0] + f[1]), panel=max(self.forces['panel'], sum(f[2:])))
        self.now = sum(f)
        self.peak = max(self.peak, self.now)
        return done
