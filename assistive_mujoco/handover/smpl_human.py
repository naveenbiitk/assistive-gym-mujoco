"""The SMPL-shaped human as an MjSpec: 24 bodies, each the convex hull of the skin its joint moves.

As in the fork (``envs/utils/smpl_geom.py``, ``urdf_utils.py``): the parts, a ball joint as three hinges
about x, y, z at one point, and the joint limits. Differences: MuJoCo takes each part's mass, centre of
mass and full inertia from its hull (the fork puts the centre of mass on the joint and drops the products
of inertia), and an axis whose limits are both 0 (knee y and z, elbow x and z) has no hinge, so an arm has
13 joints, not 15.
"""
import warnings
from typing import Dict, List, Optional, Tuple

import mujoco
import numpy as np
from scipy.spatial import ConvexHull
from scipy.spatial.transform import Rotation

from .smpl import JOINTS, PARENTS, BodyShape

PREFIX = 'human/'
DENSITY = 1000.0      # kg/m^3, the fork's
AXES = 'xyz'

_BALL30 = ((-30, 30),) * 3
_TRUNK_TOP = ((-30, 30), (-5, 5), (-5, 5))
# degrees about x, y, z (urdf_utils.JOINT_SETTING)
_ONE_SIDE = {
    'left_hip': ((-90, 30), (-70, 70), (-70, 70)), 'left_knee': ((-1.3, 139.9), (0, 0), (0, 0)),
    'left_ankle': _BALL30, 'left_foot': _BALL30,
    'left_collar': ((-88.9 / 3, 81.4 / 3), (-140.7 / 3, 43.7 / 3), (-90.0 / 3, 80.4 / 3)),
    'left_shoulder': ((-88.9 * 2 / 3, 81.4 * 2 / 3), (-140.7 * 2 / 3, 43.7 * 2 / 3), (-90.0 * 2 / 3, 80.4 * 2 / 3)),
    'left_elbow': ((0, 0), (-147.3, 2.8), (0, 0)), 'left_wrist': _BALL30, 'left_hand': _BALL30,
}
LIMITS_DEG: Dict[str, Tuple] = {'spine1': _BALL30, 'spine2': _BALL30, 'spine3': _BALL30, 'neck': _TRUNK_TOP,
                                'head': _TRUNK_TOP, **_ONE_SIDE}
for _name, (_x, _y, _z) in _ONE_SIDE.items():
    # The right side is the mirror image: the limits about y and z change sign. The fork mirrors only y, so
    # its right arm lowers 80 and rises 90 degrees from the T where its left one lowers 90 and rises 80.
    LIMITS_DEG[_name.replace('left', 'right')] = (_x, (-_y[1], -_y[0]), (-_z[1], -_z[0]))


def hinge_names(joint: str) -> List[str]:
    return ['%s_%s' % (joint, a) for a, lim in zip(AXES, LIMITS_DEG[joint]) if lim[0] != lim[1]]


def part_vertices(shape: BodyShape, index: int) -> np.ndarray:
    """The hull's corners of one part, relative to its joint."""
    v = shape.vertices[shape.part == index] - shape.joints[index]
    if len(v) < 4:
        raise ValueError('%s has %d vertices: no solid part' % (JOINTS[index], len(v)))
    return v[ConvexHull(v).vertices]


