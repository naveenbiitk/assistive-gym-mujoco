"""The foam wedge that keeps the person on the side (card #379), and the fork that carries it.

Shape: 30 degrees, 30 cm deep, 60 cm long, 17 cm high, like the wedges nurses use. Firm foam, thin and soft at its toe. It is free: it stays where it is only by its friction on the bed and
by the weight on it. The fork: two padded prongs without a motor. They fit into two pockets in the wedge's back; pulled back, they slide out."""
import math

import mujoco
import numpy as np

from foam import Foam, Patches

ANGLE, DEEP, HALF = math.radians(30), 0.30, 0.30                       # slope, depth (x), half length (y), m
SLOPE = DEEP / math.cos(ANGLE)
HIGH = DEEP * math.tan(ANGLE)
ROUND = 0.03
FIRM, GRIP, COVER = 220e3, 0.6, 0.35                                   # Pa/m; friction on the bed (rubber dots), friction of its cover against sheet and skin
TAIL = 0.15                                                            # m, a strip of cloth with hook tape behind the wedge; the wedge's back has hook tape too
PRONG, APART, THIN, UP = 0.17, 0.09, 0.013, 0.045                      # length, half distance and radius of the prongs, their height over the wedge's underside, m


def add_wedge(s, pos):
    """Frame: origin in the middle of the toe's lower edge, x towards the person, z up. The back is at x = -DEEP."""
    G = mujoco.mjtGeom
    w = s.worldbody.add_body(name='wedge', pos=pos)
    w.add_freejoint()
    w.explicitinertial, w.mass, w.ipos, w.inertia = True, 5.0, [-0.2, 0, 0.055], [0.16, 0.05, 0.16]
    w.gravcomp = 0.7                                                   # weighs 1.5 kg; more inertia than that keeps it calm between two foams, and nothing here is fast
    v = [(x, y, z) for y in (-HALF, HALF) for x, z in ((0, 0), (-DEEP, 0), (-DEEP, HIGH), (0, 0.004))]
    s.add_mesh(name='wedge', uservert=np.ravel(v).tolist())
    w.add_geom(name='wedge', type=G.mjGEOM_MESH, meshname='wedge', contype=0, conaffinity=0, rgba=[0.35, 0.60, 0.45, 1])
    w.add_geom(name='tail', type=G.mjGEOM_BOX, size=[TAIL / 2, HALF, 0.002], pos=[-DEEP - TAIL / 2, 0, 0.004], contype=0, conaffinity=0, rgba=[0.25, 0.45, 0.33, 1])
    q = np.zeros(4)
    R = np.column_stack([[-math.cos(ANGLE), 0, math.sin(ANGLE)], [0, -1, 0], [math.sin(ANGLE), 0, math.cos(ANGLE)]])
    mujoco.mju_mat2Quat(q, R.ravel())
    w.add_body(name='slope', quat=q, pos=[0, 0, 0])
    return w


def bind(m, cover=COVER):
    """The slope's foam and the patches of the underside."""
    slope = Foam('slope', [SLOPE, HALF, 0.0, ROUND, math.sin(ANGLE) / 0.05], FIRM, cover, 0.17, lag=1.0, of=m.body('slope').id)      # soft where it is thinner than 5 cm
    nx, ny = 12, 24
    x, y = np.meshgrid(-(np.arange(nx) + 0.5) * DEEP / nx, (np.arange(ny) + 0.5) * 2 * HALF / ny - HALF)
    at = np.c_[x.ravel(), y.ravel(), np.zeros(x.size)]
    return slope, Patches(m, m.body('wedge').id, at, [0, 0, -1.0], DEEP * 2 * HALF / x.size)


def add_fork(b, solid=dict(contype=1, conaffinity=1)):
    """Two padded prongs along the body's +x, from its origin."""
    G = mujoco.mjtGeom
    for k, y in enumerate((-APART, APART)):
        b.add_geom(name='prong%d' % k, type=G.mjGEOM_CAPSULE, size=[THIN, 0, 0], fromto=[0.0, y, 0, PRONG, y, 0], mass=0.12, rgba=[0.20, 0.45, 0.75, 1], solref=[0.03, 1], friction=[0.4, 0.005, 0.0001], **solid)
    b.add_geom(name='fork', type=G.mjGEOM_BOX, size=[0.008, APART + 0.02, 0.03], pos=[-0.008, 0, 0], mass=0.35, rgba=[0.35, 0.37, 0.40, 1], contype=0, conaffinity=0)
