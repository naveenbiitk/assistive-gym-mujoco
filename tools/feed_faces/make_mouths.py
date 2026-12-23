"""Makes ``mouths.npz`` from the ICT Face Model Light (USC Institute for Creative Technologies, MIT license): a head with
a mouth inside, for card 374. The average head, 100 ways in which scanned heads differ, how the jaw opens, and which
pieces of skin, lips, palate, tongue, cheeks and teeth can be touched. Card 364's ``faces.npz`` has the outside only.

``python -m tools.feed_faces.make_mouths <clone of github.com/USC-ICT/ICT-FaceKit> tools/feed_faces/mouths.npz``
"""
import sys

import numpy as np
from scipy.cluster.vq import kmeans2
from scipy.spatial import cKDTree
from scipy.spatial.transform import Rotation


OUTER_LIPS = [5708, 5695, 2081, 0, 4275, 6200, 6213, 6346, 6461, 5518, 5957, 5841]          # Multi-PIE 49 to 60
MOVES = ('jawOpen', 'mouthPucker', 'mouthSmile_L', 'mouthSmile_R', 'eyeBlink_L', 'eyeBlink_R')
# parts of the model (README of ICT-FaceKit): name, first and last vertex, how many triangles are kept (None: all)
GROUPS = (('skin', 0, 11248, None), ('lining', 11248, 13294, 900), ('gums', 14062, 17039, 2200), ('teeth', 17039, 19247, 1300),
          ('teeth', 19247, 21451, 1300), ('eyes', 21451, 22221, 200), ('eyes', 23021, 23791, 200), ('iris', 22221, 23021, 200), ('iris', 23791, 24591, 200))
KINDS = ('skin', 'lining', 'gums', 'teeth', 'eyes', 'iris')
TEETH = [17230, 17416, 17607, 17730, 17895, 17991, 18067, 18143, 18219, 18295, 18391, 18556, 18679, 18870, 19056,       # upper, without the
         19426, 19602, 19814, 19952, 20079, 20169, 20263, 20349, 20435, 20529, 20619, 20746, 20884, 21096, 21272]       # last molars; lower
LIP_PARTS = 5
HEAD, CHEEK, JAW = 0, 1, 2                       # the body that a piece belongs to: moves not, half or all with the jaw


def normals(v, t):
    n = np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]])
    out = np.zeros_like(v)
    for k in range(3):
        np.add.at(out, t[:, k], n)
    return out / np.maximum(np.linalg.norm(out, axis=1, keepdims=True), 1e-12)


def hinge(points, moved):
    """The turn (rad, about x) and the axis' place (0, y, z) that carry ``points`` to ``moved`` best."""
    a, b = points[:, 1:].mean(0), moved[:, 1:].mean(0)
    p, q = points[:, 1:] - a, moved[:, 1:] - b
    turn = np.arctan2((p[:, 0] * q[:, 1] - p[:, 1] * q[:, 0]).sum(), (p * q).sum())
    R = np.array([[np.cos(turn), -np.sin(turn)], [np.sin(turn), np.cos(turn)]])
    return turn, np.r_[0.0, np.linalg.solve(np.eye(2) - R, b - R @ a)]


