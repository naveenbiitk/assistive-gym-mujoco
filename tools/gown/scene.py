"""A seated person and a whole hospital gown (card 359). MuJoCo 4.2.0.

The person is the dressing task's, both arms live. The gown is the original Assistive Gym's (``tools/gown/mesh.py``), one MuJoCo flex with the fabric
of the port's sleeve (``envs/agents/sleeve.py``): the same weight per area, friction, thickness and edge constraints, and the same weak springs in place
of bending stiffness. It touches the person and the wheelchair, not itself.
"""
import os

import mujoco
import numpy as np

from assistive_mujoco.envs.agents.agent import Agent
from assistive_mujoco.envs.agents.furniture import Wheelchair
from assistive_mujoco.envs.agents.human import Human
from assistive_mujoco.envs.agents.sleeve import CLOTH_CONTACT_BIT, Sleeve
from assistive_mujoco.envs.dressing import LEFT_ARM_JOINTS
from assistive_mujoco.envs.dressing_envs import DressingSawyerEnv
from assistive_mujoco.envs.human_creation import PREFIX as HUMAN, body_name
from assistive_mujoco.envs.human_params import DRESSING_POSE, RIGHT_ARM_JOINTS, human_params
from tools.gown.mesh import FILE, edges_of

SIDES = ('left', 'right')
SPEED = 0.25                                                    # m/s, the most a hand moves


def both_arms(pose, right=None):
    """``pose`` of the left arm (rad) on both arms. The joints about the forward and the upright axis turn the other way on the right."""
    out = dict(pose)
    for j in RIGHT_ARM_JOINTS:
        v = (right or pose).get(j.replace('_right_', '_left_'), 0.0)
        out[j] = v if j.endswith(('elbow', '_shoulder_y', '_pecs_y')) else -v
    return out