def smpl_human_spec(shape: BodyShape, mass: Optional[float] = None, rgba=(0.8, 0.6, 0.4, 1.0)) -> mujoco.MjSpec:
    """The jointed human with a free pelvis. ``mass`` (kg) scales the density so that the parts add up to it;
    None keeps 1000 kg/m^3, which counts the overlap of neighbouring hulls twice."""
    verts = [part_vertices(shape, i) for i in range(len(JOINTS))]
    density = DENSITY
    if mass is not None:
        density = float(mass) / sum(ConvexHull(v).volume for v in verts)
    spec = mujoco.MjSpec()
    spec.modelname = 'smpl_human'
    spec.compiler.degree = False
    bodies = []
    for i, name in enumerate(JOINTS):
        if PARENTS[i] < 0:
            body = spec.worldbody.add_body(name=name)
            body.add_freejoint(name='base')
        else:
            body = bodies[PARENTS[i]].add_body(name=name, pos=list(shape.joints[i] - shape.joints[PARENTS[i]]))
            for k, (lo, hi) in enumerate(LIMITS_DEG[name]):
                if lo == hi:
                    continue
                body.add_joint(name='%s_%s' % (name, AXES[k]), type=mujoco.mjtJoint.mjJNT_HINGE,
                               axis=list(np.eye(3)[k]), range=list(np.deg2rad([lo, hi])),
                               limited=mujoco.mjtLimited.mjLIMITED_TRUE)
        bodies.append(body)
        mesh = spec.add_mesh(name=name, uservert=verts[i].ravel().tolist())
        mesh.inertia = mujoco.mjtMeshInertia.mjMESH_INERTIA_CONVEX
        body.add_geom(name=name, type=mujoco.mjtGeom.mjGEOM_MESH, meshname=name, density=density, rgba=list(rgba))
    return spec


def _wrap(angle):
    return (angle + np.pi) % (2.0 * np.pi) - np.pi


def joint_angles(body_pose: np.ndarray, clip: bool = True) -> Tuple[Dict[str, float], Dict[str, float]]:
    """Hinge angles for SMPL's 23 axis-angle rotations, and for each joint how far (radians) the pose the
    hinges give is from the one asked for (limits and missing axes).

    Three hinges x, y, z on one body turn it by ``Rx(a) @ Ry(b) @ Rz(c)``: scipy's intrinsic 'XYZ'."""
    angles, error = {}, {}
    for name, rotvec in zip(JOINTS[1:], np.asarray(body_pose, dtype=np.float64).reshape(23, 3)):
        want = Rotation.from_rotvec(rotvec)
        lim = np.deg2rad(LIMITS_DEG[name])
        free = lim[:, 0] != lim[:, 1]

        def fit(xyz):
            got = np.where(free, np.clip(xyz, lim[:, 0], lim[:, 1]) if clip else xyz, 0.0)
            return float((want.inv() * Rotation.from_euler('XYZ', got)).magnitude()), got
        if free.sum() == 1:
            # The turn about the hinge's axis nearest to the one asked for (swing-twist). An Euler angle about
            # y stops at 90 degrees, so it folds back an elbow that is bent further.
            x, y, z, w = want.as_quat()
            turn = 2.0 * np.arctan2(np.array([x, y, z]) @ free, w)
            error[name], got = fit(_wrap(turn) * free)
        else:
            # Two sets of angles give every rotation; scipy returns the one with y within 90 degrees, but a
            # shoulder goes a little further. Keep the one the limits change least.
            with warnings.catch_warnings():
                warnings.simplefilter('ignore', UserWarning)      # gimbal lock, handled below
                x, y, z = want.as_euler('XYZ')
            options = [np.array([x, y, z]), _wrap(np.array([x + np.pi, np.pi - y, z + np.pi]))]
            if abs(np.sin(y)) > 1.0 - 1e-9:
                # y at 90 degrees: only x + z (at -90: x - z) is given. Share it so that both fit their limits.
                sign = np.sign(y)
                for total in _wrap(x + sign * z) + 2.0 * np.pi * np.arange(-1, 2):
                    z_part = np.sort(sign * lim[2])
                    a = np.clip(total / 2.0, max(lim[0, 0], total - z_part[1]), min(lim[0, 1], total - z_part[0]))
                    options.append(np.array([a, y, sign * (total - a)]))
            error[name], got = min(map(fit, options), key=lambda f: f[0])
        angles.update({'%s_%s' % (name, AXES[k]): float(got[k]) for k in range(3) if free[k]})
    return angles, error
