"""The sleeve of the hospital gown (Dressing, card #72), a MuJoCo flex.

Upstream (``dressing.py``) loads the whole gown (``clothing/hospitalgown_reduced.obj``, 3966
vertices, 0.16 kg) as a Bullet soft body, anchors four of its vertices to a massless sphere that
follows the end effector, and watches two triangles of vertices on the left sleeve. The port
models that sleeve alone, as a truncated cone about the size of the gown's left sleeve:

* its vertices are point masses (three slide joints each), joined by edges of fixed length (the
  flex's edge equality) and by weak spring-damper tendons across every second vertex, which stand
  in for the fabric's bending stiffness and keep the openings from falling flat;
* the *armhole* (the wide end, towards the elbow at the start) is held at its top by a mocap body:
  upstream's sphere, which moves with the end effector (``Sleeve.HOLD_OFFSET`` from it) and keeps
  the world's orientation.
  The *cuff* (the narrow end) trails behind. The three held vertices are tied to that body, not
  part of it (``Sleeve.HOLD_MASS``): a grip that gives, so cloth caught against the person pulls
  it off the anchor instead of pressing with the force of an immovable body;
* two triangles of vertices on the middle ring say where the sleeve is on the arm
  (:func:`envs.util.sleeve_on_arm`), as upstream's two triangles do;
* it collides with the person and the wheelchair, not with the robot or itself.

The geometry is generated here, not in ``envs/assets``: it is a few numbers, and the tests read
them. A flex is not a geom, so contacts are read with :meth:`core.sim.Simulator.flex_contacts`.
"""
import os
from typing import Iterable, Optional

import numpy as np
import mujoco

from .agent import Agent

CLOTH_CONTACT_BIT = 4      # the flex collides with geoms that carry this contype bit (2: robot self-collision)


def tube_mesh(n_around: int, n_along: int, length: float, base_radius: float, cuff_radius: float):
    """Vertices and triangles of a truncated cone along -y: ring 0 (the armhole, radius
    ``base_radius``) at y = 0, ring ``n_along - 1`` (the cuff) at y = -``length``. Vertex
    ``i * n_around + j`` is the j-th of ring i, counted from the top (+z); odd rings are turned
    by half a step, so the triangles are near equilateral."""
    vertices = []
    for i in range(n_along):
        s = i / (n_along - 1)
        radius = base_radius + (cuff_radius - base_radius) * s
        for j in range(n_around):
            a = 2 * np.pi * (j + 0.5 * (i % 2)) / n_around
            vertices.append([radius * np.sin(a), -s * length, radius * np.cos(a)])
    triangles = []
    for i in range(n_along - 1):
        for j in range(n_around):
            a, b = i * n_around + j, i * n_around + (j + 1) % n_around
            c, d = a + n_around, b + n_around
            triangles += [[a, b, c], [b, d, c]] if i % 2 == 0 else [[a, b, d], [a, d, c]]
    return np.array(vertices), np.array(triangles)


def straight_tube_mesh(n_around: int, n_along: int, length: float, base_radius: float, cuff_radius: float):
    """The same cone with its edges along the threads (card #408): no ring is turned, so one thread runs around and the
    other along the sleeve, and each square between them has one diagonal, the direction changing from square to square."""
    s = np.repeat(np.arange(n_along) / (n_along - 1), n_around)
    a = np.tile(2 * np.pi * np.arange(n_around) / n_around, n_along)
    radius = base_radius + (cuff_radius - base_radius) * s
    triangles = []
    for i in range(n_along - 1):
        for j in range(n_around):
            a0, b0 = i * n_around + j, i * n_around + (j + 1) % n_around
            c0, d0 = a0 + n_around, b0 + n_around
            triangles += [[a0, b0, c0], [b0, d0, c0]] if (i + j) % 2 == 0 else [[a0, b0, d0], [a0, d0, c0]]
    return np.array([radius * np.sin(a), -s * length, radius * np.cos(a)]).T, np.array(triangles)


