"""Spoons: the gym's own, and a small flat one as therapists use for people whose lips are weak (card 374).

The gym's is a soup spoon: 36 mm wide and 13 mm deep, so that lips which close on it touch the rim and leave the food in
the bowl. The flat ones are made here from the shape of a shallow dish, cut into convex pieces, and hold the same 8 pieces of
food in one layer.
"""
import mujoco
import numpy as np

from assistive_mujoco.envs.agents.tool import Spoon

SHAPES = {                                # half width, half length, depth (m), how high its front edge is against the other edges
    'flat': (0.0135, 0.0245, 0.0045, 1.0),
    'flatter': (0.0135, 0.0245, 0.0030, 1.0),
    'deeper': (0.0135, 0.0245, 0.0070, 1.0),
    'wide': (0.0175, 0.0245, 0.0045, 1.0),
    'open': (0.0135, 0.0245, 0.0045, 0.4),
    'open2': (0.0135, 0.0245, 0.0035, 0.4),
    'narrow': (0.0120, 0.0245, 0.0040, 0.4),
    'paddle': (0.0135, 0.0245, 0.0012, 1.0),            # card 399: nearly flat, no edge that teeth catch on
    'paddle2': (0.0135, 0.0245, 0.0020, 1.0),
    'short': (0.0165, 0.0195, 0.0045, 1.0),             # card 399: short and wide, the food lies near its front end
    'short3': (0.0165, 0.0195, 0.0030, 1.0),
    'short3n': (0.0150, 0.0195, 0.0030, 1.0),
    'shortdrop': (0.0150, 0.0195, 0.0030, 1.0),         # the same, drawn out to the handle like a drop: teeth cannot hook behind it
}


class GymSpoon(Spoon):
    FRONT, RIM = 0.0296, 0.0155           # m from the spoon's frame to its front end; height of its rim


class FlatSpoon(GymSpoon):
    """Frame as the gym's spoon: y up, z towards the handle; the bowl's lowest point is at y = 0.0015."""
    WIDTH, LENGTH, DEPTH, OPEN = SHAPES['flat']
    DROP = 0.0                            # m: how far behind its middle the bowl's drawn out rear ends
    THICK, FLOOR, KG = 0.0015, 0.0015, 0.2

    @classmethod
    def surface(cls, u, v):
        """Upper side of the bowl; (u, v) on the unit disc."""
        r2 = u * u + v * v
        r2 = r2 * (1 - (1 - cls.OPEN) * (max(0.0, -v) / max(np.sqrt(r2), 1e-9)) ** 2)
        return np.stack([cls.WIDTH * u, cls.FLOOR + cls.THICK + cls.DEPTH * r2, cls.LENGTH * v], -1)

    @classmethod
    def pieces(cls):
        """Convex pieces (n, 3) of the bowl: rings of the dish, each cut into segments."""
        down = np.array([0, cls.THICK, 0])
        rings = [(0.0, 0.45, 8), (0.45, 0.80, 20), (0.80, 1.0, 28)]
        out = []
        for a, b, n in rings:
            for k in range(n):
                t = 2 * np.pi * np.array([k, k + 1]) / n
                top = np.array([cls.surface(r * np.cos(x), r * np.sin(x)) for r in ((b,) if a == 0 else (a, b)) for x in t] + ([cls.surface(0.0, 0.0)] if a == 0 else []))
                edge = 0.5 * (b == 1.0)                                         # the outer edge is rounded
                under = top - down
                if edge:
                    for i in (0, 1) if len(rings) == 0 else (2, 3):
                        under[i] += [-0.0008 * np.cos(t[i - 2]), edge * cls.THICK, -0.0008 * np.sin(t[i - 2])]
                out.append(np.vstack([top, under]))
        if cls.DROP:                                                            # from the bowl's rear rim to a point on the handle
            rim = cls.FLOOR + cls.THICK + cls.DEPTH
            y = rim - 0.0015 + (cls.DROP - cls.LENGTH + 0.004) / (0.070 - cls.LENGTH + 0.004) * (0.0135 - rim + 0.0015)          # the handle's middle there
            tip = np.array([[x, y + h, cls.DROP] for x in (-0.0035, 0.0035) for h in (-0.0012, 0.0012)])
            t = np.radians(np.linspace(-68, 68, 9))
            for a, b in zip(t[:-1], t[1:]):
                out.append(np.vstack([[[cls.WIDTH * np.sin(x), h, cls.LENGTH * np.cos(x)] for x in (a, b) for h in (rim - 0.0020, rim)], tip]))
        return out

    @classmethod
    def shape(cls, spec):
        spoon = spec.body(cls.BODY)
        old = [g for g in spoon.geoms if g.type == mujoco.mjtGeom.mjGEOM_MESH]
        proto = next(g for g in old if g.contype)
        look = dict(margin=proto.margin, contype=proto.contype, conaffinity=proto.conaffinity, group=1, rgba=[0.85, 0.87, 0.9, 1])
        mass = spoon.mass, np.array(spoon.ipos), np.array(spoon.inertia), np.array(spoon.iquat), spoon.explicitinertial
        for g in old:
            spec.delete(g)
        for i, p in enumerate(cls.pieces()):
            spec.add_mesh(name=cls.prefix + 'flat_%d' % i, uservert=p.ravel())
            spoon.add_geom(name=cls.prefix + 'spoon_collision_%d' % i, type=mujoco.mjtGeom.mjGEOM_MESH, meshname=cls.prefix + 'flat_%d' % i, **look)
        # the handle: from the bowl's rear end, a little below its rim, up to where the gym's spoon is held
        rim = cls.FLOOR + cls.THICK + cls.DEPTH
        for i, (a, b, half) in enumerate((((0, rim - 0.0015, cls.LENGTH - 0.004), (0, 0.0135, 0.070), 0.0035), ((0, 0.0135, 0.070), (0, 0.0045, 0.139), 0.0045))):
            a, b = np.array(a), np.array(b)
            h = (b - a) / np.linalg.norm(b - a)
            y = np.cross(h, [1.0, 0, 0])
            quat = np.zeros(4)
            mujoco.mju_mat2Quat(quat, np.column_stack([[1.0, 0, 0], y, h]).ravel())
            spoon.add_geom(name=cls.prefix + 'spoon_handle_%d' % i, type=mujoco.mjtGeom.mjGEOM_BOX, pos=(a + b) / 2, quat=quat,
                           size=[half, 0.0012, np.linalg.norm(b - a) / 2], **look)
        spoon.mass, spoon.ipos, spoon.inertia, spoon.iquat, spoon.explicitinertial = cls.KG, mass[1], mass[2] * cls.KG / mass[0], mass[3], mass[4]

    GIVES = 0.0                           # N/m at the bowl: how stiffly the holder keeps it up and down; 0: rigid
    SIDE, ALONG = 0.0, 0.0                # N/m: the same sideways and along the handle
    HOLD = (0.0, 0.0045, 0.139)           # where the holder's hinge is, in the spoon's frame: the handle's end

    @classmethod
    def attach_to_robot(cls, spec, robot, task, hand=None):
        super().attach_to_robot(spec, robot, task, hand)
        cls.shape(spec)
        if cls.GIVES:                     # a holder with a soft hinge, balanced for the spoon's own weight
            spoon, site = spec.body(cls.BODY), next(s for s in spec.sites if s.name == cls.TIP_SITE)
            S = np.zeros(9)
            mujoco.mju_quat2Mat(S, np.array(site.quat, float))
            S = S.reshape(3, 3)
            kg = 0.05
            spoon.mass, spoon.ipos, spoon.iquat, spoon.inertia, spoon.explicitinertial = kg, np.array(site.pos), [1, 0, 0, 0], [kg * 0.03 ** 2] * 3, True
            at, turn, slide = np.array(site.pos) + S @ np.array(cls.HOLD), mujoco.mjtJoint.mjJNT_HINGE, mujoco.mjtJoint.mjJNT_SLIDE
            arm2 = cls.HOLD[2] ** 2
            for name, kind, axis, k, inertia, far in (('holder', turn, [1.0, 0, 0], cls.GIVES * arm2, kg * arm2, 0.2),
                                                      ('holder_side', turn, [0, 1.0, 0], cls.SIDE * arm2, kg * arm2, 0.15),
                                                      ('holder_along', slide, [0, 0, 1.0], cls.ALONG, kg, 0.04)):
                if k:
                    spoon.add_joint(name=cls.prefix + name, type=kind, pos=at, axis=S @ axis, range=[-far, far],
                                    limited=mujoco.mjtLimited.mjLIMITED_TRUE, stiffness=k, damping=1.4 * np.sqrt(k * inertia))


