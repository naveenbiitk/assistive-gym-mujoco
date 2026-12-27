"""Does an arm stick in the cloth when a run is over (hub card #508)? An arm that went in through the armhole crosses no triangle of the gown with its middle line; one that was pushed through the cloth does.

    python -m tools.finer_mesh.through_cloth ENDS-FOLDER ...        # the npz files that ``ENDS`` makes dress.py write
"""
import glob
import os
import sys

import numpy as np

from tools.cotton_gown import pattern
from tools.cotton_gown.scene import FAR, SIDES
from tools.finer_mesh.mesh import cut


def crossings(a, b, V, T):
    """How many triangles the piece from a to b goes through."""
    p, e, f, d = V[T[:, 0]], V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]], b - a
    h = np.cross(d, f)
    det = (e * h).sum(1)
    ok = abs(det) > 1e-14
    s, det = a - p, np.where(ok, det, 1.0)
    u, q = (s * h).sum(1) / det, np.cross(s, e)
    v, t = q @ d / det, (f * q).sum(1) / det
    return int((ok & (u >= 0) & (v >= 0) & (u + v <= 1) & (t >= 0) & (t <= 1)).sum())


def look(file):
    z = np.load(file)
    w, x = float(z['wide']), z['cloth']
    g = pattern.make(w, float(z['front']) or None, float(z['cuff']) or None, back=float(z['rear']) or None)
    V, T = g['vertices'], g['elements']
    n = next(k for k in (1, 2, 3, 4) if len(V if k == 1 else cut(V, T, g['uv'], k)[0]) == len(x))
    if n > 1:
        V, T, *_ = cut(V, T, g['uv'], n)
    at = {str(b).split('/')[-1]: p for b, p in zip(z['bodies'], z['pos'])}
    out = []
    for s in SIDES:
        shoulder, elbow, wrist = at[s + '_upperarm'], at[s + '_forearm'], at[s + '_hand']
        tip = wrist + 0.10 * (wrist - elbow) / np.linalg.norm(wrist - elbow)
        out.append(sum(crossings(a, b, V + FAR + x, T) for a, b in ((shoulder, elbow), (elbow, wrist), (wrist, tip))))
    return n, out


def main():
    for folder in sys.argv[1:]:
        R = {f: look(f) for f in sorted(glob.glob(os.path.join(folder, '*.npz')))}
        for n in sorted({r[0] for r in R.values()}):
            v = {os.path.basename(f)[:6]: r[1] for f, r in R.items() if r[0] == n}
            bad = {k: c for k, c in v.items() if max(c)}
            print('%s, cut in %d: %d people, an arm crosses the cloth for %d: %s' % (folder, n * n, len(v), len(bad), bad))


if __name__ == '__main__':
    main()
