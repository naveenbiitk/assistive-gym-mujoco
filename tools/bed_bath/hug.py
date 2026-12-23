"""The washing gripper: one hooked finger and a watchband of washcloth that hugs a limb (card #362).

Frame of the palm: z along the limb, y from the palm to the limb, x to the side. The band starts on the RIGHT of the palm, runs round the limb's left side and behind it, and ends
at the tip of the finger, whose hinge is on the LEFT of the palm. When the finger closes it pulls the band round 210 to 265 degrees of the limb; the gripper turns about the limb to
reach the rest. The finger has one hinge and one small motor; the motor's torque sets how tight the band is, and so how hard it presses. A small
force sensor at the band's root tells how tight it is at the other end: when the gripper turns about the limb the skin drags the band along and tightens it towards one end, as a
rope does round a post.

The band is made like the metal band of a watch: short stiff plates joined by pins, in a sleeve of washcloth. It bends round the limb but not sideways along it, so it does not
trail behind when it is drawn along the skin. (What was tried before and given up: strips of plain cloth, which trailed up to 25 mm, tightened and let go again two or three times
a second; and two fingers with a band each, which reach all the way round at once but press twice as much in total and are too long for a bent elbow.)

One gripper fits limbs from 3.0 to 4.4 cm radius; like the cuffs for blood pressure it comes in sizes (``size`` scales it, the band's width stays).
"""
import math

import mujoco
import numpy as np

SIZES = (0.7, 0.8, 0.9, 1.0, 1.1, 1.25, 1.4, 1.55)
FITS = 0.0435                                                          # m, the thickest limb (radius) for size 1
WIDE = 0.030                                                           # width of the band, m
PITCH = 0.011                                                          # length of a plate, m
NW = 3                                                                 # points of the cloth across a plate
SKIN = 0.0035                                                          # half the thickness of the band with its cloth, m
MU = 0.4                                                               # friction of the wet cloth on skin (assumed)
PLATE = 0.0012                                                         # kg, a plate of 2 mm plastic with its wet cloth
SPRING = 0.002                                                         # Nm/rad at every pin, towards the shape round a thin limb, so that the open band does not dangle
PIN = 2e-4                                                             # Nm s/rad, damping at every pin
SOFT = 0.025                                                           # s, time constant of the contact between cloth and skin
ARM = -0.006                                                           # m, the hook of the finger is a little towards the wrist, so that the band comes nearest to the armpit
GAP = 0.020                                                            # the limb's skin is this far in front of the palm