def with_spoon(base, name=None):
    """``base`` with another spoon; None: the gym's."""
    if name in (None, 'gym'):
        tool = GymSpoon

        def food_on(self, r, at, R):                          # the gym's heap, 2 by 2 by 2
            return np.array([at + R @ [(i - 0.5) * 2 * r, k * 2 * r + 0.010, (j - 0.5) * 2 * r] for i in range(2) for j in range(2) for k in range(2)])
        return type(base.__name__, (base,), {'tool_class': tool, 'food_on': food_on})
    name, _, gives = name.partition('@')                      # 'flat@40/100/300': in a holder that gives way, N/m up and down, sideways, along
    gives = [float(x) for x in gives.split('/')] if gives else [0]
    gives += [0] * (3 - len(gives))
    w, l, d, front = SHAPES[name]
    tool = type('Spoon_' + name, (FlatSpoon,), dict(GIVES=gives[0], SIDE=gives[1], ALONG=gives[2], WIDTH=w, LENGTH=l, DEPTH=d, OPEN=front, DROP=0.050 * (name == 'shortdrop'), FRONT=l, RIM=FlatSpoon.FLOOR + FlatSpoon.THICK + d))

    def food_on(self, r, at, R):                              # the same food in one layer, 2 across and 4 along; short spoons: 3, 3 and 2 across
        if name.startswith('short'):
            place = [(i, -1) for i in (-1, 0, 1)] + [(i, 0) for i in (-1, 0, 1)] + [(-0.5, 0.95), (0.5, 0.95)]
            return np.array([at + R @ [i * 2.02 * r, tool.FLOOR + tool.THICK + r + 0.001 + 0.7 * tool.DEPTH, k * 2.02 * r] for i, k in place])
        return np.array([at + R @ [(i - 0.5) * 2.02 * r, tool.FLOOR + tool.THICK + r + 0.001 + 0.5 * tool.DEPTH, (k - 1.5) * 2.02 * r] for i in range(2) for k in range(4)])

    def particle_positions(self, tool_pos):
        return food_on(self, self.particles.radius, tool_pos, self.sim.data.site_xmat[self.tool_tip_site].reshape(3, 3))

    return type(base.__name__, (base,), {'tool_class': tool, 'particle_positions': particle_positions, 'food_on': food_on})
