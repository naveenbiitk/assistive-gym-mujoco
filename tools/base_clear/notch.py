"""By arithmetic, without a towel: how much of the chest lies below a towel's edge that leaves the face free, straight or with a cut-out for the neck (card 424).

    ASSISTIVE_BODY=real python -m tools.base_clear.notch 516000-516020 "usual;real;1.6 shaped"
"""
import multiprocessing as mp
import os
import sys

os.environ.setdefault('OMP_NUM_THREADS', '1')

import numpy as np                                                                                       # noqa: E402

SHAPES = {'straight, 4 cm': (0, 0.04), 'straight, 1 cm': (0, 0.01), 'cut 6, 4 cm': (0.06, 0.04), 'cut 10, 4 cm': (0.10, 0.04), 'cut 15, 4 cm': (0.15, 0.04), 'cut 10, 2 cm': (0.10, 0.02), 'cut 15, 2 cm': (0.15, 0.02)}


def one(job):
    from tools.blanket_cover.run import people_of                                                        # noqa: F401
    from tools.thick_bodies.run import scene_of
    name, seed = job
    _, s, p, trunk = scene_of('towel', 'chest', name, 'ideal|bed2', seed)
    a = s.area
    cx, cy = a.face
    x, y = np.broadcast_arrays(a.x[:, None], a.y[None, :])
    out = {}
    for k, (deep, below) in SHAPES.items():
        edge = cy.min() - below + np.interp(np.abs(a.x - cx.mean()), [0.1, 0.2], [0, deep])
        low = y < edge[:, None]
        out[k] = float((a.goal & low).sum() / a.goal.sum()), float((a.head & low).sum() / a.head.sum())
    return name, seed, p.pose, round(float(cx.mean() - a.middle), 2), out


if __name__ == '__main__':
    from tools.blanket_cover.run import people_of
    with mp.get_context('spawn').Pool(3) as pool:
        rows = pool.map(one, [(b, q) for b in sys.argv[2].split(';') for q in people_of(sys.argv[1])])
    for b in sys.argv[2].split(';'):
        v = [r for r in rows if r[0] == b]
        print(b, len(v))
        for k in SHAPES:
            z = np.array([r[4][k] for r in v])
            print('   %-15s at least 92 %% of the chest below it, face free (2 %%): %d; middle %.2f, least %.2f' % (k, ((z[:, 0] >= 0.92) & (z[:, 1] <= 0.02)).sum(), np.median(z[:, 0]), z[:, 0].min()))
        print('   head beside the middle of the chest, cm:', sorted(round(100 * r[3]) for r in v))
