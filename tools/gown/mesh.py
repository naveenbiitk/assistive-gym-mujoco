"""The hospital gown of the original Assistive Gym, with fewer points (card 359).

    python -m tools.gown.mesh --edge 0.045          # writes tools/gown/gown.npz; needs pymeshlab, only for this step

The original task loads ``legacy/assistive_gym/envs/assets/clothing/hospitalgown_reduced.obj`` (3,966 points) at scale 1.4 and dresses one arm with it.
The MuJoCo port kept only its left sleeve. Here is the whole gown: 1.15 m wide, 0.9 m long, two short sleeves 0.65 m apart, open at the back.

The gown's own frame: the wearer looks along -y, their left is +x, up is +z. The sleeves point along -y, away from the wearer.
"""
import argparse
import os

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SOURCE = os.path.join(HERE, '..', '..', 'legacy', 'assistive_gym', 'envs', 'assets', 'clothing', 'hospitalgown_reduced.obj')
SCALE, SLEEVE = 1.4, 0.22                    # as the original; m from the cuff to the armhole, as the port's sleeve
FILE = os.path.join(HERE, 'gown.npz')


def turned(v):
    """From the file's frame to the gown's: the sheet stands up, the sleeves point away from the wearer."""
    x, y, z = np.asarray(v).T
    return np.stack([-x, -z, -y], axis=1)


def edges_of(tri):
    e = np.sort(np.concatenate([tri[:, [0, 1]], tri[:, [1, 2]], tri[:, [2, 0]]]), axis=1)
    return np.unique(e, axis=0, return_counts=True)


def loops(tri):
    """The mesh's borders, each an ordered list of points."""
    e, n = edges_of(tri)
    near = {}
    for a, b in e[n == 1]:
        near.setdefault(a, []).append(b)
        near.setdefault(b, []).append(a)
    out, seen = [], set()
    for s in near:
        if s in seen:
            continue
        way, at = [s], s
        seen.add(s)
        while True:
            at = next((b for b in near[at] if b not in seen), None)
            if at is None:
                break
            seen.add(at)
            way.append(at)
        out.append(way)
    return sorted(out, key=len)


def from_cuff(v, tri, cuff):
    """Way along the cloth from the cuff to every point (m), over the edges."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import dijkstra
    e, _ = edges_of(tri)
    w = np.linalg.norm(v[e[:, 0]] - v[e[:, 1]], axis=1)
    g = coo_matrix((w, (e[:, 0], e[:, 1])), shape=(len(v),) * 2)
    return dijkstra(g, directed=False, indices=cuff).min(axis=0)


def ring_at(field, tri, level):
    """The closed line on the mesh where ``field`` is ``level``: rows (a, b, w), the place (1 - w) a + w b, in order round the sleeve."""
    links, at = {}, {}
    for t in tri:
        cut = []
        for a, b in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0])):
            if (field[a] < level) != (field[b] < level):
                a, b = sorted((int(a), int(b)))
                at[a, b] = (level - field[a]) / (field[b] - field[a])
                cut.append((a, b))
        if len(cut) == 2:
            links.setdefault(cut[0], []).append(cut[1])
            links.setdefault(cut[1], []).append(cut[0])
    best, seen = [], set()
    for s in links:
        if s in seen:
            continue
        way, k = [s], s
        seen.add(s)
        while True:
            k = next((b for b in links[k] if b not in seen), None)
            if k is None:
                break
            seen.add(k)
            way.append(k)
        best = max(best, way, key=len)
    return np.array([(a, b, at[a, b]) for a, b in best])


def make(edge):
    import pymeshlab
    ms = pymeshlab.MeshSet()
    ms.load_new_mesh(SOURCE)
    ms.meshing_isotropic_explicit_remeshing(iterations=15, targetlen=pymeshlab.PureValue(edge / SCALE), checksurfdist=False)
    m = ms.current_mesh()
    v, tri = turned(m.vertex_matrix() * SCALE), m.face_matrix().astype(int)
    v[:, 0] -= 0.5 * (v[:, 0].min() + v[:, 0].max())
    out = dict(vertices=v, elements=tri)
    small = loops(tri)[:2]
    for cuff in small:
        side = 'left' if v[cuff, 0].mean() > 0 else 'right'
        far = from_cuff(v, tri, cuff)
        out['cuff_' + side] = np.array(cuff)
        out['far_' + side] = far
        out['ring_' + side] = ring_at(far, tri, SLEEVE / 2)
        out['armhole_' + side] = ring_at(far, tri, SLEEVE)
    out['border'] = np.array(loops(tri)[-1])
    return out


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--edge', type=float, default=0.045)
    p.add_argument('--out', default=FILE)
    a = p.parse_args()
    g = make(a.edge)
    np.savez_compressed(a.out, **g)
    v, tri = g['vertices'], g['elements']
    t = v[tri]
    print('%d points, %d triangles, %.3f m2, size %s' % (len(v), len(tri), 0.5 * np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1).sum(), np.ptp(v, axis=0).round(2)))
    for s in ('left', 'right'):
        for k in ('ring_', 'armhole_'):
            r = g[k + s]
            p3 = v[r[:, 0].astype(int)] * (1 - r[:, 2:]) + v[r[:, 1].astype(int)] * r[:, 2:]
            print(k + s, len(r), 'points, round %.3f m' % np.linalg.norm(p3 - np.roll(p3, 1, axis=0), axis=1).sum(), 'middle', p3.mean(axis=0).round(3), 'low/high z', p3[:, 2].min().round(3), p3[:, 2].max().round(3))


if __name__ == '__main__':
    main()
