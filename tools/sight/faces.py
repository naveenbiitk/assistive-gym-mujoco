"""People with different faces for the gym's seated tasks (card 364).

The gym has one head for all men and one for all women. A camera that has to find the mouth of only two heads proves
nothing. Here every person gets a head of their own: a random draw from a statistical model of scanned faces (ICT Face
Model Light, MIT license, ``make_faces.py``), a smooth random change on top that the model does not know, the mouth
a little open to drink and a light expression.
"""
import os
from functools import lru_cache

import mujoco
import numpy as np
from scipy.cluster.vq import kmeans2
from scipy.spatial import cKDTree

# the face model: x to the person's left, y up, z out of the face; the gym's head: -y out of the face, z up
TO_GYM = np.array([[1.0, 0, 0], [0, 0, -1.0], [0, 1.0, 0]])
GYM_MOUTH = np.array([0.0, -0.105, 0.03])          # between the gym's two heads
PARTS = 60                                         # convex parts that stand for the head in contacts


@lru_cache(None)
def data():
    z = np.load(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'faces.npz'))
    d = {k: z[k] for k in z.files}
    for k in ('mean', 'identity', 'moves'):
        d[k] = d[k].astype(np.float64) @ TO_GYM.T
    d['mean'] = d['mean'] + GYM_MOUTH - d['mean'][d['inner_lips']].mean(0)
    d['moves'] = dict(zip(d['move_names'].tolist(), d['moves']))
    d['landmarks'] = dict(zip(d['landmark_names'].tolist(), d['landmarks'].tolist()))
    d['triangles'] = d['triangles'].astype(np.int64)
    return d


def normals(v, triangles):
    n = np.cross(v[triangles[:, 1]] - v[triangles[:, 0]], v[triangles[:, 2]] - v[triangles[:, 0]])
    out = np.zeros_like(v)
    for k in range(3):
        np.add.at(out, triangles[:, k], n)
    return out / np.maximum(np.linalg.norm(out, axis=1, keepdims=True), 1e-12)


def scalp(v):
    """1 where hair grows on the average head, 0 on the face, for vertices ``v`` in the head frame."""
    line = np.interp(v[:, 1], [-0.06, 0.04], [0.165, -0.01])                 # height of the hairline from front to back
    return 1 / (1 + np.exp(-(v[:, 2] - line) / 0.006)) * (np.abs(v[:, 0]) < 0.079)


class Face:
    """One person's head in the gym's head frame (m)."""
    WARP_MM, WARP_CM = 1.0, 3.0            # the change the face model does not know: its size and how smooth it is

    def __init__(self, seed):
        z, rng = data(), np.random.default_rng([364, seed])
        self.seed = seed
        self.identity = rng.normal(size=len(z['identity']))
        self.moves = {'jawOpen': rng.uniform(0.12, 0.4), 'mouthPucker': rng.uniform(0, 0.3) * (rng.random() < 0.5)}
        smile = rng.uniform(0, 0.4) * (rng.random() < 0.3)
        self.moves['mouthSmile_L'], self.moves['mouthSmile_R'] = smile, smile * rng.uniform(0.6, 1.0)
        blink = rng.uniform(0, 1) * (rng.random() < 0.3)
        self.moves['eyeBlink_L'] = self.moves['eyeBlink_R'] = blink
        v = z['mean'] + np.tensordot(self.identity, z['identity'], 1)
        for name, much in self.moves.items():
            v = v + much * z['moves'][name]
        # a smooth random field: many plane waves with random directions
        k = rng.normal(size=(64, 3)) / (0.01 * self.WARP_CM)
        phase, size = rng.uniform(0, 2 * np.pi, 64), rng.normal(size=(64, 3)) * np.sqrt(2 / 64) * 0.001 * self.WARP_MM
        self.vertices = v + np.cos(z['mean'] @ k.T + phase) @ size
        self.triangles = z['triangles']
        self.hair = None
        if rng.random() < 0.75:                # hair of up to 4 cm, longer in some places than in others
            thick = rng.uniform(0.003, 0.035) * (1 + 0.35 * np.cos(z['mean'] @ k[:8].T + phase[:8]).sum(1) / 2)
            grown = self.vertices + (scalp(z['mean']) * np.clip(thick, 0.002, 0.045))[:, None] * normals(self.vertices, self.triangles)
            on = (scalp(z['mean'])[self.triangles] > 0.5).all(1)
            used = np.unique(self.triangles[on])
            number = np.full(len(grown), -1)
            number[used] = np.arange(len(used))
            self.hair = grown[used], number[self.triangles[on]]
            self.hair_colour = [(0.12, 0.09, 0.07), (0.3, 0.2, 0.12), (0.55, 0.5, 0.45), (0.05, 0.05, 0.06), (0.6, 0.45, 0.25)][rng.integers(5)]
        self.mouth = self.vertices[z['inner_lips']].mean(0)
        lips = z['landmarks']
        self.gap = float(np.linalg.norm(self.vertices[lips['upper_lip']] - self.vertices[lips['lower_lip']]))


