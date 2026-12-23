"""The washing gripper: two hooked fingers, each with a watchband of washcloth, that hug a limb (card #362).

Frame of the palm: z along the limb, y from the palm to the limb, x to the side. The left finger's band starts on the RIGHT of the palm, runs round the limb's left side
and ends at the left finger's tip; the right one is its mirror image, a little further along the limb. So when the fingers close behind the limb the two bands cross in
front and behind, and together they touch the limb all the way round. Each finger has one hinge and one small motor; the motor's torque sets how tight the band is.

A band is made like the metal band of a watch: short stiff plates joined by pins, in a sleeve of washcloth. It bends round the limb but not sideways along it, so it does not
trail behind when it is drawn along the skin. (Plain strips of cloth were tried first: they trailed up to 25 mm, tightened and let go again two or three times a second, and
the force went up and down with that.)

One gripper fits limbs from 3.0 to 4.4 cm radius; like the cuffs for blood pressure it comes in sizes (``size`` scales it, the bands' width stays).
"""
import math

import mujoco
import numpy as np

SIZES = (0.7, 0.8, 0.9, 1.0, 1.1, 1.25, 1.4, 1.55)
FITS = 0.0435                                                          # m, the thickest limb (radius) for size 1
WIDE = 0.030                                                           # width of a band, m; for thick arms (sizes above 1) 2.4 cm, as the force limit is on the whole arm
PITCH = 0.011                                                          # length of a plate, m
NW = 3                                                                 # points of the cloth across a plate
SKIN = 0.0035                                                          # half the thickness of the band with its cloth, m
MU = 0.4                                                               # friction of the wet cloth on skin (assumed)
OFFSET = 0.0185                                                        # the bands' middles are this far up and down the limb
PLATE = 0.0012                                                         # kg, a plate of 2 mm plastic with its wet cloth
SPRING = 0.002                                                         # Nm/rad at every pin, towards the shape round a thin limb, so that the open band does not dangle
PIN = 2e-4                                                             # Nm s/rad, damping at every pin
SOFT = 0.025                                                           # s, time constant of the contact between cloth and skin
ARM = 0.0075                                                           # m, the hooks of the fingers are this far from the middle, so the bands are the outermost part up and down the limb
GAP = 0.008                                                            # the limb's skin is this far in front of the palm


class Shape:
    """The gripper's measures for one size; all angles are the direction from the left hinge to the tip."""
    def __init__(self, size=1.0):
        self.size, self.wide = size, WIDE if size <= 1 else 0.024
        self.hinge = np.array([-0.065, 0.040]) * size
        self.reach = 0.120 * size
        self.start = np.array([0.020 * size, 0.004])
        self.long = 0.220 * size
        self.nl = int(round(self.long / PITCH)) + 1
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