class Gown(Agent):
    prefix = 'gown/'
    HOME = np.array([0.0, 0.0, 4.0])                            # where the compiled model has it, clear of everything
    BEND_STIFFNESS, BEND_DAMPING = Sleeve.BEND_STIFFNESS, Sleeve.BEND_DAMPING

    def __init__(self, file=FILE, hold='shoulder'):
        with np.load(file) as f:
            self.data = {k: f[k] for k in f.files}
        self.vertices, self.elements = self.data['vertices'], self.data['elements']
        t = self.vertices[self.elements]
        area = 0.5 * np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1)
        share = np.zeros(len(self.vertices))
        for k in range(3):
            np.add.at(share, self.elements[:, k], area / 3)
        self.mass = Sleeve.AREA_DENSITY * share
        self.hold = {s: self.hold_points(s, hold) for s in SIDES}

    def hold_points(self, side, how):
        """(the points a hand holds, where the hand is, the direction of its fingers' width). ``seam``: a wide clamp along the shoulder, from the armhole's
        top to the gown's upper back corner, where the ties of the neck are. ``corner``, ``armhole``: a small pinch at one of its two ends,
        ``shoulder``: half way."""
        v = self.vertices
        mine = np.where(np.sign(v[:, 0]) == (1 if side == 'left' else -1))[0]
        corner, r = v[self.corner(side)], self.data['armhole_' + side]
        hole = v[r[:, 0].astype(int)]
        top = hole[np.argmax(hole[:, 2])]
        along = (corner - top) / np.linalg.norm(corner - top)
        if how == 'seam':
            x = (v[mine] - top) @ along
            k = mine[(np.linalg.norm(v[mine] - top - np.outer(np.clip(x, 0, np.linalg.norm(corner - top)), along), axis=1) < 0.02)]
            return k, top, along
        at = {'corner': corner, 'shoulder': 0.5 * (corner + top), 'armhole': top}[how]
        k = mine[np.argsort(np.linalg.norm(v[mine] - at, axis=1))[:4]]
        return k, v[k].mean(axis=0), along

    def corner(self, side):
        """The gown's upper back corner on this side, the highest point of the hanging gown."""
        mine = np.where(np.sign(self.vertices[:, 0]) == (1 if side == 'left' else -1))[0]
        return mine[np.argmax(self.vertices[mine, 2])]

    def bending_pairs(self):
        """Points opposite each other across an inner edge."""
        across = {}
        for t in self.elements:
            for k in range(3):
                across.setdefault(tuple(sorted((t[k], t[(k + 1) % 3]))), []).append(t[(k + 2) % 3])
        return [tuple(p) for p in across.values() if len(p) == 2]

    def add_to_scene(self, spec, touching):
        world, names, held = spec.worldbody, [], {}
        for s in SIDES:
            world.add_body(name=self.n('hand_' + s), mocap=True, pos=list(self.HOME + self.hold[s][1]))
            held.update({int(k): s for k in self.hold[s][0]})
        for k, (p, w) in enumerate(zip(self.vertices + self.HOME, self.mass)):
            b = world.add_body(name=self.n('v%d' % k), pos=list(p))
            b.explicitinertial, b.mass, b.inertia = True, max(float(w), Sleeve.HOLD_MASS if k in held else 1e-4), [1e-8] * 3
            for axis, c in zip(np.eye(3), 'xyz'):
                b.add_joint(name=self.n('v%d%s' % (k, c)), type=mujoco.mjtJoint.mjJNT_SLIDE, axis=list(axis))
            names.append(b.name)
        f = spec.add_flex(name=self.n('cloth'), dim=2, radius=Sleeve.RADIUS, vertbody=names, elem=self.elements.ravel().tolist())
        f.vert = np.zeros(3 * len(names)).tolist()
        f.selfcollide = int(mujoco.mjtFlexSelf.mjFLEXSELF_NONE)
        f.contype, f.conaffinity, f.priority, f.condim = 0, CLOTH_CONTACT_BIT, 1, 3
        f.friction, f.solref, f.rgba = [Sleeve.FRICTION, 0.005, 0.0001], list(Sleeve.SOLREF), [0.55, 0.76, 0.86, 1.0]
        e = spec.add_equality(name=self.n('edges'), type=mujoco.mjtEq.mjEQ_FLEX, objtype=mujoco.mjtObj.mjOBJ_FLEX, name1=f.name)
        e.solref, e.solimp = list(Sleeve.EDGE_SOLREF), list(Sleeve.EDGE_SOLIMP)
        for k, s in held.items():
            q = spec.add_equality(name=self.n('hold_%s_%d' % (s, k)), type=mujoco.mjtEq.mjEQ_CONNECT, objtype=mujoco.mjtObj.mjOBJ_BODY,
                                  name1=names[k], name2=self.n('hand_' + s))
            q.solref, q.solimp = list(Sleeve.EDGE_SOLREF), list(Sleeve.EDGE_SOLIMP)
        for k, n in enumerate(names):
            spec.body(n).add_site(name=self.n('s%d' % k), group=4)
        t = spec.add_tendon(name=self.n('neck'), width=0.004, group=4, rgba=[0.2, 0.3, 0.5, 0], limited=1, range=[0, 9.0], solref_limit=list(Sleeve.EDGE_SOLREF), solimp_limit=list(Sleeve.EDGE_SOLIMP))
        neck = spec.body(body_name('neck'))                          # the strap behind the neck, open (9 m long) until ``close_neck``; it goes round the neck, not through it
        shape = next(g for g in neck.geoms if g.type == mujoco.mjtGeom.mjGEOM_CAPSULE)
        w = neck.add_geom(name=self.n('round_neck'), type=mujoco.mjtGeom.mjGEOM_CYLINDER, size=[shape.size[0] + 0.004, shape.size[1] + 0.05, 0], group=4, contype=0, conaffinity=0, mass=0, rgba=[0, 0, 0, 0])
        w.pos, w.quat = shape.pos, shape.quat
        neck.add_site(name=self.n('behind_neck'), pos=list(np.array(shape.pos) + [0, shape.size[0] + 0.05, 0]), group=4)
        t.wrap_site(self.n('s%d' % self.corner('left')))
        t.wrap_geom(self.n('round_neck'), self.n('behind_neck'))
        t.wrap_site(self.n('s%d' % self.corner('right')))
        if self.BEND_STIFFNESS:
            for q, (a, b) in enumerate(self.bending_pairs()):
                rest = float(np.linalg.norm(self.vertices[a] - self.vertices[b]))
                t = spec.add_tendon(name=self.n('bend%d' % q), stiffness=[self.BEND_STIFFNESS, 0, 0], damping=[self.BEND_DAMPING, 0, 0], springlength=[rest, rest], group=4)
                t.wrap_site(self.n('s%d' % a))
                t.wrap_site(self.n('s%d' % b))
        touching = set(touching)
        for b in spec.bodies:
            if b.name in touching:
                for g in b.geoms:
                    if g.contype or g.conaffinity:
                        g.contype |= CLOTH_CONTACT_BIT

    def bind(self, sim):
        super().bind(sim)
        m = sim.model
        self.flex_id = self.name2id(mujoco.mjtObj.mjOBJ_FLEX, 'cloth')
        n = len(self.vertices)
        j = np.array([[self.name2id(mujoco.mjtObj.mjOBJ_JOINT, 'v%d%s' % (k, c)) for c in 'xyz'] for k in range(n)])
        self.qadr, self.dofadr = m.jnt_qposadr[j], m.jnt_dofadr[j]
        self.mocap = {s: int(m.body_mocapid[self.name2id(mujoco.mjtObj.mjOBJ_BODY, 'hand_' + s)]) for s in SIDES}
        self.grips = {s: [q for q in range(m.neq) if m.equality(q).name.startswith(self.n('hold_%s_' % s))] for s in SIDES}
        for s in SIDES:                                              # each point sits in the hand's frame where it does in the gown at rest
            for q in self.grips[s]:
                m.eq_data[q, :3], m.eq_data[q, 3:6] = 0, self.vertices[int(m.equality(q).name.rsplit('_', 1)[1])] - self.hold[s][1]
        self.neck = self.name2id(mujoco.mjtObj.mjOBJ_TENDON, 'neck')
        a = int(m.flex_vertadr[self.flex_id])
        self.slice = slice(a, a + n)

    def neck_gap(self):
        p = self.positions()
        return float(np.linalg.norm(p[self.corner('left')] - p[self.corner('right')]))

    def close_neck(self, strap):
        """The strap behind the neck closes if the two corners are no further apart than it is long (m), at the length they are apart and 1 cm more. True if it did."""
        gap = float(self.sim.data.ten_length[self.neck])             # the way round the neck
        if gap > strap:
            return False
        m = self.sim.model
        m.tendon_range[self.neck], m.tendon_rgba[self.neck, 3], m.tendon_group[self.neck] = [0, gap + 0.01], 1, 0
        return True

    def strap_on_neck(self):
        """The most the closed strap can press on the neck (N): twice its tension."""
        d = self.sim.data
        k = np.where((d.efc_type == int(mujoco.mjtConstraint.mjCNSTR_LIMIT_TENDON)) & (d.efc_id == self.neck))[0]
        return 2 * float(np.abs(d.efc_force[k]).sum())

    def let_go(self, side):
        self.sim.data.eq_active[self.grips[side]] = 0

    def place(self, positions):
        self.sim.data.qpos[self.qadr] = positions - (self.vertices + self.HOME)
        self.sim.data.qvel[self.dofadr] = 0

    def positions(self):
        return self.sim.data.flexvert_xpos[self.slice].copy()

    def ring(self, side, which='ring', p=None):
        r = self.data['%s_%s' % (which, side)]
        p = self.positions() if p is None else p
        a, b, w = r[:, 0].astype(int), r[:, 1].astype(int), r[:, 2:]
        return p[a] * (1 - w) + p[b] * w

    def cuff(self, side):
        return self.positions()[self.data['cuff_' + side].astype(int)]


