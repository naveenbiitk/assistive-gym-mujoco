"""A person in a wheelchair whose left arm hangs limp, and one sleeve of a gown (card #369). MuJoCo 4.2.0 only.

The arm has its real weight and nothing in it helps: its joints only resist a little when they turn. It lies where it falls: on a cushion on the lap, on the armrest,
or beside the chair. The body is the gym's one with real legs and de Leva's weights (``body='real'``, card #375). The shoulder blade is held by the trunk (springs), as in a person who sits. The sleeve is the dressing task's, the one of every sleeve card here.
"""
import math

import mujoco
import numpy as np

from assistive_mujoco.core.scene import add_floor, new_world
from assistive_mujoco.envs.agents.furniture import Wheelchair
from assistive_mujoco.envs.agents.human import group_joints
from assistive_mujoco.envs.agents.sleeve import CLOTH_CONTACT_BIT, Sleeve
from assistive_mujoco.envs.human_creation import DEFAULT_MASS, PREFIX, BodySize, add_human
from assistive_mujoco.envs.human_params import SITTING_POSE
from assistive_mujoco.envs.human_shape import thigh

assert mujoco.__version__ == '4.2.0', 'this experiment is for MuJoCo 4.2.0 only, not %s' % mujoco.__version__

STEP, CUSHION = 0.002, 0.015                                    # s; m, half the cushion's thickness
JOINTS = group_joints('left_arm')
GROUPS = ('usual', 'thick arms', 'elbow stays bent', 'stiff shoulder', 'spasms')
USUAL = dict(person=-1, group='usual', body='real', impratio=100.0, flesh=0.04, gender='male', height=1.0, thickness=1.0, bent=0.0, reach=1.0, tone=0.0, rest='lap', pose=(-10.0, -20.0, 0.0, -80.0, 0.0))
SKIN, TOOL_BIT = [0.80, 0.62, 0.50, 1], 8


def draw(person):
    """Person number ``person``; the five groups take turns. ``bent``: the elbow cannot be straightened further than this (rad). ``reach``: share of the usual range of
    the arm's joints. ``tone``: how strongly a spastic elbow pulls back to a right angle (Nm/rad), the more when it is stretched fast. ``pose``: where the arm falls from (degrees)."""
    r, group = np.random.default_rng([369, person]), GROUPS[person % 5]
    rest = str(r.choice(['lap', 'armrest', 'beside']))
    start = dict(lap=(-8, -28, -22, -80, 0), armrest=(-14, -15, 20, -80, 0), beside=(-38, 0, 0, -20, 0))[rest]
    return dict(person=person, group=group, gender=str(r.choice(['male', 'female'])), height=float(r.uniform(0.9, 1.1)),
                thickness=float(r.uniform(1.25, 1.5) if group == 'thick arms' else r.uniform(0.85, 1.2)),
                bent=float(np.radians(r.uniform(30, 60))) if group == 'elbow stays bent' else 0.0,
                reach=float(r.uniform(0.5, 0.65)) if group == 'stiff shoulder' else 1.0,
                tone=float(r.uniform(2.0, 5.0)) if group == 'spasms' else 0.0,
                rest=rest, pose=tuple(np.array(start) + r.uniform(-6, 6, 5)))


# numpy's own are ten times slower for three numbers, and these are called some thousand times a second
def norm(v):
    return math.sqrt(v.dot(v))


def clip(x, lo, hi):
    return lo if x < lo else hi if x > hi else x


def cross(a, b):
    (a, b, c), (x, y, z) = np.asarray(a).tolist(), np.asarray(b).tolist()
    return np.array([b * z - c * y, c * x - a * z, a * y - b * x])


def rotation(q):
    R = np.zeros(9)
    mujoco.mju_quat2Mat(R, q)
    return R.reshape(3, 3)


def quat(R):
    q = np.zeros(4)
    mujoco.mju_mat2Quat(q, np.asarray(R, float).ravel())
    return q