def main(clone, out):
    import fast_simplification                                  # only needed to make the file, not to use it
    from matplotlib.path import Path
    from tools.sight.make_faces import INNER_LIPS, LANDMARKS, load
    folder = clone + '/FaceXModel/'
    mean, polygons = load(folder + 'generic_neutral_mesh.obj')
    opened = load(folder + 'jawOpen.obj')[0] - mean
    first = np.array([p[0] for p in polygons])
    tri, kind = [], []
    lips = np.arange(9409)
    lips = lips[Path(mean[OUTER_LIPS][:, :2]).contains_points(mean[lips][:, :2]) & (mean[lips][:, 2] > 9)]
    marks = np.array(sorted(set(INNER_LIPS) | set(OUTER_LIPS) | set(LANDMARKS.values())))
    for name, a, b, count in GROUPS:
        mine = [polygons[i] for i in np.nonzero((first >= a) & (first < b))[0]]
        t = np.array([[p[0], p[i], p[i + 1]] for p in mine for i in range(1, len(p) - 1)])
        t = t[(mean[t][:, :, 1] > -11).all(1)]                                   # the gym's person has a neck of its own
        if name == 'eyes':                                                       # its front is glass: leave it out, the iris is behind it
            middle = mean[a:b].mean(0)
            look = mean[t].mean(1) - middle
            t = t[look[:, 2] < 0.87 * np.linalg.norm(look, axis=1)]
        if count:
            used, local = np.unique(t, return_inverse=True)
            pts, small = fast_simplification.simplify(mean[used].astype(np.float32), local.reshape(-1, 3).astype(np.int32), target_count=count)
            t = used[cKDTree(mean[used]).query(pts)[1]][small]
            t = t[(t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 0] != t[:, 2])]
        tri.append(t)
        kind += [KINDS.index(name)] * len(t)
    tri = np.concatenate(tri)
    vertices = np.unique(np.r_[tri.ravel(), marks])
    number = np.full(len(mean), -1)
    number[vertices] = np.arange(len(vertices))
    print(len(vertices), 'vertices', len(tri), 'triangles')

    # how much every vertex goes with the jaw: 0 like the skull, 1 like the lower teeth
    low = np.arange(19247, 21451)
    turn, axis = hinge(mean[low], mean[low] + opened[low])
    rigid = (mean - axis) @ Rotation.from_rotvec([turn, 0, 0]).as_matrix().T + axis - mean
    size = np.linalg.norm(rigid, axis=1)
    with_jaw = np.where(size > 0.4, np.clip((opened * rigid).sum(1) / np.maximum(size, 0.4) ** 2, 0, 1), 0)
    print('jaw opens %.1f degrees about y %.2f, z %.2f cm' % (np.degrees(turn), axis[1], axis[2]))

    # pieces that can be touched: (vertices, how thick, body, what)
    pieces = []
    body = lambda ids: HEAD if with_jaw[ids].mean() < 0.25 else JAW if with_jaw[ids].mean() > 0.75 else CHEEK

    def patches(ids, t, count, what, thick, weight=1.0, flip=1):
        n = flip * normals(mean, t)
        # a patch never spans skull and jaw: the share that goes with the jaw is one of its coordinates
        _, label = kmeans2(np.c_[mean[ids] * np.broadcast_to(np.atleast_1d(weight), len(ids))[:, None], 3 * n[ids], 6 * with_jaw[ids]], count,
                           seed=1, minit='++', iter=40)
        mine = np.full(len(mean), -1)
        mine[ids] = label
        for i in range(count):
            near = np.unique(t[(mine[t] == i).any(1)])
            near = near[mine[near] >= 0]
            if len(near) >= 4:
                pieces.append((near, thick, body(np.nonzero(mine == i)[0]), what))

    kind = np.array(kind)
    of = lambda g: tri[kind == KINDS.index(g)]
    is_lip = np.zeros(len(mean), bool)
    is_lip[lips] = True
    t = of('skin')
    ids = np.unique(t)
    ids = ids[~is_lip[ids]]
    away = np.linalg.norm(mean[ids] - [0, -3.5, 11], axis=1)
    outside = ((mean[ids] - [0, 0, 1.5]) * normals(mean, t)[ids]).sum(1) > 0
    # no piece where the lips' own inner side meets the lining
    corner = np.minimum(*(np.linalg.norm(mean[ids] - mean[k], axis=1) for k in (INNER_LIPS[0], INNER_LIPS[4]))) < 1.9
    patches(ids[corner & outside], t, 30, 'corner', 0.15)                       # small and thin where the mouth's corners would be filled up
    patches(ids[(away < 5) & outside & ~corner], t, 36, 'face', 0.4)
    patches(ids[(away >= 5) & outside], t, 40, 'head', 1.2, 0.5)
    t = of('lining')
    ids = np.unique(t)
    inward = np.sign(((np.array([0, -3.3, 6]) - mean[ids]) * normals(mean, t)[ids]).sum())       # its normals: into the mouth or not
    ids = ids[mean[ids][:, 2] < 10.0]
    patches(ids, t, 36, 'lining', 0.4, flip=inward)
    t = of('gums')
    ids = np.unique(t)
    outward = np.sign((normals(mean, t)[ids[(with_jaw[ids] < 0.1) & (mean[ids][:, 1] > -1.6) & (abs(mean[ids][:, 0]) < 1.2)]][:, 1]).sum()) * -1
    n = outward * normals(mean, t)
    palate = ids[(with_jaw[ids] < 0.5) & (n[ids][:, 1] < 0.3) & (mean[ids][:, 2] < 10.2)]
    tongue = ids[(with_jaw[ids] >= 0.5) & (n[ids][:, 1] > -0.2) & (mean[ids][:, 1] > -5.0) & (abs(mean[ids][:, 0]) < 2.6)]
    patches(palate, t, 24, 'palate', 0.3, flip=outward)
    patches(tongue, t, 16, 'tongue', 0.5, flip=outward)
    for a, b in zip(TEETH[:-1], TEETH[1:]):
        ids = np.unique(of('teeth'))
        ids = ids[(ids >= a) & (ids < b)]
        if len(ids) > 5 and b not in (19426,):
            pieces.append((ids, 0.0, HEAD if ids.max() < 19247 else JAW, 'teeth'))
    # lips: a strip of soft pads each, that follow this person's own lips
    ids = np.unique(of('skin'))
    ids = ids[is_lip[ids]]
    side = np.interp(np.arange(LIP_PARTS + 1), [0, LIP_PARTS], [-2.35, 2.35])
    for upper in (True, False):
        mine = ids[(with_jaw[ids] < 0.5) == upper]
        for i in range(LIP_PARTS):
            x = mean[mine][:, 0]
            pieces.append((mine[(x >= side[i] - 0.05) & (x <= side[i + 1] + 0.05)], 0.0, HEAD if upper else JAW, 'upper lip' if upper else 'lower lip'))

    shapes = lambda names: np.stack([load(folder + n + '.obj')[0][vertices] - mean[vertices] for n in names])
    identity = shapes(['identity%03d' % i for i in range(100)]) / 100
    scale = np.abs(identity).max((1, 2)) / 127                                    # m per step: at most 0.05 mm for one way
    names = sorted({p[3] for p in pieces})
    np.savez_compressed(
        out, mean=(mean[vertices] / 100).astype(np.float32), triangles=number[tri].astype(np.int16), kind=kind.astype(np.int8),
        kinds=np.array(KINDS), identity=np.round(identity / scale[:, None, None]).astype(np.int8), identity_scale=scale,
        moves=(shapes(MOVES) / 100).astype(np.float16), move_names=np.array(MOVES), with_jaw=with_jaw[vertices].astype(np.float16),
        inner_lips=number[INNER_LIPS], outer_lips=number[OUTER_LIPS], lips=number[ids], low_teeth=number[np.intersect1d(vertices, low)],
        landmark_names=np.array(list(LANDMARKS)), landmarks=number[list(LANDMARKS.values())],
        piece_of=np.concatenate([number[p[0]] for p in pieces]).astype(np.int16), piece_n=np.array([len(p[0]) for p in pieces]),
        piece_thick=np.array([p[1] / 100 for p in pieces]), piece_body=np.array([p[2] for p in pieces]),
        piece_what=np.array([names.index(p[3]) for p in pieces]), piece_names=np.array(names),
        flips=np.array([inward, outward]))
    for w in names:
        print(w, 'pieces on head, cheek, jaw:', [sum(p[3] == w and p[2] == b for p in pieces) for b in (HEAD, CHEEK, JAW)])


if __name__ == '__main__':
    main(*sys.argv[1:3])