class Shape:
    """The gripper's measures for one size; all angles are the direction from the left hinge to the tip."""
    def __init__(self, size=1.0):
        self.size, self.wide = size, WIDE
        self.hinge = np.array([-0.060, 0.050]) * size
        self.reach = 0.120 * size
        self.start = np.array([0.034, 0.018]) * size
        self.long = 0.240 * size
        self.pulls, self.angles = {}, {}
        self.nl = int(round(self.long / PITCH)) + 1
        self.hook = np.array([(0, 0), (-0.012, 0.020), (-0.014, 0.060), (0.010, 0.095), (0.050, 0.108), (0.088, 0.095), (0.106, 0.056)]) * size          # the finger, drawn closed round the thickest limb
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

    def pull(self, r):
        """Where the taut band pulls the gripper, per newton in the band (it pulls the root and the tip towards the limb)."""
        r = round(r, 3)
        if r not in self.pulls:
            self.pulls[r] = self.pulled(self.closed(r), r)
        return self.pulls[r]

    def pulled(self, a, r):
        p = self.ring(a, r, 40)
        u, v = p[1] - p[0], p[-2] - p[-1]
        return u / np.linalg.norm(u) + v / np.linalg.norm(v)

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
        r = round(r, 4)
        if r not in self.angles:
            self.angles[r] = next((a for a in np.arange(min(self.open, 1.9), self.shut, -0.01) if self.lever(a, r)[1] < 0), self.shut)
        return self.angles[r]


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
    """Adds the finger and the band to the body ``palm``. Everything is drawn closed round a limb of radius ``shape.bent``: there every joint is at 0."""
    hit = dict(contype=2, conaffinity=1, rgba=[0.55, 0.58, 0.62, 1], friction=[0.3, 0.005, 0.0001])
    C, box, limited = mujoco.mjtGeom.mjGEOM_CAPSULE, mujoco.mjtGeom.mjGEOM_BOX, mujoco.mjtLimited.mjLIMITED_TRUE
    x, y = shape.hinge
    end = shape.start[0] + 0.004
    palm.add_geom(name=prefix + 'palm', type=box, pos=[(x - 0.006 + end) / 2, -0.012, 0], size=[(end - x + 0.006) / 2, 0.008, 0.012], mass=0.2, **hit)
    palm.add_geom(name=prefix + 'post', type=C, fromto=[x, -0.010, ARM, x, y, ARM], size=[0.005, 0, 0], mass=0.02, **hit)
    palm.add_geom(name=prefix + 'root', type=C, fromto=[end - 0.004, -0.010, 0, *shape.start, 0], size=[0.003, 0, 0], mass=0.02, **hit)         # here the band starts
    half = (shape.rest - shape.drawn) / 2
    f = palm.add_body(name=prefix + 'finger', pos=[x, y, ARM], quat=[math.cos(half), 0, 0, math.sin(half)])
    f.add_joint(name=prefix + 'finger', type=mujoco.mjtJoint.mjJNT_HINGE, axis=[0, 0, 1], range=[shape.shut - shape.rest, shape.open - shape.rest], limited=limited, damping=[0.02, 0, 0], armature=0.0005)
    pts = [np.array([a, b, 0.0]) for a, b in shape.hook]
    for i, (a, b) in enumerate(zip(pts, pts[1:])):
        f.add_geom(name='%shook%d' % (prefix, i), type=C, fromto=[*a, *b], size=[0.004, 0, 0], mass=0.01, **hit)
    f.add_geom(name=prefix + 'pin', type=C, fromto=[*(pts[-1] - [0, 0, 0.004]), *(pts[-1] + [0, 0, 0.010])], size=[0.002, 0, 0], mass=0.005, **hit)
    a = spec.add_actuator(name=prefix + 'finger', target=prefix + 'finger', trntype=mujoco.mjtTrn.mjTRN_JOINT)
    a.set_to_motor()
    a.ctrllimited, a.ctrlrange = limited, [-torque, torque]
    last, before, turn = palm, np.zeros(3), 0.0                        # the band
    p = np.column_stack([shape.ring(shape.rest, shape.bent, shape.nl), np.zeros(shape.nl)])
    for i, (a, b) in enumerate(zip(p, p[1:])):
        link = last.add_body(name='%sband%d' % (prefix, i), pos=a - before)
        e = b - a
        now = math.atan2(e[1], e[0])
        now = now if i == 0 else turn + (now - turn + math.pi) % (2 * math.pi) - math.pi
        bent = turn - now if i else 0.0                                # how much it curls round the limb at this pin
        link.add_joint(name='%spin%d' % (prefix, i), type=mujoco.mjtJoint.mjJNT_HINGE, axis=[0, 0, 1], range=[bent - 0.7, bent + 0.15] if i else [-0.35, 0.5], limited=limited, damping=[PIN, 0, 0],
                       armature=5e-6, stiffness=[SPRING if i else 0.0, 0, 0])
        link.mass, link.ipos, link.explicitinertial, link.inertia = PLATE, e / 2, True, [1e-7] * 3
        link.add_geom(name='%splate%d' % (prefix, i), type=box, pos=e / 2, quat=[math.cos(now / 2), 0, 0, math.sin(now / 2)], size=[PITCH * 0.47, 0.001, shape.wide / 2], mass=0, contype=0, conaffinity=0,
                      rgba=[0.10, 0.62, 0.68, 1])
        for j in range(NW):
            link.add_geom(name='%scloth%d_%d' % (prefix, i, j), type=mujoco.mjtGeom.mjGEOM_SPHERE, pos=e / 2 + [0, 0, ((j + 0.5) / NW - 0.5) * shape.wide], size=[SKIN, 0, 0], mass=0,
                          contype=4, conaffinity=1, condim=3, friction=[MU, 0.005, 0.0001], solref=[SOFT, 1], solimp=[0.6, 0.95, 0.002, 0.5, 2], priority=1, rgba=[0.12, 0.68, 0.74, 1])
        if i == 0:                                                     # a small force sensor where the band is fixed to the palm
            link.add_site(name=prefix + 'root', pos=[0, 0, 0], size=[0.002, 0, 0], rgba=[0, 0, 0, 0])
            spec.add_sensor(name=prefix + 'root', type=mujoco.mjtSensor.mjSENS_FORCE, objtype=mujoco.mjtObj.mjOBJ_SITE, objname=prefix + 'root')
        last, before, turn = link, a, now
    q = spec.add_equality(name=prefix + 'end', type=mujoco.mjtEq.mjEQ_CONNECT, objtype=mujoco.mjtObj.mjOBJ_BODY, name1=last.name, name2=f.name)
    q.data[:3] = e
    q.solref, q.solimp = [0.005, 1], [0.95, 0.99, 0.001, 0.5, 2]


def cloth(model, prefix='hug/'):
    """The washing surface: a mask over the geoms."""
    return np.array([model.geom(g).name.startswith(prefix + 'cloth') for g in range(model.ngeom)])


def set_open(model, data, shape, prefix='hug/'):
    """Finger and band as they are when the gripper is open."""
    line, closed = arc(shape.start, shape.tip(shape.open), shape.long, shape.nl, 1), shape.ring(shape.rest, shape.bent, shape.nl)
    way = lambda q: np.unwrap(np.arctan2(*np.diff(q, axis=0).T[::-1]))
    turn = np.unwrap(way(line) - way(closed))
    turn -= 2 * math.pi * round(turn[0] / 2 / math.pi)
    data.qpos[model.joint(prefix + 'finger').qposadr[0]] = shape.open - shape.rest
    for i, q in enumerate(np.diff(turn, prepend=0.0)):
        data.qpos[model.joint('%spin%d' % (prefix, i)).qposadr[0]] = q