def frame(y, up=(0.0, 0.0, 1.0)):
    """Rotation matrix whose y points along ``y`` and whose z is as near as possible to ``up``."""
    y = np.asarray(y, float) / norm(y)
    z = np.asarray(up, float) - (np.asarray(up, float) @ y) * y
    z = z / norm(z)
    return np.column_stack([cross(y, z), y, z])


def through(loop, line):
    """[(piece of the line, place on it 0 to 1)] where a line of points crosses the surface that spans the loop from its middle, and the net number of crossings."""
    centre, net, at = loop.mean(axis=0), 0, []
    p, q = loop - centre, np.roll(loop, -1, axis=0) - centre
    for k, (a, b) in enumerate(zip(line[:-1], line[1:])):
        M = np.stack([np.broadcast_to(a - b, p.shape), p, q], axis=2)
        det = np.linalg.det(M)
        ok = np.abs(det) > 1e-15
        x = np.linalg.solve(M[ok], np.broadcast_to(a - centre, (int(ok.sum()), 3))[..., None])[..., 0]
        hit = (x[:, 0] >= 0) & (x[:, 0] < 1) & (x[:, 1] >= 0) & (x[:, 2] > 0) & (x[:, 1] + x[:, 2] <= 1)
        net += int(np.sign(det[ok][hit]).sum())
        at += [(k, float(t)) for t in x[hit, 0]]
    return net, at


class WideSleeve(Sleeve):
    """The next size up, a fifth wider, for thick arms (gowns come in sizes)."""
    BASE_RADIUS, CUFF_RADIUS = 0.13, 0.09


