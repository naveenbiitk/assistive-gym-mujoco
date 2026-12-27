"""The cotton gown and the two tools that carry it (hub card #425).

One tool for each side: a hoop round two thirds of the armhole, from the armpit past the outside and the top to the front, open towards the person's middle (card #421, two thin rods that pinch the seam between them), and on its upper end a flat clamp of
17 cm that holds the shoulder seam up to the gown's upper corner (card #359) with the tab of the lock in its line (card #407). A small motor swings the clamp about the hoop's
upright axis: ahead of the hoop while the sleeve goes up the arm, to the back of the neck when the lock is closed.

The tool's own frame: origin in the hoop's middle, x along the stem away from the person, y the way the sleeve goes, towards the shoulder. z is up on the left and down on the right.
"""
import os

import mujoco
import numpy as np

from assistive_mujoco.envs.agents.sleeve import CLOTH_CONTACT_BIT, Sleeve
from assistive_mujoco.envs.agents.woven import FABRICS, sheet
from tools.cotton_gown import pattern
from tools.cotton_gown.pattern import SIDES
from tools.gown.scene import Gown

STEM, ROD, GAP, OUT = 0.08, 0.005, 0.006, 0.011              # m: stem from the hoop to the gripper; radius of a rod; before and behind the seam; outside the seam (card #421)
OPEN = 0.015                                                 # m: before and behind the seam when the gripper has opened
PIECES = 10
OVER, UNDER = 3, 1                                           # points of the armhole (15 degrees each) that the hoop reaches over its top to the front, and under the armpit
HOOKED = (16, 20)                                             # rows of the gown's points that the hook carries: 62 and 90 cm below the shoulder (card #405)
HOOP_KG, STEM_KG, CLAMP_KG, MOTOR_KG = 0.110, 0.050, 0.060, 0.077      # as in cards #359, #420, #421
SWING_NM, SWING_KP, SWING_KV = 3.0, 30.0, 1.5
UP = {'left': 1.0, 'right': -1.0}
PITCH = 0.35                                                 # rad that a second motor raises the clamp while the lock is closed, so that the hoop can lean over the shoulder, as an armhole does, while the clamp stays level
FAR = np.array([0.0, 0.0, 4.0])


def quat(R):
    q = np.zeros(4)
    mujoco.mju_mat2Quat(q, np.asarray(R, float).ravel())
    return q


