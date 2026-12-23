"""The washing gripper: two hooked fingers, each with a strip of washcloth, that hug a limb (card #362).

Frame of the palm: z along the limb, y from the palm to the limb, x to the side. The left finger's strip starts on the RIGHT of the palm, runs round the limb's left side
and ends at the left finger's tip; the right one is its mirror image, a little further along the limb. So when the fingers close behind the limb the two strips cross in
front and behind, and together they touch the limb all the way round. Each finger has one hinge and one small motor; the motor's torque sets how tight the strip is.

One gripper fits limbs from 3.0 to 4.4 cm radius; like the cuffs for blood pressure it comes in sizes (``size`` scales it, the strips' width stays).
"""
import math

import mujoco
import numpy as np

SIZES = (0.7, 0.8, 0.9, 1.0, 1.1, 1.25, 1.4, 1.55)
FITS = 0.0435                                                          # m, the thickest limb (radius) for size 1
WIDE = 0.030                                                           # width of a strip of washcloth, m; for thick arms (sizes above 1) 2.4 cm, as the force limit is on the whole arm
NW = 4                                                                 # its points across; along: one every 8 mm or so
KILO = 0.6                                                             # kg per square metre: a wet terry washcloth (assumed)
SKIN = 0.002                                                           # half the cloth's thickness in the simulation
MU = 0.4                                                               # friction of the wet cloth on skin (assumed)
OFFSET = 0.0185                                                        # the strips' middles are this far up and down the limb
BACK = 0.05                                                            # Nm: bending stiffness of the thin springy band the cloth is sewn on; it keeps the strip from trailing
ARMATURE = 0.004                                                       # kg: inertia without weight for every point of the cloth, so that it does not press through skin
GAP = 0.008                                                            # the limb's skin is this far in front of the palm


class Shape:
    """The gripper's measures for one size; all angles are the direction from the left hinge to the tip."""
    def __init__(self, size=1.0):
        self.size, self.wide = size, WIDE if size <= 1 else 0.024
        self.hinge = np.array([-0.065, 0.040]) * size
        self.reach = 0.120 * size
        self.start = np.array([0.020 * size, 0.004])
        self.long = 0.220 * size
        self.nl = int(round(self.long / 0.0085)) + 1
        self.hook = np.array([(0, 0), (-0.012, 0.020), (-0.014, 0.060), (0.010, 0.095), (0.050, 0.108), (0.088, 0.095), (0.106, 0.056)]) * size          # the left finger, drawn closed round the thickest limb
        self.drawn = math.atan2(self.hook[-1][1], self.hook[-1][0])
        self.open, self.shut = math.radians(110), math.radians(-60)
        self.bent = 0.036 * size                                       # the band is bent beforehand for a limb of this radius
        self.rest = self.closed(self.bent)                             # and the finger is drawn closed round it: its joint's angle 0

    def tip(self, a):
        return self.hinge + self.reach * np.array([math.cos(a), math.sin(a)])

    def lever(self, a, r):
        """How much torque one newton in the strip makes at the hinge, for a limb of radius ``r``; also how far the strip still is from being taut (m, below 0: taut)."""
        r = r + SKIN
        c = np.array([0.0, r - SKIN + GAP])
        t = self.tip(a)
        p, f = t - c, self.start - c
        far, near = max(np.linalg.norm(p), r * 1.0001), max(np.linalg.norm(f), r * 1.0001)
        out = math.atan2(p[1], p[0]) + math.acos(r / far)
        ins = (math.atan2(f[1], f[0]) - math.acos(r / near)) % (2 * math.pi)
        e = c + r * np.array([math.cos(out), math.sin(out)]) - t
        n = np.linalg.norm(e)
        e = e / n if n > 1e-9 else np.zeros(2)
        rest = self.long - (math.sqrt(near ** 2 - r * r) + max(0.0, ins - out) * r + math.sqrt(far ** 2 - r * r))
        h = t - self.hinge
        return abs(h[0] * e[1] - h[1] * e[0]), rest

    def ring(self, a, r, n):
        """``n`` points along the taut strip round a limb of radius ``r``, the finger at angle ``a``: straight, round, straight."""
        c, q = np.array([0.0, r + GAP]), r + SKIN
        t = self.tip(a)
        p, f = t - c, self.start - c
        far, near = np.linalg.norm(p), np.linalg.norm(f)
        out = math.atan2(p[1], p[0]) + math.acos(q / far)
        ins = (math.atan2(f[1], f[0]) - math.acos(q / near)) % (2 * math.pi)
        fine = np.vstack([self.start, c + q * np.array([[math.cos(x), math.sin(x)] for x in np.linspace(ins, out, 200)]), t])
        s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(fine, axis=0), axis=1))])
        u = np.linspace(0, s[-1], n)
        return np.column_stack([np.interp(u, s, fine[:, 0]), np.interp(u, s, fine[:, 1])])

    def closed(self, r):
        """The finger's angle when the strip is just taut round a limb of radius ``r``."""
        for a in np.arange(self.open, self.shut, -0.01):
            if a < 1.9 and self.lever(a, r)[1] < 0:
                return a
        return self.shut