class Scene:
    """The chair, the person and the sleeve. Subclasses add what holds the hand and what holds the sleeve (``tools``) and move them (``control``)."""

    MORE, POSE, INTEGRATOR = (), SITTING_POSE, mujoco.mjtIntegrator.mjINT_IMPLICITFAST      # joints beside the limp arm's that can move; how the person sits
    WIDE = 0.26                                               # m, half the cushion's width; its left edge stays where it is

    def __init__(self, who=None, cloth=True):
        self.who, self.cloth = {**USUAL, **(who or {})}, cloth
        self.build()
        self.peak = dict(cloth=0.0, robot=0.0, all=0.0, hold=0.0, edge=0.0, traction=0.0, raised=0.0)
        self.stage, self.why, self.log = '', '', {}

    # ------------------------------------------------------------- hooks
    def tools(self, spec):
        pass

    def bind_tools(self):
        pass

    def park(self):
        """Called while the arm falls to its place: what else can move stays out of the way."""

    def control(self):
        """Called before every physics step; it must set the arm's ``qfrc_applied`` anew."""
        self.d.qfrc_applied[self.dof] = 0

    # ------------------------------------------------------------- the model
    def build(self):
        w = self.who
        s = self.spec = new_world(STEP, (0, 0, -9.81), name='limp_arm', integrator=self.INTEGRATOR)
        s.option.cone, s.option.impratio = mujoco.mjtCone.mjCONE_ELLIPTIC, w['impratio']      # without 100 here, cloth that is pressed creeps as if it were oiled (card #381)
        s.visual.global_.offwidth, s.visual.global_.offheight = 1280, 960
        add_floor(s)
        Wheelchair.add_to_scene(s, arm_mount=False)
        size = BodySize(DEFAULT_MASS[w['gender']] * w['thickness'] ** 1.5 * w['height'], w['thickness'], w['height'], shape=w['body'])
        add_human(s, w['gender'], JOINTS + self.MORE, pose=self.POSE, gravcomp=0.0, size=size, servos=False)
        for j in JOINTS:
            q = s.joint(PREFIX + j)
            q.damping, q.solref_limit = [0.2 if 'wrist' in j or 'forearm' in j else 0.8, 0, 0], [0.02, 1]
            if 'pecs' in j:
                q.stiffness, q.damping = [60, 0, 0], [6, 0, 0]
            else:
                q.range = np.array(q.range) * w['reach']
            if j.endswith('elbow'):
                q.range = [np.radians(-128), -w['bent']]
        for g in s.geoms:
            if g.name.startswith(PREFIX):
                g.rgba, g.friction, g.solref = SKIN, [0.4, 0.005, 0.0001], [0.02, 1]
            if g.name.startswith((PREFIX, 'furniture/')) and g.contype:
                g.conaffinity |= TOOL_BIT                        # tools and robots touch the person and the chair
        fore, hand = s.geom(PREFIX + 'left_forearm'), s.body(PREFIX + 'left_hand')
        palm, t = s.geom(PREFIX + 'left_hand'), w['thickness']
        R = float(palm.size[0])
        if w['body'] == 'tubes':
            R *= (1 + 0.4 * (t - 1)) / t                         # this body makes a thick person's hand as much thicker as the arm; hands grow less
        palm.size, palm.pos = [R, 0, 0], [0, 0, -R]
        r = float(fore.size[0])                                  # the gym's hand and forearm are two balls that touch in one point; people have a wrist there
        z = float(hand.pos[2])
        s.body(PREFIX + 'left_forearm').add_geom(name=PREFIX + 'left_wrist', type=mujoco.mjtGeom.mjGEOM_CAPSULE, size=[min(0.85 * r, 0.68 * R), 0, 0], mass=0.0, rgba=SKIN,
                                                 fromto=[0, 0, z + 1.2 * r, 0, 0, z - 0.4 * r], friction=[0.4, 0.005, 0.0001], solref=[0.02, 1], conaffinity=1 | TOOL_BIT)
        s.add_exclude(bodyname1=PREFIX + 'chest', bodyname2=PREFIX + 'left_upperarm')           # thick bodies overlap here from the start
        if w['flesh']:                                           # but the arm does not go through the trunk: it comes to rest against it, and the flesh gives way over this depth (m)
            for k in ('chest', 'waist'):
                c = s.geom(PREFIX + k)
                c.parent.add_geom(name=PREFIX + k + '_flesh', type=c.type, pos=c.pos, quat=c.quat, size=c.size, fromto=c.fromto, mass=0.0, contype=0, conaffinity=0, group=4)
                s.add_pair(name=k + '_arm', geomname1=PREFIX + k + '_flesh', geomname2=PREFIX + 'left_upperarm', condim=3, friction=[0.3, 0.3, 0.005, 0.0001, 0.0001],
                           solref=[0.04, 1], solimp=[0.05, 0.95, w['flesh'], 0.5, 2])
        t = s.body(PREFIX + 'left_thigh')                        # a flat cushion on the lap, as carers put it under a weak arm
        front = -float(np.array(thigh(w['gender'], 1.0, w['thickness'], w['height']))[:, 1].min()) if w['body'] == 'real' else float(s.geom(PREFIX + 'left_thigh').size[0])
        half, long = 0.5 * float(np.linalg.norm(np.array(t.pos) - np.array(s.body(PREFIX + 'right_thigh').pos))), float(s.body(PREFIX + 'left_shin').pos[2])
        t.add_geom(name=PREFIX + 'cushion', type=mujoco.mjtGeom.mjGEOM_BOX, size=[self.WIDE, CUSHION, 0.21], pos=[-half + 0.26 - self.WIDE, -(front + CUSHION), 0.5 * long - 0.06], mass=0.0, rgba=[0.45, 0.55, 0.75, 1],
                   friction=[0.6, 0.005, 0.0001], solref=[0.03, 1], conaffinity=1 | TOOL_BIT)
        s.body(PREFIX + 'left_upperarm').add_site(name='shoulder', group=4)
        s.add_sensor(name='shoulder', type=mujoco.mjtSensor.mjSENS_FORCE, objtype=mujoco.mjtObj.mjOBJ_SITE, objname='shoulder')
        if self.cloth:
            self.sleeve = WideSleeve() if w['thickness'] > 1.2 else Sleeve()
            self.sleeve.add_to_scene(s, [b.name for b in s.bodies if b.name.startswith((PREFIX, 'furniture/'))])
        self.tools(s)
        m = self.m = self.model = s.compile()
        d = self.d = self.data = mujoco.MjData(m)
        if self.cloth:
            self.sleeve.bind(self)
            c = self.sleeve
            self.held_at = c.vertices - c.top                     # each point of the sleeve from the clamp, in the clamp's frame
            for k in c.held:                                      # MuJoCo puts the joint 1 m beside the point if it is not told; that only works for a clamp that never turns
                q = m.equality(c.n('hold%d' % k)).id
                m.eq_data[q, :3], m.eq_data[q, 3:6] = 0, self.held_at[k]
        J = [m.joint(PREFIX + j) for j in JOINTS]
        self.adr, self.dof = np.array([j.qposadr[0] for j in J]), np.array([j.dofadr[0] for j in J])
        self.range = np.array([m.jnt_range[j.id] for j in J])
        self.elbow = JOINTS.index('j_left_elbow')
        q = np.zeros(len(J))
        q[[JOINTS.index('j_left_' + k) for k in ('shoulder_x', 'shoulder_y', 'shoulder_z', 'elbow', 'forearm')]] = np.radians(w['pose'])
        d.qpos[self.adr] = np.clip(q, self.range[:, 0], self.range[:, 1])
        self.C, self.S, self.E, self.W = (m.body(PREFIX + k).id for k in ('chest', 'left_upperarm', 'left_forearm', 'left_hand'))
        self.gu, self.gf, self.gh, self.gw = (m.geom(PREFIX + 'left_' + k).id for k in ('upperarm', 'forearm', 'hand', 'wrist'))
        self.is_person = np.array([m.geom(g).name.startswith(PREFIX) and bool(m.geom_contype[g]) for g in range(m.ngeom)] + [False])
        self.is_tool = np.zeros(m.ngeom + 1, bool)
        self.is_grip = np.zeros(m.ngeom + 1, bool)               # the part that holds the hand: its force on the hand is counted apart
        self.is_hand = np.zeros(m.ngeom + 1, bool)
        self.is_hand[[self.gh, self.gw]] = True
        self.arm_weight = 9.81 * float(m.body_mass[[self.S, self.E, self.W]].sum())
        self.sensor = int(m.sensor('shoulder').adr[0])
        self.lengths = (float(np.linalg.norm(m.body_pos[self.E])), float(np.linalg.norm(m.body_pos[self.W])))
        self.radius = {k: float(m.geom_size[g][0]) for k, g in (('upper', self.gu), ('fore', self.gf), ('hand', self.gh), ('wrist', self.gw))}
        self.wrist_long = 1.2 * self.radius['fore']               # so far up the forearm goes the piece called wrist
        mujoco.mj_forward(m, d)
        self.bind_tools()
        mujoco.mj_forward(m, d)

    # ------------------------------------------------------------- where things are
    def arm(self):
        """Shoulder, elbow, wrist, and the middle of the hand."""
        d = self.d
        return d.xpos[self.S].copy(), d.xpos[self.E].copy(), d.xpos[self.W].copy(), d.geom_xpos[self.gh].copy()

    def ring(self, k):
        n = self.sleeve.N_AROUND
        return self.sleeve.positions()[k * n:(k + 1) * n]

    def up(self, k=4):
        """How far ring ``k`` (4: the sleeve's middle, 0: its shoulder end) is up the upper arm: 0 at the elbow, 1 at the shoulder; below 0: on the forearm (-1 at the
        wrist); -2: not on the arm."""
        S, E, W, H = self.arm()
        net, at = through(self.ring(k), np.array([S, E, W, H + (H - W)]))
        if not net or not at:
            return -2.0
        x = [1 - t if p == 0 else -t if p == 1 else -1.0 for p, t in at]
        return float(np.mean(x))

    def raised(self):
        """How far the upper arm is from hanging straight down (rad)."""
        S, E = self.d.xpos[self.S], self.d.xpos[self.E]
        return math.acos(clip((S[2] - E[2]) / norm(S - E), -1.0, 1.0))

    # ------------------------------------------------------------- one step
    def read(self):
        """The forces now: cloth on the person, robots on the person, the hold on the hand, the pull on the shoulder along the upper arm (N)."""
        m, d, n = self.m, self.d, self.d.ncon
        g, fl, a = d.contact.geom[:n], d.contact.flex[:n], d.contact.efc_address[:n]
        on = self.is_person[g].any(axis=1) & (a >= 0)
        i = np.flatnonzero(on)
        f = np.zeros(0)
        if len(i):
            A, F = a[i], d.efc_force
            f = np.sqrt(F[A] ** 2 + F[A + 1] ** 2 + F[A + 2] ** 2)
        G, cloth = g[i], (fl[i] >= 0).any(axis=1)
        W, u = d.xpos[self.W], d.xpos[self.E] - d.xpos[self.W]    # where the grip touches the wrist's end of the forearm, it still holds the wrist: there the two shapes overlap
        edge = (G == self.gf).any(axis=1) & ((d.contact.pos[i] - W) @ u / np.linalg.norm(u) < self.wrist_long)
        tool, grip = self.is_tool[G].any(axis=1), self.is_grip[G].any(axis=1) & (self.is_hand[G].any(axis=1) | edge)
        out = self.now = dict(cloth=float(f[cloth].sum()), robot=float(f[tool & ~grip].sum()), hold=float(f[tool & grip].sum()), edge=float(f[tool & grip & edge].sum()))
        out['all'] = out['cloth'] + out['robot']
        x = d.sensordata[self.sensor:self.sensor + 3]             # what the trunk does to the arm at the shoulder, in the upper arm's frame: +z is a pull out of the joint
        out['traction'] = float(x[2])
        out['raised'] = self.raised()
        return out

    def tone(self):
        """A spastic elbow pulls back towards a right angle when it is stretched, and more the faster."""
        t = self.who['tone']
        if t:
            j = self.elbow
            more, v = float(self.d.qpos[self.adr[j]]) + np.pi / 2, float(self.d.qvel[self.dof[j]])
            if more > 0:
                self.d.qfrc_applied[self.dof[j]] -= t * more * (1 + max(0.0, v))

    def step(self, n=1, watch=None):
        m, d = self.m, self.d
        for _ in range(n):
            self.control()
            self.tone()
            t = d.time
            mujoco.mj_step(m, d)
            if d.time <= t or not np.isfinite(d.qpos).all():
                self.why = 'unstable'
                return False
            for k, v in self.read().items():
                self.peak[k] = max(self.peak[k], v)
                self.log[self.stage, k] = max(self.log.get((self.stage, k), -99.0), v)
            if watch is not None:
                watch(self)
        return True

    def settle(self, seconds=1.5, most=8.0):
        """The arm falls where it falls, until it lies still; the forces of this do not count."""
        m, d, still = self.m, self.d, 0
        for k in range(int(most / STEP)):
            d.qfrc_applied[self.dof] = 0
            self.tone()
            if self.cloth:                                        # the sleeve waits far above
                d.qpos[self.sleeve.qadr], d.qvel[self.sleeve.dofadr] = 0, 0
            self.park()
            mujoco.mj_step(m, d)
            still = still + 1 if np.abs(d.qvel[self.dof]).max() < 0.05 else 0
            if k * STEP > seconds and still * STEP > 0.3:
                break
        d.time, d.qvel[:] = 0.0, 0.0