def add(spec, palm, shape, torque=1.0, prefix='hug/'):
    """Adds the fingers and bands to the body ``palm``. Everything is drawn closed round a limb of radius ``shape.bent``: there every joint is at 0."""
    hit = dict(contype=2, conaffinity=1, rgba=[0.55, 0.58, 0.62, 1], friction=[0.3, 0.005, 0.0001])
    C, limited = mujoco.mjtGeom.mjGEOM_CAPSULE, mujoco.mjtLimited.mjLIMITED_TRUE
    x, y = shape.hinge
    palm.add_geom(name=prefix + 'plate', type=mujoco.mjtGeom.mjGEOM_BOX, pos=[0, -0.007, 0], size=[abs(shape.start[0]) + 0.004, 0.003, OFFSET + shape.wide / 2 - 0.002], mass=0.02, **hit)
    palm.add_geom(name=prefix + 'palm', type=mujoco.mjtGeom.mjGEOM_BOX, pos=[0, -0.012, 0], size=[-x + 0.006, 0.008, 0.014], mass=0.2, **hit)
    line = shape.ring(shape.rest, shape.bent, shape.nl)
    for name, side in (('left', 1), ('right', -1)):
        z, zh = OFFSET * side, ARM * side
        palm.add_geom(name='%s%s_post' % (prefix, name), type=C, fromto=[x * side, -0.010, zh, x * side, y, zh], size=[0.005, 0, 0], mass=0.02, **hit)
        half = side * (shape.rest - shape.drawn) / 2
        f = palm.add_body(name=prefix + name, pos=[x * side, y, zh], quat=[math.cos(half), 0, 0, math.sin(half)])
        f.add_joint(name=prefix + name, type=mujoco.mjtJoint.mjJNT_HINGE, axis=[0, 0, 1], range=sorted((side * (shape.shut - shape.rest), side * (shape.open - shape.rest))), limited=limited,
                    damping=[0.02, 0, 0], armature=0.0005)
        pts = [np.array([a * side, b, 0.0]) for a, b in shape.hook]
        for i, (a, b) in enumerate(zip(pts, pts[1:])):
            f.add_geom(name='%s%s%d' % (prefix, name, i), type=C, fromto=[*a, *b], size=[0.004, 0, 0], mass=0.01, **hit)
        f.add_geom(name='%s%s_bar' % (prefix, name), type=C, fromto=[*pts[-1], *(pts[-1] + [0, 0, z - zh + side * shape.wide / 2])], size=[0.003, 0, 0], mass=0.005, **hit)
        a = spec.add_actuator(name=prefix + name, target=prefix + name, trntype=mujoco.mjtTrn.mjTRN_JOINT)
        a.set_to_motor()
        a.ctrllimited, a.ctrlrange = limited, [-torque, torque]
        last, before, turn = palm, np.zeros(3), 0.0                    # the band
        p = np.column_stack([line[:, 0] * side, line[:, 1], np.full(len(line), z)])
        for i, (a, b) in enumerate(zip(p, p[1:])):
            link = last.add_body(name='%s%s_b%d' % (prefix, name, i), pos=a - before)
            e = b - a
            now = math.atan2(e[1], e[0])
            now = now if i == 0 else turn + (now - turn + math.pi) % (2 * math.pi) - math.pi
            bent = side * (turn - now) if i else 0.0                   # how much it curls round the limb at this pin
            limits = sorted((side * (bent - lim)) for lim in ((-0.15, 0.7) if i else (-2.0, 2.0)))
            link.add_joint(name='%s%s_p%d' % (prefix, name, i), type=mujoco.mjtJoint.mjJNT_HINGE, axis=[0, 0, 1], range=limits, limited=limited, damping=[PIN, 0, 0], armature=5e-6,
                           stiffness=[SPRING if i else 0.0, 0, 0])
            link.mass, link.ipos, link.explicitinertial = PLATE, e / 2, True
            link.inertia = [1e-7, 1e-7, 1e-7]
            turnq = [math.cos(now / 2), 0, 0, math.sin(now / 2)]
            link.add_geom(name='%s%s_plate%d' % (prefix, name, i), type=mujoco.mjtGeom.mjGEOM_BOX, pos=e / 2, quat=turnq, size=[PITCH * 0.47, 0.001, shape.wide / 2], mass=0, contype=0, conaffinity=0,
                          rgba=[0.10, 0.62, 0.68, 1])
            for j in range(NW):
                link.add_geom(name='%s%s_c%d_%d' % (prefix, name, i, j), type=mujoco.mjtGeom.mjGEOM_SPHERE, pos=e / 2 + [0, 0, ((j + 0.5) / NW - 0.5) * shape.wide], size=[SKIN, 0, 0], mass=0,
                              contype=4, conaffinity=1, condim=3, friction=[MU, 0.005, 0.0001], solref=[SOFT, 1], solimp=[0.6, 0.95, 0.002, 0.5, 2], priority=1, rgba=[0.12, 0.68, 0.74, 1])
            last, before, turn = link, a, now
        q = spec.add_equality(name=prefix + name + '_end', type=mujoco.mjtEq.mjEQ_CONNECT, objtype=mujoco.mjtObj.mjOBJ_BODY, name1=last.name, name2=f.name)
        q.data[:3] = e
        q.solref, q.solimp = [0.005, 1], [0.95, 0.99, 0.001, 0.5, 2]


def cloth(model, prefix='hug/'):
    """The washing surface: a mask over the geoms."""
    return np.array([model.geom(g).name.startswith((prefix + 'left_c', prefix + 'right_c')) for g in range(model.ngeom)])


def set_open(model, data, shape, prefix='hug/'):
    """Fingers and bands as they are when the gripper is open."""
    line, closed = arc(shape.start, shape.tip(shape.open), shape.long, shape.nl, 1), shape.ring(shape.rest, shape.bent, shape.nl)
    way = lambda q: np.unwrap(np.arctan2(*np.diff(q, axis=0).T[::-1]))
    turn = np.unwrap(way(line) - way(closed))
    turn -= 2 * math.pi * round(turn[0] / 2 / math.pi)
    for name, side in (('left', 1), ('right', -1)):
        data.qpos[model.joint(prefix + name).qposadr[0]] = side * (shape.open - shape.rest)
        for i, q in enumerate(np.diff(turn, prepend=0.0)):
            data.qpos[model.joint('%s%s_p%d' % (prefix, name, i)).qposadr[0]] = side * q