def size_for(r):
    """The smallest gripper that fits a limb of radius ``r``."""
    return next((s for s in SIZES if r <= FITS * s), SIZES[-1])


def arc(p, q, length, n, side):
    """``n`` points on a circular arc of this length from p to q (2D), bulging to ``side``."""
    p, q = np.array(p), np.array(q)
    chord = np.linalg.norm(q - p)
    if length <= chord * 1.0005:
        return p + np.linspace(0, 1, n)[:, None] * (q - p)
    lo, hi = 1e-4, math.pi * 1.9
    for _ in range(60):
        mid = (lo + hi) / 2                                            # opening angle: chord / length = sin(a/2) / (a/2)
        lo, hi = (mid, hi) if math.sin(mid / 2) / (mid / 2) > chord / length else (lo, mid)
    r, e = length / mid, (q - p) / chord
    nrm = np.array([-e[1], e[0]]) * side
    c = (p + q) / 2 - nrm * r * math.cos(mid / 2)
    a = np.linspace(-mid / 2, mid / 2, n)
    return c + r * (np.cos(a)[:, None] * nrm + np.sin(a)[:, None] * e)


def add(spec, palm, shape, at=(0.0, 0.0, 0.0), torque=1.0, prefix='hug/'):
    """Adds the fingers and strips to the body ``palm``, which is drawn at ``at``, not turned. The points of the cloth are bodies of the world (much faster than as children of the
    palm); :func:`carry` puts them where the palm is. Everything is drawn closed round a limb, which gives the bands their bent shape."""
    k = shape.size
    hit = dict(contype=2, conaffinity=1, rgba=[0.55, 0.58, 0.62, 1], friction=[0.3, 0.005, 0.0001])
    C = mujoco.mjtGeom.mjGEOM_CAPSULE
    x, y = shape.hinge
    palm.add_geom(name=prefix + 'palm', type=mujoco.mjtGeom.mjGEOM_BOX, pos=[0, -0.012, 0], size=[-x + 0.006, 0.008, 0.032], mass=0.2, **hit)
    for name, side in (('left', 1), ('right', -1)):
        z = OFFSET * side
        palm.add_geom(name='%s%s_post' % (prefix, name), type=C, fromto=[x * side, -0.010, z, x * side, y, z], size=[0.005, 0, 0], mass=0.02, **hit)
        half = side * (shape.rest - shape.drawn) / 2
        f = palm.add_body(name=prefix + name, pos=[x * side, y, z], quat=[math.cos(half), 0, 0, math.sin(half)])
        f.add_joint(name=prefix + name, type=mujoco.mjtJoint.mjJNT_HINGE, axis=[0, 0, 1], range=sorted((side * (shape.shut - shape.rest), side * (shape.open - shape.rest))), limited=mujoco.mjtLimited.mjLIMITED_TRUE,
                    damping=[0.02, 0, 0], armature=0.0005)
        pts = [np.array([a * side, b, 0.0]) for a, b in shape.hook]
        for i, (a, b) in enumerate(zip(pts, pts[1:])):
            f.add_geom(name='%s%s%d' % (prefix, name, i), type=C, fromto=[*a, *b], size=[0.004, 0, 0], mass=0.01, **hit)
        f.add_geom(name='%s%s_bar' % (prefix, name), type=C, fromto=[*(pts[-1] - [0, 0, shape.wide / 2]), *(pts[-1] + [0, 0, shape.wide / 2])], size=[0.003, 0, 0], mass=0.005, **hit)
        a = spec.add_actuator(name=prefix + name, target=prefix + name, trntype=mujoco.mjtTrn.mjTRN_JOINT)
        a.set_to_motor()
        a.ctrllimited, a.ctrlrange = mujoco.mjtLimited.mjLIMITED_TRUE, [-torque, torque]
        # the strip
        nl = shape.nl
        line = shape.ring(shape.rest, shape.bent, nl)
        line[:, 0] *= side
        names, verts = [], []
        each = KILO * shape.wide * shape.long / (NW * nl)
        for i in range(nl):
            for j in range(NW):
                w = (j / (NW - 1) - 0.5) * shape.wide
                if i == 0:
                    names.append(palm.name)
                    verts += [shape.start[0] * side, shape.start[1], z + w]
                elif i == nl - 1:
                    names.append(f.name)
                    verts += [*pts[-1][:2], w]
                else:
                    b = spec.worldbody.add_body(name='%s%s_c%d_%d' % (prefix, name, i, j), pos=[at[0] + line[i, 0], at[1] + line[i, 1], at[2] + z + w])
                    for ax in np.eye(3):
                        b.add_joint(type=mujoco.mjtJoint.mjJNT_SLIDE, axis=ax, armature=ARMATURE)
                    b.mass, b.inertia, b.explicitinertial = each, [1e-8] * 3, True
                    names.append(b.name)
                    verts += [0, 0, 0]
        e = [t for i in range(nl - 1) for j in range(NW - 1) for a in [i * NW + j] for t in (a, a + 1, a + NW + 1, a, a + NW + 1, a + NW)]
        s = spec.add_flex(name=prefix + name, dim=2, radius=SKIN, elem=e, vert=verts, nodebody=[], vertbody=names, rgba=[0.10, 0.62, 0.68, 1], contype=4, conaffinity=1, condim=3,
                          friction=[MU, 0.005, 0.0001], solref=[0.006, 1], solimp=[0.95, 0.99, 0.001, 0.5, 2])
        s.selfcollide, s.priority = mujoco.mjtFlexSelf.mjFLEXSELF_NONE, 1             # the cloth's friction counts, not the larger of two
        s.elastic2d, s.thickness, s.young, s.poisson, s.damping = 1, 1e-3, BACK * 12 / 1e-9, 0.0, 0.002
        q = spec.add_equality(name=prefix + name + '_edges', type=mujoco.mjtEq.mjEQ_FLEX, objtype=mujoco.mjtObj.mjOBJ_FLEX, name1=prefix + name)
        q.solref, q.solimp = [0.006, 1], [0.95, 0.99, 0.001, 0.5, 2]


def cloth(model, prefix='hug/'):
    """Bodies of the cloth's free points and the first of their three positions."""
    b = np.array([i for i in range(model.nbody) if model.body(i).name.startswith(prefix) and '_c' in model.body(i).name])
    return b, model.jnt_qposadr[model.body_jntadr[b]], model.jnt_dofadr[model.body_jntadr[b]]


def carry(model, data, points, at, x, R, shape, prefix='hug/'):
    """The cloth of an open gripper whose palm is at ``x``, turned by ``R``."""
    b, q, v = points
    line = arc(shape.start, shape.tip(shape.open), shape.long, shape.nl, 1)
    p = np.zeros((len(b), 3))
    for n, i in enumerate(b):
        name, ij = model.body(i).name[len(prefix):].split('_c')
        i, j = map(int, ij.split('_'))
        side = 1 if name == 'left' else -1
        p[n] = [line[i, 0] * side, line[i, 1], OFFSET * side + (j / (NW - 1) - 0.5) * shape.wide]
    p = x + p @ R.T
    for k in range(3):
        data.qpos[q + k] = p[:, k] - model.body_pos[b, k]
        data.qvel[v + k] = 0.0