class GownEnv(DressingSawyerEnv):
    """The dressing scene with both arms live and the whole gown. The gown is held by two hands without a body; the scene's robot stands aside, unused."""
    POSE, RIGHT, GOWN, FILE = dict(DRESSING_POSE), None, 'shoulder', FILE
    BASE = (3.0, 3.0, 0.9)

    class sleeve_class:                                         # the scene's own sleeve is not here
        def bind(self, sim):
            pass

    @classmethod
    def make_human(cls):
        return Human(LEFT_ARM_JOINTS + RIGHT_ARM_JOINTS, pose=both_arms(cls.POSE, cls.RIGHT))

    @classmethod
    def add_task_objects(cls, spec):
        Gown(cls.FILE, cls.GOWN).add_to_scene(spec, [b.name for b in spec.bodies if b.name.startswith((HUMAN, Wheelchair.prefix))])

    def init_robot_pose(self, *a, **k):
        pass

    def reset_info(self, draws):
        return {}

    def _hang_sleeve(self, strength):
        pass

    def _sense(self):
        pass

    def _get_obs(self):
        return None

    def _resolve_ids(self):
        super()._resolve_ids()
        self.gown = Gown(self.FILE, self.GOWN)
        self.gown.bind(self.sim)


def through(loop, line):
    """(net crossings, [(piece, place on it 0-1)]) of a line of points through the surface that spans the loop from its middle; as tools/dressing_path/ring.py."""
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


class Arm:
    def __init__(self, env, side):
        x, m = env.sim.data.xpos, env.sim.model
        self.shoulder, self.elbow, self.wrist = (x[m.body(body_name('%s_%s' % (side, j))).id].copy() for j in ('shoulder', 'elbow', 'wrist'))
        self.along = (self.wrist - self.elbow) / np.linalg.norm(self.wrist - self.elbow)
        self.tip = self.wrist + 2 * human_params(env.gender).hand_radius * self.along
        self.line = np.array([self.shoulder, self.elbow, self.wrist, self.tip])


def up_the_arm(env, side, which='ring', p=None):
    """How far the sleeve's middle (``ring``) or its shoulder end (``armhole``) is up the upper arm, 0 at the elbow and 1 at the shoulder, by the place
    where the arm's line crosses it. 0 when the arm is not through it, or only below the elbow."""
    net, at = through(env.gown.ring(side, which, p), Arm(env, side).line)
    upper = [t for k, t in at if k == 0]
    return 1 - float(np.mean(upper)) if net and upper else 0.0