@lru_cache(None)
def patches():
    """Which vertices make which convex part: small patches of the skin, smaller on the face, the same for every head."""
    z = data()
    v, n = z['mean'], normals(z['mean'], z['triangles'])
    skin = np.unique(z['triangles'])
    centre = np.array([0, 0.0, 0.08])
    skin = skin[((v[skin] - centre) * n[skin]).sum(1) > 0]                      # not the inside of the mouth
    front = 1.0 + 1.2 * (v[skin, 1] < -0.05)
    place, label = kmeans2(np.c_[v[skin] * front[:, None], 0.03 * n[skin]], PARTS, seed=1, minit='++', iter=40)
    mine = np.full(len(v), -1)
    mine[skin] = label
    # every part also takes the vertices next to it, so that no gaps are left between the parts
    out = []
    for i in range(PARTS):
        near = np.unique(z['triangles'][(mine[z['triangles']] == i).any(1)])
        near = near[mine[near] >= 0]
        if len(near) >= 4:
            out.append(near)
    return out


def convex_parts(vertices):
    """The head as convex parts: every patch of skin with the same patch 1.2 cm further inside."""
    core = np.array([0, 0.0, 0.07])
    out = []
    for ids in patches():
        p = vertices[ids]
        inward = core - p.mean(0)
        out.append(np.vstack([p, p + 0.012 * inward / np.linalg.norm(inward)]))
    return out


def put_on(spec, face, prefix='human/', head='head'):
    """Replace the head of the gym's person in ``spec`` by ``face``."""
    body = spec.body(prefix + head)
    old = [g for g in body.geoms if g.type == mujoco.mjtGeom.mjGEOM_MESH]
    proto = next(g for g in old if g.contype)
    look = dict(rgba=proto.rgba, margin=proto.margin, gap=proto.gap, condim=proto.condim)
    kinds = dict(contype=proto.contype, conaffinity=proto.conaffinity)
    mass = body.mass, np.array(body.ipos), np.array(body.inertia), np.array(body.iquat), body.explicitinertial
    for g in old:
        spec.delete(g)
    for i, p in enumerate(convex_parts(face.vertices)):
        spec.add_mesh(name='face_part_%d' % i, uservert=p.ravel())
        body.add_geom(name=prefix + 'head_part_%d' % i, type=mujoco.mjtGeom.mjGEOM_MESH, meshname='face_part_%d' % i,
                      group=3, **look, **kinds)
    spec.add_mesh(name='face_skin', uservert=face.vertices.ravel(), userface=face.triangles.ravel().astype(np.int32),
                  inertia=mujoco.mjtMeshInertia.mjMESH_INERTIA_SHELL)
    body.add_geom(name=prefix + 'head_visual', type=mujoco.mjtGeom.mjGEOM_MESH, meshname='face_skin', contype=0,
                  conaffinity=0, group=1, rgba=proto.rgba)
    if face.hair is not None:                  # seen by the camera, too soft to be felt
        v, t = face.hair
        spec.add_mesh(name='face_hair', uservert=v.ravel(), userface=t.ravel().astype(np.int32), inertia=mujoco.mjtMeshInertia.mjMESH_INERTIA_SHELL)
        body.add_geom(name=prefix + 'head_hair', type=mujoco.mjtGeom.mjGEOM_MESH, meshname='face_hair', contype=0, conaffinity=0,
                      group=1, rgba=[*face.hair_colour, 1])
    body.mass, body.ipos, body.inertia, body.iquat, body.explicitinertial = mass
