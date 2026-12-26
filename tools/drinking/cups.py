"""The gym's cup, and the same cup with its rim cut on a slant (card 360).

``in_the_way.py`` shows why: when a round cup is tilted far enough to run out, the far side of its rim would have
to be inside the nose or the forehead of most people. Cups with a cut-out for the nose are an ordinary aid for
people who cannot tip their head back. This one is made from the gym's own cup: every convex part is cut at one
slanting plane, nothing else changes. Upright it still holds about 180 ml.
"""
from functools import lru_cache

import mujoco
import numpy as np
from scipy.spatial import ConvexHull, HalfspaceIntersection, QhullError
from scipy.optimize import linprog

from assistive_mujoco.core.scene import load_asset_spec
from assistive_mujoco.envs.agents.tool import Cup

RIM_RADIUS = 0.047            # m, outer, the cup's mesh
RIM_HEIGHT = 0.1255


@lru_cache(None)
def parts():
    """Vertices (m, cup frame: y from bottom to rim) of every convex part of the gym's cup."""
    model = load_asset_spec(Cup.ASSET).compile()
    out = []
    for g in range(model.ngeom):
        if model.geom_contype[g] == 0:
            continue
        i = model.geom_dataid[g]
        v = model.mesh_vert[model.mesh_vertadr[i]:model.mesh_vertadr[i] + model.mesh_vertnum[i]]
        R = np.zeros(9)
        mujoco.mju_quat2Mat(R, model.geom_quat[g])
        out.append(v @ R.reshape(3, 3).T + model.geom_pos[g])
    return out


def clip(points, normal, limit):
    """Vertices of the convex hull of ``points`` cut to ``normal . x <= limit``; None if nothing is left."""
    if (points @ normal <= limit).all():
        return points
    try:
        faces = np.vstack([ConvexHull(points).equations, np.r_[normal, -limit]])
    except QhullError:
        return None
    size = np.linalg.norm(faces[:, :3], axis=1)
    best = linprog([0, 0, 0, -1], A_ub=np.c_[faces[:, :3], size], b_ub=-faces[:, 3],
                   bounds=[(None, None)] * 3 + [(0, None)])
    if best.status != 0 or best.x[3] < 2e-4:          # thinner than 0.4 mm: gone
        return None
    return np.unique(HalfspaceIntersection(faces, best.x[:3]).intersections.round(7), axis=0)


def slanted_parts(depth, start, side):
    """The cup below a plane that leaves the rim ``start`` m from the axis on the lip's side and is ``depth`` m
    lower at the wall on the ``side`` (unit vector in the cup's x-z plane) of the nose."""
    slope = depth / (start + RIM_RADIUS)
    normal = np.array([0, 1.0, 0]) + slope * np.asarray(side, dtype=float)
    cut = [clip(p, normal, RIM_HEIGHT - slope * start) for p in parts()]
    return [p for p in cut if p is not None]


class SlantedCup(Cup):
    """The cup with the slanted rim, held by the robot as the gym holds its cup."""
    DEPTH, START, SIDE = 0.08, 0.02, (0.0, 0.0, 1.0)

    @classmethod
    def carve(cls, spec, side=None):
        """Replace the parts of the attached cup by the cut ones."""
        cup = spec.body(cls.BODY)
        old = [g for g in cup.geoms if g.name.startswith(cls.prefix + 'cup_')]
        proto = next(g for g in old if g.contype)
        look = dict(margin=proto.margin, contype=proto.contype, conaffinity=proto.conaffinity)
        for g in old:
            spec.delete(g)
        for i, v in enumerate(slanted_parts(cls.DEPTH, cls.START, cls.SIDE if side is None else side)):
            mesh = cls.prefix + 'slant_%d' % i
            spec.add_mesh(name=mesh, uservert=np.asarray(v, dtype=float).ravel())
            cup.add_geom(name=cls.prefix + 'cup_collision_%d' % i, type=mujoco.mjtGeom.mjGEOM_MESH, meshname=mesh,
                         group=1, rgba=[1, 1, 1, 1], **look)

    @classmethod
    def attach_to_robot(cls, spec, robot, task, hand=None):
        super().attach_to_robot(spec, robot, task, hand)
        cls.carve(spec)