def sleeve_setting():
    """``ASSISTIVE_SLEEVE`` (card #408): '' the usual sleeve; 'cotton' a measured fabric of ``woven.py``; more, with commas between: 'fine=2' twice as many
    vertices each way, 'hoop=90' held open by a bow that
    reaches 90 degrees to both sides of the top, 'side' the bow comes from the side, 'holder=wrist' (or swivel, motor, hand) the bow is a body that a robot holds (``holder.py``, card #420), 'friction=0.6' on the person, 'discrete' the usual sleeve with the measured one's integrator and motors."""
    name, *more = os.environ.get('ASSISTIVE_SLEEVE', 'usual').split(',')
    return ('' if name in ('', 'usual') else name), dict((m.split('=') + ['1'])[:2] for m in more)


class Sleeve(Agent):
    prefix = 'cloth/'
    NAME = 'sleeve'

    N_AROUND, N_ALONG = 12, 9
    # m: the gown's left sleeve at upstream's scale is about 0.22 long, 0.07 in radius over its narrow
    # part and 0.11 to 0.13 where it opens into the shoulder
    LENGTH, BASE_RADIUS, CUFF_RADIUS = 0.22, 0.11, 0.075
    # kg/m^2: upstream's gown, 0.16 kg over its mesh's 1.099 m^2 at upstream's scale 1.4
    AREA_DENSITY = 0.16 / 1.099
    RADIUS = 0.005                     # half the collision thickness of the fabric (m)
    FRICTION = 0.39                    # upstream clothParams kDF
    SOLREF = (0.02, 1.0)               # contacts: the fastest a 0.01 s step allows
    EDGE_SOLREF = (0.02, 1.0)
    # impedance of the edge constraints: with MuJoCo's default 0.9 they stretch more, at 0.995 the
    # sleeve presses much harder on the person; success counts differ by about their noise (migration
    # doc, section 12)
    EDGE_SOLIMP = (0.98, 0.99, 0.001, 0.5, 2.0)
    BEND_STIFFNESS, BEND_DAMPING = 0.5, 0.004     # N/m, N s/m of each bending tendon
    RGBA = (139 / 256.0, 195 / 256.0, 74 / 256.0, 0.8)             # upstream's gown colour
    HELD = (11, 0, 1)                  # armhole vertices in the gripper: the top and its two neighbours
    # Where they are held, from the gripper's end effector (world axes, m). Upstream's gown is anchored at
    # the end effector, and its sleeve is centred 0.076 m towards the hand's end (40 resets): hence y.
    # z is a design choice: upstream's force rule ignores contacts above the end effector less 5 cm, and
    # held at the end effector's height the sleeve's contacts with the arm were above that. 0.065 m is the
    # depth of upstream's highest sleeve point; the port's sleeve centre ends about 5 cm below upstream's.
    HOLD_OFFSET = (0.0, -0.075, -0.065)
    # The held vertices are points of their own (this mass, kg), each tied to the anchor by a connect
    # constraint: held back against the person, one gives way, with about 1.3 N per mm by MuJoCo's
    # formula, not measured (it scales a constraint's stiffness with the mass it moves). Upstream's
    # anchor is rigid; None gives that (the vertices are then part of the anchor body). A contact
    # beside such an immovable vertex has no give either, and random actions then put much larger
    # cloth forces on the person (migration doc, section 12).
    HOLD_MASS = 0.005
    MIDDLE = 0                         # the point of the armhole that the gripper has: the top
    RING = 4                           # the ring of the two triangles
    TRIANGLES = ((0, 4, 8), (2, 6, 10))
    REFERENCE = (0.0, 0.0, 3.0)        # where the compiled model has it, clear of everything; reset moves it

    def __init__(self):
        self.fabric, self.more = sleeve_setting()
        wide = float(self.more.get('wide', 1))                # 'wide=1.2': so many times as wide, all along (card #421)
        self.BASE_RADIUS, self.CUFF_RADIUS = wide * type(self).BASE_RADIUS, wide * type(self).CUFF_RADIUS
        self.FRICTION = float(self.more.get('friction', type(self).FRICTION))
        self.NEAR = 1                        # neighbours on each side that a hand holds with a point of the edge
        if self.fabric:                      # another cloth, on a mesh along its threads
            from .woven import FABRICS
            n = int(self.more.get('fine', 1))
            self.NEAR = 2 * n
            self.AREA_DENSITY = FABRICS[self.fabric]['weight'] * type(self).AREA_DENSITY / Sleeve.AREA_DENSITY
            self.HELD = tuple(k % (24 * n) for k in range(-self.NEAR, self.NEAR + 1))      # the same 11 cm of the edge
            if 'hoop' in self.more:                                           # held open by a bow in the gripper, this many degrees to both sides of the top
                k = round(float(self.more['hoop']) / 360 * 24 * n)
                self.MIDDLE = 6 * n if 'side' in self.more else 0             # its middle at the side away from the person, or at the top
                if self.MIDDLE:
                    self.HOLD_OFFSET = (-0.08, 0.0, 0.0)                      # on a stem of 8 cm, so that the gripper stays clear of the arm
                first = round(float(self.more.get('front', self.more['hoop'])) / 360 * 24 * n)      # 'front=60': shorter at the end that comes to the chest (card #420)
                self.HELD = tuple(j % (24 * n) for j in range(self.MIDDLE - first, self.MIDDLE + k + 1))
            self.HOLD_MASS = 3 * type(self).HOLD_MASS / (4 * n + 1)
            self.N_AROUND, self.N_ALONG, self.RING = 24 * n, 8 * n + 1, 4 * n      # squares of about 2.5 cm
            self.TRIANGLES = tuple(tuple(2 * n * j for j in t) for t in type(self).TRIANGLES)
        self.vertices, self.elements = (straight_tube_mesh if self.fabric else tube_mesh)(
            self.N_AROUND, self.N_ALONG, self.LENGTH, self.BASE_RADIUS, self.CUFF_RADIUS)
        self.held = tuple(self.HELD)          # ring 0: vertex index = index around
        self.free = np.array([k for k in range(len(self.vertices)) if k not in self.held])
        self.holder = None
        if 'holder' in self.more:                                              # a holder that is a body (card #420)
            from .holder import Holder
            self.holder = Holder(self, self.more['holder'])
        self.triangle_vertices = tuple(np.array([self.RING * self.N_AROUND + j for j in t]) for t in self.TRIANGLES)

    # ------------------------------------------------------------------ model
    @property
    def top(self) -> np.ndarray:
        """The point of the sleeve (its own frame) that goes to the end effector: the armhole's top, or its side with a bow held from there."""
        return self.vertices[self.MIDDLE]

    def area(self) -> float:
        tri = self.vertices[self.elements]
        return float(0.5 * np.linalg.norm(np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]), axis=1).sum())

    @property
    def mass(self) -> float:
        return self.AREA_DENSITY * self.area()

    def bending_pairs(self):
        """Vertex pairs with a bending tendon: two apart around a ring, two rings apart along."""
        n, rings = self.N_AROUND, self.N_ALONG
        pairs = []
        for i in range(rings):
            for j in range(n):
                pairs.append((i * n + j, i * n + (j + 2) % n))
                if i + 2 < rings:
                    pairs.append((i * n + j, (i + 2) * n + j))
        return pairs

    def add_to_scene(self, spec: mujoco.MjSpec, colliding_bodies: Iterable[str]):
        """Add the vertices, the anchor, the flex and its constraints; give the geoms of
        ``colliding_bodies`` the bit the flex collides with (geom-geom contacts do not change)."""
        world = spec.worldbody
        positions = self.vertices - self.top + self.REFERENCE
        anchor = world.add_body(name=self.n('anchor'), mocap=True, pos=list(self.REFERENCE))
        if self.holder:                                                        # the edge is tied to it, and the anchor only shows where it is
            self.holder.add_to_scene(spec)
        tied_to = self.n('holder') if self.holder else anchor.name
        names = []
        vertex_mass = self.mass / len(positions)
        for k, pos in enumerate(positions):
            if k in self.held and self.HOLD_MASS is None:
                names.append(anchor.name)
                continue
            body = world.add_body(name=self.n('v%d' % k), pos=list(pos))
            body.explicitinertial = True
            body.mass = self.HOLD_MASS if k in self.held else vertex_mass
            body.inertia = [1e-8] * 3
            for axis, letter in zip(np.eye(3), 'xyz'):
                body.add_joint(name=self.n('v%d%s' % (k, letter)), type=mujoco.mjtJoint.mjJNT_SLIDE, axis=list(axis))
            names.append(body.name)

        flex = spec.add_flex(name=self.n(self.NAME), dim=2, radius=self.RADIUS, vertbody=names,
                             elem=self.elements.ravel().tolist())
        offsets = np.zeros_like(positions)          # of each vertex in its body: only pinned ones have one
        for k in self.held:
            if self.HOLD_MASS is None:
                offsets[k] = positions[k] - self.REFERENCE
            else:
                hold = spec.add_equality(name=self.n('hold%d' % k), type=mujoco.mjtEq.mjEQ_CONNECT,
                                         objtype=mujoco.mjtObj.mjOBJ_BODY, name1=names[k], name2=tied_to)
                hold.solref = list(self.EDGE_SOLREF)
                hold.solimp = list(self.EDGE_SOLIMP)
                if self.fabric:              # tied at the point itself: the default place, 1 m beside it, moves the point when the anchor turns
                    hold.data = np.zeros(len(hold.data))
        flex.vert = offsets.ravel().tolist()
        flex.selfcollide = int(mujoco.mjtFlexSelf.mjFLEXSELF_NONE)
        flex.contype, flex.conaffinity = 0, CLOTH_CONTACT_BIT
        flex.priority = 1                            # the contact takes the fabric's values
        flex.condim = 3
        flex.friction = [self.FRICTION, 0.005, 0.0001]
        flex.solref = list(self.SOLREF)
        flex.rgba = list(self.RGBA)

        if self.fabric or 'discrete' in self.more:
            spec.option.integrator = mujoco.mjtIntegrator.mjINT_DISCRETE
        if self.fabric:
            from .woven import FABRICS, sheet
            f, n, wide = dict(FABRICS[self.fabric]), self.N_AROUND, np.pi * (self.BASE_RADIUS + self.CUFF_RADIUS)
            f['bend'] *= self.BEND_STIFFNESS / Sleeve.BEND_STIFFNESS      # the kind of sleeve that is stiffer against bending stays so
            around, along = np.meshgrid(np.arange(n + 1) / n * wide, np.arange(self.N_ALONG) / (self.N_ALONG - 1) * self.LENGTH)
            sheet(flex, f, np.array([around.ravel(), along.ravel()]).T)
            ring, j = np.divmod(self.elements, n)                        # where the sleeve closes, the first thread's place is also the last one's
            j = np.where((j == 0) & (j.max(axis=1, keepdims=True) == n - 1), n, j)
            flex.elemtexcoord = (ring * (n + 1) + j).ravel().tolist()
            spec.memory = max(spec.memory, 2 ** 28)
            return self._collide(spec, colliding_bodies)

        edges = spec.add_equality(name=self.n('edges'), type=mujoco.mjtEq.mjEQ_FLEX, objtype=mujoco.mjtObj.mjOBJ_FLEX,
                                  name1=flex.name)
        edges.solref = list(self.EDGE_SOLREF)
        edges.solimp = list(self.EDGE_SOLIMP)

        sites = {}

        def site(k):
            if k not in sites:
                body = spec.body(names[k])
                sites[k] = body.add_site(name=self.n('s%d' % k), pos=list(offsets[k]), group=4).name
            return sites[k]

        for q, (a, b) in enumerate(self.bending_pairs()):
            rest = float(np.linalg.norm(positions[a] - positions[b]))
            tendon = spec.add_tendon(name=self.n('bend%d' % q), stiffness=[self.BEND_STIFFNESS, 0, 0],
                                     damping=[self.BEND_DAMPING, 0, 0], springlength=[rest, rest], group=4)
            tendon.wrap_site(site(a))
            tendon.wrap_site(site(b))

        self._collide(spec, colliding_bodies)

    @staticmethod
    def _collide(spec, colliding_bodies):
        colliding = set(colliding_bodies)
        for body in spec.bodies:
            if body.name in colliding:
                for geom in body.geoms:
                    if geom.contype or geom.conaffinity:
                        geom.contype |= CLOTH_CONTACT_BIT

    # ------------------------------------------------------------------ state
    def bind(self, sim):
        super().bind(sim)
        m = sim.model
        self.flex_id = self.name2id(mujoco.mjtObj.mjOBJ_FLEX, self.NAME)
        self.anchor_body = self.name2id(mujoco.mjtObj.mjOBJ_BODY, 'anchor')
        self.anchor_mocap = int(m.body_mocapid[self.anchor_body])
        # the vertices with joints of their own: all but pinned ones
        self.moving = self.free if self.HOLD_MASS is None else np.arange(len(self.vertices))
        self.bodies = np.array([self.name2id(mujoco.mjtObj.mjOBJ_BODY, 'v%d' % k) for k in self.moving])
        joints = np.array([[self.name2id(mujoco.mjtObj.mjOBJ_JOINT, 'v%d%s' % (k, c)) for c in 'xyz'] for k in self.moving])
        self.qadr, self.dofadr = m.jnt_qposadr[joints], m.jnt_dofadr[joints]
        adr, num = int(m.flex_vertadr[self.flex_id]), int(m.flex_vertnum[self.flex_id])
        self.vertex_slice = slice(adr, adr + num)
        if self.holder:
            self.holder.bind(sim)

    def place(self, gripper: np.ndarray):
        """Put the undeformed sleeve at rest with the top of its armhole at :attr:`HOLD_OFFSET`
        from ``gripper``, the end effector's position."""
        d = self.sim.data
        held_point = gripper + np.array(self.HOLD_OFFSET)
        positions = self.vertices - self.top + held_point
        if self.holder:
            self.holder.start()
            at, R = self.holder.pose()
            positions = at + (self.vertices - self.top + self.HOLD_OFFSET) @ R.T
            self.move_anchor(gripper)
        else:
            d.mocap_pos[self.anchor_mocap] = held_point
        d.qpos[self.qadr] = positions[self.moving] - (self.vertices[self.moving] - self.top + self.REFERENCE)
        d.qvel[self.dofadr] = 0.0

    def move_anchor(self, gripper: np.ndarray):
        """Take the anchor to its place by a gripper whose end effector is at ``gripper``."""
        if self.holder:
            at, R = self.holder.pose()
            self.sim.data.mocap_pos[self.anchor_mocap] = at + R @ np.array(self.HOLD_OFFSET)
            mujoco.mju_mat2Quat(self.sim.data.mocap_quat[self.anchor_mocap], R.ravel())
            return
        self.sim.data.mocap_pos[self.anchor_mocap] = gripper + np.array(self.HOLD_OFFSET)

    def set_gravity_scale(self, scale: float):
        """The fraction of gravity the fabric feels (upstream lets the cloth settle under half)."""
        self.sim.model.body_gravcomp[self.bodies] = 1.0 - scale

    def positions(self) -> np.ndarray:
        """All vertices, in world coordinates (the state's last ``forward`` or kinematics)."""
        return self.sim.data.flexvert_xpos[self.vertex_slice].copy()

    def triangle_points(self):
        p = self.sim.data.flexvert_xpos[self.vertex_slice]
        return p[self.triangle_vertices[0]].copy(), p[self.triangle_vertices[1]].copy()

    def contacts(self, geoms: Optional[Iterable[int]]):
        """(geom, point, force on the geom, distance) of the sleeve's contacts with ``geoms``."""
        return list(self.sim.flex_contacts(self.flex_id, geoms))