class CottonGown(Gown):
    """The cut of pattern.py as an elastic sheet, tied to the two tools."""

    TILTS = True                                             # the clamp has a second motor (PITCH); card #405's tools don't

    def __init__(self, fabric='cotton', wide=1.0, front=None, back=None, lining=0.0, cuff=None, gathered=False, data=None, hook_low=0.02, hook_y=-0.02):
        self.cuff = cuff or wide * pattern.CUFF
        self.data, self.front, self.back, self.lining = data or pattern.make(wide, front, cuff, back=back), front or wide, back or wide, lining      # lining: friction of the sleeves' inside on skin, 0: as the rest of the gown (card #442)
        self.fabric, self.wide, self.r = fabric, wide, wide * pattern.BASE
        self.vertices, self.elements = self.data['vertices'], self.data['elements']
        self.mass = np.zeros(len(self.vertices))
        for t, a in zip(self.elements, pattern.areas(self.data)):
            self.mass[t] += FABRICS[fabric]['weight'] * a / 3
        a = 2 * np.pi * np.arange(pattern.AROUND) / pattern.AROUND
        self.on_hoop, self.on_clamp = {}, {}                  # point of the gown: its place on the tool (clamp: how far along it, m)
        for s in SIDES:
            ring, top = self.data['armhole_' + s][:, 0].astype(int), self.data['top_' + s]
            self.on_hoop[s] = {int(ring[j]): np.array([self.r * np.sin(a[j]), 0, UP[s] * self.r * np.cos(a[j])]) for j in range(-OVER, pattern.AROUND // 2 + UNDER + 1)}
            x = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(self.vertices[top], axis=0), axis=1))])
            self.on_clamp[s] = {int(k): float(d) for k, d in zip(top[1:], x[1:])}
            self.long = float(x[-1])
        self.on_hook = {s: {} for s in SIDES}                 # gathered (card #405): a hook on the stem and one at the hoop's lower end carry the lower part of the back half and of the side seam, as carers gather a gown up
        if gathered:
            at = {w: k for k, w in enumerate(self.data['what'])}
            for s in SIDES:
                for i in HOOKED:
                    d = 0.01 * (i == HOOKED[0])
                    self.on_hook[s][at['%s back %d 6' % (s, i)]] = np.array([self.r + OUT + 0.9 * STEM, 0.05, -(0.015 + d) * UP[s]])
                    self.on_hook[s][at['%s back %d 3' % (s, i)]] = np.array([self.r + OUT + 0.9 * STEM, 0.025, -(0.015 + d) * UP[s]])
                    self.on_hook[s][at['%s seam %d' % (s, i)]] = np.array([0.01, hook_y, -UP[s] * (self.r + OUT + hook_low + d)])      # the seam at the hoop's lower end, ``hook_low`` m below it and ``hook_y`` m towards the shoulder: the front between the two sides stays slack

    def corner(self, side):
        return int(self.data['top_' + side][-1])

    # ---------------------------------------------------------------- model
    def add_cloth(self, spec):
        world, names = spec.worldbody, []
        held = {k: s for s in SIDES for k in (*self.on_hoop[s], *self.on_clamp[s], *self.on_hook[s])}
        for k, p in enumerate(self.vertices + FAR):
            b = world.add_body(name=self.n('v%d' % k), pos=list(p))
            b.explicitinertial, b.mass, b.inertia = True, 0.6 * Sleeve.HOLD_MASS if k in held else float(self.mass[k]), [1e-8] * 3
            for axis, c in zip(np.eye(3), 'xyz'):
                b.add_joint(name=self.n('v%d%s' % (k, c)), type=mujoco.mjtJoint.mjJNT_SLIDE, axis=list(axis))
            b.add_site(name=self.n('s%d' % k), group=4)
            names.append(b.name)
        f = spec.add_flex(name=self.n('cloth'), dim=2, radius=Sleeve.RADIUS, vertbody=names, elem=self.elements.ravel().tolist())
        f.vert = np.zeros(3 * len(names)).tolist()
        f.selfcollide = int(mujoco.mjtFlexSelf.mjFLEXSELF_NONE)
        f.contype, f.conaffinity, f.priority, f.condim = 0, CLOTH_CONTACT_BIT, 1, 3
        f.friction, f.solref, f.rgba = [Sleeve.FRICTION, 0.005, 0.0001], list(Sleeve.SOLREF), [0.55, 0.76, 0.86, 1.0]
        uv = self.data['uv'].reshape(-1, 2)
        sheet(f, self.fabric, uv)
        f.elemtexcoord = np.arange(len(uv)).tolist()
        if self.lining:
            self.line(spec, f)
        for k, s in held.items():
            q = spec.add_equality(name=self.n('hold_%s_%d' % (s, k)), type=mujoco.mjtEq.mjEQ_CONNECT, objtype=mujoco.mjtObj.mjOBJ_BODY, name1=names[k],
                                  name2=self.n(('clamp_' if k in self.on_clamp[s] else 'hoop_') + s))
            q.solref, q.solimp, q.data = list(Sleeve.EDGE_SOLREF), list(Sleeve.EDGE_SOLIMP), np.zeros(len(q.data))
        spec.option.integrator = mujoco.mjtIntegrator.mjINT_DISCRETE
        spec.memory = max(spec.memory, 2 ** 30)

    def line(self, spec, f):
        """The sleeves become a second piece of cloth on the same points, so that they can have a friction of their own (as card #442's gown)."""
        inside = set(int(k) for s in SIDES for k in (*self.data['sleeve_' + s].ravel(), *self.data.get('edge_' + s, np.zeros((0, 2))).ravel()))      # edge: of a sleeve that is open along the top (card #442)
        sleeve, uv = np.array([all(int(k) in inside for k in t) for t in self.elements]), self.data['uv']
        g = spec.add_flex(name=self.n('lined'), dim=2, radius=Sleeve.RADIUS, vertbody=list(f.vertbody), elem=self.elements[sleeve].ravel().tolist())
        g.vert, g.selfcollide = np.zeros(3 * len(self.vertices)).tolist(), f.selfcollide
        for k in ('contype', 'conaffinity', 'priority', 'condim', 'solref', 'rgba', 'thickness', 'young', 'shear', 'poisson', 'elastic2d', 'damping'):
            setattr(g, k, getattr(f, k))
        g.friction = [self.lining, 0.005, 0.0001]
        for x, on in ((g, sleeve), (f, ~sleeve)):
            x.elem = self.elements[on].ravel().tolist()
            x.texcoord = np.asarray(uv[on], np.float32).ravel().tolist()
            x.elemtexcoord = np.arange(3 * int(on.sum())).tolist()

    def wind_in(self, side, k):
        """The ``k``-th piece of the hoop from its lower end is drawn along its own arc into the box on the stem, as the tape of a tape measure (card #442). How the steel slides on the cloth meanwhile is not simulated."""
        m = self.sim.model
        for rod in ('front', 'rear'):
            g = m.geom(self.n('%s%d_%s' % (rod, PIECES - 1 - k, side))).id
            m.geom_contype[g], m.geom_conaffinity[g], m.geom_rgba[g, 3] = 0, 0, 0.0

    def add_tool(self, spec, body, s, bits):
        """Hoop, stem, motor and clamp on ``body``, whose frame is the tool's."""
        body.gravcomp = 1.0                                   # the robot knows the weight in its hand
        look = dict(contype=bits[0], conaffinity=bits[1], rgba=[0.15, 0.15, 0.17, 1.0])
        r = self.r + OUT
        capsule, box = mujoco.mjtGeom.mjGEOM_CAPSULE, mujoco.mjtGeom.mjGEOM_BOX
        body.add_geom(name=self.n('stem_' + s), type=capsule, fromto=[r, 0, 0, r + STEM, 0, 0], size=[0.006, 0, 0], mass=STEM_KG, **look)
        body.add_geom(name=self.n('motor_' + s), type=box, pos=[0.02, 0, UP[s] * (r + 0.024)], size=[0.012, 0.017, 0.014], mass=MOTOR_KG, **look)
        a = np.linspace(-2 * np.pi * OVER / pattern.AROUND, np.pi + 2 * np.pi * UNDER / pattern.AROUND, PIECES + 1)
        P = np.array([r * np.sin(a), 0 * a, UP[s] * r * np.cos(a)]).T
        cloth_feels = dict(look, contype=bits[0] | CLOTH_CONTACT_BIT)
        for side, y in (('front', GAP), ('rear', -GAP)):
            rod = body.add_body(name=self.n('rod_%s_%s' % (side, s)), pos=[0, y, 0], gravcomp=1.0)
            for k in range(PIECES):
                rod.add_geom(name=self.n('%s%d_%s' % (side, k, s)), type=capsule, fromto=[*P[k], *P[k + 1]], size=[ROD, 0, 0], mass=HOOP_KG / PIECES / 2, **cloth_feels)
        clamp = body.add_body(name=self.n('clamp_' + s), pos=[0, 0, UP[s] * self.r], gravcomp=1.0)
        j = clamp.add_joint(name=self.n('swing_' + s), type=mujoco.mjtJoint.mjJNT_HINGE, axis=[0, 0, 1.0], limited=mujoco.mjtLimited.mjLIMITED_TRUE, range=[-1.6, 1.9])
        joints = [j]
        if self.TILTS:
            joints.append(clamp.add_joint(name=self.n('tilt_' + s), type=mujoco.mjtJoint.mjJNT_HINGE, axis=[UP[s], 0, 0], limited=mujoco.mjtLimited.mjLIMITED_TRUE, range=[-0.3, 0.8]))
        for x in joints:
            x.armature = 2e-3
        for k in (-1, 1):                                     # two flat fingers side by side pinch the ridge of the seam from outside: they lie above the cloth and can leave upwards
            clamp.add_geom(name=self.n('finger%d_%s' % (k > 0, s)), type=box, pos=[0.007 * k, 0.5 * self.long + 0.01, 0.014 * UP[s]], size=[0.004, 0.5 * self.long - 0.005, 0.008], mass=CLAMP_KG / 2, **look)
        for x in joints:
            u = spec.add_actuator(name=x.name, target=x.name, trntype=mujoco.mjtTrn.mjTRN_JOINT)
            u.set_to_position(kp=SWING_KP, kv=SWING_KV)
            u.forcelimited, u.forcerange = mujoco.mjtLimited.mjLIMITED_TRUE, [-SWING_NM, SWING_NM]

    def add_hands(self, spec, bits=(1, 1)):
        """Ideal hands: each tool is drawn by a hand that gives a little."""
        for s in SIDES:
            at = [UP[s] * 0.5, 0, 6.0]
            hand = spec.worldbody.add_body(name=self.n('hand_' + s), mocap=True, pos=at)
            body = spec.worldbody.add_body(name=self.n('hoop_' + s), pos=at)
            body.add_freejoint(name=self.n('free_' + s))
            w = spec.add_equality(name=self.n('weld_' + s), type=mujoco.mjtEq.mjEQ_WELD, objtype=mujoco.mjtObj.mjOBJ_BODY, name1=hand.name, name2=body.name)
            w.data = np.array([0.0] * 10 + [1.0, 0.0])
            w.solref = [0.02, 1.0]
            self.add_tool(spec, body, s, bits)

    def add_neck(self, spec, neck_body):
        """The band round the neck that the closed lock is, as in card #407: open until ``close_neck``."""
        t = spec.add_tendon(name=self.n('neck'), width=0.004, group=4, rgba=[0.2, 0.3, 0.5, 0], limited=1, range=[0, 9.0], solref_limit=list(Sleeve.EDGE_SOLREF), solimp_limit=list(Sleeve.EDGE_SOLIMP))
        neck = spec.body(neck_body)
        shape = next(g for g in neck.geoms if g.type == mujoco.mjtGeom.mjGEOM_CAPSULE)
        w = neck.add_geom(name=self.n('round_neck'), type=mujoco.mjtGeom.mjGEOM_CYLINDER, size=[shape.size[0] + 0.004, shape.size[1] + 0.05, 0], group=4, contype=0, conaffinity=0, mass=0, rgba=[0, 0, 0, 0])
        w.pos, w.quat = shape.pos, shape.quat
        neck.add_site(name=self.n('behind_neck'), pos=list(np.array(shape.pos) + [0, shape.size[0] + 0.05, 0]), group=4)
        t.wrap_site(self.n('s%d' % self.corner('left')))
        t.wrap_geom(self.n('round_neck'), self.n('behind_neck'))
        t.wrap_site(self.n('s%d' % self.corner('right')))

    # ---------------------------------------------------------------- state
    def bind(self, sim):
        self.sim, m = sim, sim.model
        ident = lambda t, n: mujoco.mj_name2id(m, t, self.n(n))                                          # noqa: E731
        obj = mujoco.mjtObj
        self.flex_id = ident(obj.mjOBJ_FLEX, 'cloth')
        n = len(self.vertices)
        j = np.array([[ident(obj.mjOBJ_JOINT, 'v%d%s' % (k, c)) for c in 'xyz'] for k in range(n)])
        self.qadr, self.dofadr = m.jnt_qposadr[j], m.jnt_dofadr[j]
        self.vbody = np.array([ident(obj.mjOBJ_BODY, 'v%d' % k) for k in range(n)])
        self.raiser = {}
        self.hoop, self.clamp, self.swing, self.motor, self.rods, self.geoms, self.hold = {}, {}, {}, {}, {}, {}, {}
        for s in SIDES:
            self.hoop[s], self.clamp[s] = ident(obj.mjOBJ_BODY, 'hoop_' + s), ident(obj.mjOBJ_BODY, 'clamp_' + s)
            self.swing[s] = int(m.jnt_qposadr[ident(obj.mjOBJ_JOINT, 'swing_' + s)])
            self.motor[s], self.raiser[s] = ident(obj.mjOBJ_ACTUATOR, 'swing_' + s), ident(obj.mjOBJ_ACTUATOR, 'tilt_' + s) if self.TILTS else -1
            self.rods[s] = [ident(obj.mjOBJ_BODY, 'rod_%s_%s' % (k, s)) for k in ('front', 'rear')]
            mine = {self.hoop[s], self.clamp[s], *self.rods[s]}
            self.geoms[s] = [g for g in range(m.ngeom) if int(m.geom_bodyid[g]) in mine and m.geom(g).name.startswith(self.prefix)]
            self.hold[s] = {k: ident(obj.mjOBJ_EQUALITY, 'hold_%s_%d' % (s, k)) for k in (*self.on_hoop[s], *self.on_clamp[s], *self.on_hook[s])}
            for k, p in (*self.on_hoop[s].items(), *self.on_hook[s].items()):
                m.eq_data[self.hold[s][k], :6] = [0, 0, 0, *p]
            for k, x in self.on_clamp[s].items():
                m.eq_data[self.hold[s][k], :6] = [0, 0, 0, 0, x, 0]
        self.grips = {s: list(self.hold[s].values()) for s in SIDES}
        hand = ident(obj.mjOBJ_BODY, 'hand_left')
        self.mocap = {s: int(m.body_mocapid[ident(obj.mjOBJ_BODY, 'hand_' + s)]) for s in SIDES} if hand >= 0 else None
        self.free = {s: int(m.jnt_qposadr[ident(obj.mjOBJ_JOINT, 'free_' + s)]) for s in SIDES} if hand >= 0 else None
        self.neck = ident(obj.mjOBJ_TENDON, 'neck')
        a = int(m.flex_vertadr[self.flex_id])
        self.slice = slice(a, a + n)

    def place(self, positions):
        self.sim.data.qpos[self.qadr] = positions - (self.vertices + FAR)
        self.sim.data.qvel[self.dofadr] = 0

    def put_hand(self, s, p, R, jump=False):
        d = self.sim.data
        d.mocap_pos[self.mocap[s]], d.mocap_quat[self.mocap[s]] = p, quat(R)
        if jump:
            d.qpos[self.free[s]:self.free[s] + 7] = [*p, *quat(R)]

    def pose(self, s):
        d = self.sim.data
        return d.xpos[self.hoop[s]].copy(), d.xmat[self.hoop[s]].reshape(3, 3).copy()

    def clamp_line(self, s):
        """Where the clamp begins, on top of the hoop, and which way it points."""
        d = self.sim.data
        return d.xpos[self.clamp[s]].copy(), d.xmat[self.clamp[s]].reshape(3, 3)[:, 1].copy()

    def pull(self, s):
        """What the gown pulls with on this tool (N)."""
        d = self.sim.data
        k = (d.efc_type == int(mujoco.mjtConstraint.mjCNSTR_EQUALITY)) & np.isin(d.efc_id, self.grips[s])
        return float(np.linalg.norm(d.efc_force[k].reshape(-1, 3).sum(axis=0))) if k.any() else 0.0

    def open_rods(self, s, share):
        for b, way in zip(self.rods[s], (1, -1)):
            self.sim.model.body_pos[b, 1] = way * (GAP + share * (OPEN - GAP))

    def let_go(self, side):
        """The gripper opens: the seam is free."""
        self.sim.data.eq_active[self.grips[side]] = 0
        self.weigh(self.hold[side])

    def free_hoop(self, side):
        """The hoop lets go of the next two points, from its lower end up; the clamp still holds the shoulder seam from the armhole's top to the corner. False when there is none left."""
        ring = self.data['armhole_' + side][:, 0].astype(int)
        free = [int(ring[j]) for j in (*range(pattern.AROUND // 2 + UNDER, 0, -1), *range(-OVER, 0)) if self.sim.data.eq_active[self.hold[side][int(ring[j])]]][:2]
        self.sim.data.eq_active[[self.hold[side][k] for k in free]] = 0
        self.weigh(free)
        return bool(free)

    def weigh(self, points):
        """Points that nothing holds any more weigh what cloth weighs."""
        m = self.sim.model
        for k in points:
            w = float(self.mass[k])
            m.body_mass[self.vbody[k]], m.body_invweight0[self.vbody[k], 0], m.dof_invweight0[self.dofadr[k]] = w, 1 / w, 1 / w

    def without_hoop(self):
        """For comparison: only the clamp and the armhole's top are held, and there is no hoop to touch anything."""
        for s in SIDES:
            free = [k for k in self.on_hoop[s] if k != int(self.data['armhole_' + s][0, 0])]
            self.sim.data.eq_active[[self.hold[s][k] for k in free]] = 0
            self.weigh(free)
            for g in self.geoms[s]:
                if int(self.sim.model.geom_bodyid[g]) in self.rods[s]:
                    self.sim.model.geom_contype[g] = self.sim.model.geom_conaffinity[g] = 0


FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'open_%s_%g.npy')
APART = 0.50                                                 # m between the two hoops' middles in the stored state


def frame_of(s, look, lateral=None):
    """The tool's axes (columns): y = ``look``, x across it, away from the person's middle."""
    y = look / np.linalg.norm(look)
    x = np.array([UP[s], 0, 0]) if lateral is None else np.asarray(lateral, float)
    x = x - (x @ y) * y
    x = x / np.linalg.norm(x)
    return np.array([x, y, np.cross(x, y)]).T


def unfold(gown, seconds=4.0, step=0.01, hang=2.0, report=None):
    """The gown, sewn flat, is hung on the two opened tools: a simulation of its own, without a person. While that is done somebody draws both sleeves straight, then the gown hangs
    freely for ``hang`` s. Returns the points' places with the middle between the hoops at the origin."""
    spec = mujoco.MjSpec()
    spec.option.timestep = step
    gown.add_hands(spec)
    gown.add_cloth(spec)
    m = spec.compile()
    from types import SimpleNamespace
    gown.bind(SimpleNamespace(model=m, data=mujoco.MjData(m)))
    d = gown.sim.data
    m.geom_contype[:] = m.geom_conaffinity[:] = 0
    mid = np.array([0, 0, 3.0])
    gown.place(gown.vertices + mid + [0, 0, 0.17])
    for s in SIDES:
        gown.put_hand(s, mid + [UP[s] * APART / 2, 0, 0], frame_of(s, np.array([0, 1.0, 0])), jump=True)
    mujoco.mj_forward(m, d)
    first = {}
    for s in SIDES:                                          # each held point goes from where it is to its place on the tool
        for k, q in gown.hold[s].items():
            b = m.eq_obj2id[q]
            first[q] = (d.xmat[b].reshape(3, 3).T @ (gown.sim.data.xpos[gown.vbody[k]] - d.xpos[b]), m.eq_data[q, 3:6].copy())
    n, straight = round(seconds / step), {}
    for s in SIDES:                                          # where the sleeve's points are when it stands open behind the hoop
        p, R = gown.pose(s)
        ring = gown.data['armhole_' + s][:, 0].astype(int)
        for r in range(1, pattern.RINGS):
            a, rad = 2 * np.pi * np.arange(pattern.AROUND) / pattern.AROUND, gown.r + (gown.cuff - gown.r) * r / (pattern.RINGS - 1)
            for j in range(pattern.AROUND):
                straight[gown.data['sleeve_' + s][r, j]] = p + R @ [rad * np.sin(a[j]), -r / (pattern.RINGS - 1) * pattern.LENGTH, UP[s] * rad * np.cos(a[j])]
        for j in range(pattern.AROUND // 2 + UNDER + 1, pattern.AROUND - OVER):      # and the armhole's front part, which no tool holds
            straight[ring[j]] = p + R @ [gown.r * np.sin(a[j]), 0, UP[s] * gown.r * np.cos(a[j])]
    ks, target = np.array(list(straight)), np.array(list(straight.values()))
    for i in range(n + round(hang / step)):
        x = min(1.0, 2.0 * i / n)
        pull = float(np.clip(2 * i / n, 0, 1)) * (i < n)
        d.xfrc_applied[gown.vbody[ks], :3] = pull * (2.0 * (target - d.xpos[gown.vbody[ks]]) + [0, 0, 9.81 * gown.mass.mean()])
        for q, (a, b) in first.items():
            m.eq_data[q, 3:6] = a + (b - a) * x
        d.qvel[:] *= 1 - 3 * step
        mujoco.mj_step(m, d)
        if report and i % report == 0:
            print(i, float(np.abs(d.qvel).max()), d.solver_niter[0], flush=True)
    return d.flexvert_xpos[gown.slice].copy() - mid


def opened(gown):
    """The stored state of ``unfold``, made when it is not there."""
    f = FILE % (gown.fabric.replace(' ', '_'), gown.wide)
    if gown.front != gown.wide or gown.back != gown.wide:
        f = f[:-4] + '_%g' % gown.front + ('_%g' % gown.back if gown.back != gown.wide else '') + '.npy'
    if gown.cuff != gown.wide * pattern.CUFF:
        f = f[:-4] + '_cuff%g.npy' % gown.cuff
    if not os.path.exists(f):
        np.save(f, unfold(type(gown)(gown.fabric, gown.wide, gown.front, gown.back, cuff=gown.cuff)).astype(np.float32))
    return np.load(f).astype(float)
