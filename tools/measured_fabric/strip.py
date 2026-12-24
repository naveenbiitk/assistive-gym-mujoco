"""The cloth alone, against the measured numbers: a Kawabata test in the simulator (hub card #408).

    python -m tools.measured_fabric.strip            # a table for every fabric

- pull along the threads: a piece 20 cm wide, 5 cm between the clamps, at 490 N/m
- askew: the same piece, one clamp moved sideways under 9.8 N/m of tension, slope between 0.5 and 2.5 degrees
- pull at 45 degrees: a strip 10 cm wide and 20 cm long at 4.9 N/m; the FAST test says stretch in % = 123 / (stiffness askew in N/m)
- hang: a strip over an edge, the length at which its tip hangs 41.5 degrees down, twice the bending length (bending stiffness / weight)^(1/3)
"""
import sys

import mujoco
import numpy as np

from assistive_mujoco.envs.agents.woven import FABRICS, GF_CM_DEG, LOAD, sheet


def square(nx, ny, h):
    """A grid of nx by ny squares along the threads."""
    V = np.array([[i * h, j * h] for i in range(nx + 1) for j in range(ny + 1)])
    k = lambda i, j: i * (ny + 1) + j                                                                    # noqa: E731
    T = []
    for i in range(nx):
        for j in range(ny):
            a, b, c, d = k(i, j), k(i + 1, j), k(i + 1, j + 1), k(i, j + 1)
            T += [[a, b, c], [a, c, d]] if (i + j) % 2 == 0 else [[a, b, d], [b, c, d]]
    return V, np.array(T)


def askew_strip(width, length, h):
    """The same grid turned by 45 degrees and cut to a strip along y: returns the places, the triangles and the places along the threads."""
    n = int(np.ceil((width + length) / h)) + 2
    V, T = square(2 * n, 2 * n, h)
    uv = V - n * h
    P = np.array([uv[:, 0] - uv[:, 1], uv[:, 0] + uv[:, 1]]).T / np.sqrt(2)
    e = 1e-9
    inside = (np.abs(P[:, 0]) <= width / 2 + e) & (np.abs(P[:, 1]) <= length / 2 + e)
    whole = inside[T[0::2]].all(axis=1) & inside[T[1::2]].all(axis=1)         # only whole squares, so that every corner is held
    T = T[np.repeat(whole, 2)]
    used = np.unique(T)
    new = np.full(len(V), -1)
    new[used] = np.arange(len(used))
    return P[used], new[T], uv[used]


def pull(P, T, uv, fabric, fixed, moved, force, gravity=0.0, step=0.01, seconds=6.0, slow=2.0):
    """The clamp ``fixed`` stays, the clamp ``moved`` is one stiff bar without turning, ``force`` acts on it. Returns the bar's way (m) and all places at the end."""
    f = FABRICS[fabric] if isinstance(fabric, str) else fabric
    s = mujoco.MjSpec()
    s.option.timestep, s.option.gravity, s.option.integrator = step, [0, 0, -(gravity or 1.0)], mujoco.mjtIntegrator.mjINT_DISCRETE
    X = np.c_[P, np.zeros(len(P))]
    a = 0.5 * np.abs((P[T[:, 1], 0] - P[T[:, 0], 0]) * (P[T[:, 2], 1] - P[T[:, 0], 1]) - (P[T[:, 1], 1] - P[T[:, 0], 1]) * (P[T[:, 2], 0] - P[T[:, 0], 0]))
    mass = np.zeros(len(P))
    for tri, x in zip(T, a):
        mass[tri] += f['weight'] * x / 3
    names, local = [], X.copy()

    def body(name, at, m):
        b = s.worldbody.add_body(name=name, pos=list(at))
        b.explicitinertial, b.mass, b.inertia = True, m, [1e-8] * 3
        for axis, c in zip(np.eye(3), 'xyz'):
            b.add_joint(name=name + c, type=mujoco.mjtJoint.mjJNT_SLIDE, axis=list(axis))
        return b
    bar = body('bar', X[moved].mean(axis=0), 0.01) if len(moved) else None
    for k in range(len(P)):
        if k in fixed:
            names.append('world')
        elif bar is not None and k in moved:
            names.append('bar')
            local[k] = X[k] - X[moved].mean(axis=0)
        else:
            body('v%d' % k, X[k], mass[k])
            names.append('v%d' % k)
            local[k] = 0
    flex = s.add_flex(name='s', dim=2, radius=0.001, vertbody=names, elem=np.asarray(T).ravel().tolist())
    flex.vert = local.ravel().tolist()
    flex.selfcollide, flex.contype, flex.conaffinity = int(mujoco.mjtFlexSelf.mjFLEXSELF_NONE), 0, 0
    sheet(flex, f, uv)
    m = s.compile()
    d = mujoco.MjData(m)
    mujoco.mj_forward(m, d)
    first = d.flexvert_xpos.copy()
    n = round(seconds / step)
    for i in range(n):
        d.qvel *= 1 - min(1, slow * step)                                # still air
        if bar is not None:
            d.xfrc_applied[m.body('bar').id, :3] = np.asarray(force) * min(1, 2 * (i + 1) / n)
        mujoco.mj_step(m, d)
    if d.warning[mujoco.mjtWarning.mjWARN_BADQACC].number:
        raise RuntimeError('unstable')
    now = d.flexvert_xpos.copy()
    return (now - first)[moved].mean(axis=0) if len(moved) else None, now


def table(fabric, h=0.0125, step=0.01):
    f = FABRICS[fabric] if isinstance(fabric, str) else fabric
    out = {}
    V, T = square(round(0.2 / h), max(1, round(0.05 / h)), h)
    L = V[:, 1].max()
    lo, hi = np.flatnonzero(V[:, 1] < 1e-9), np.flatnonzero(V[:, 1] > L - 1e-9)
    out['stretch at 490 N/m, %'] = 100 * pull(V, T, V, f, lo, hi, [0, LOAD * 0.2, 0], step=step)[0][1] / L, 100 * LOAD / f['along']
    out['stretch at 50 N/m, %'] = 100 * pull(V, T, V, f, lo, hi, [0, 50 * 0.2, 0], step=step)[0][1] / L, 100 * 50 / f['along']
    way = []
    for deg in (0.5, 2.5):                                              # the force that a fabric with this stiffness needs for the angle, tension included
        F = (f['askew'] + 9.8) * np.radians(deg)
        q = pull(V, T, V, f, lo, hi, [F * 0.2, 9.8 * 0.2, 0], step=step)[0]
        way.append((F, np.degrees(np.arctan2(q[0], L + q[1]))))
    out['askew, gf/(cm deg)'] = ((way[1][0] - way[0][0]) / np.radians(way[1][1] - way[0][1]) - 9.8) / GF_CM_DEG, f['askew'] / GF_CM_DEG
    hh = 0.10 / np.sqrt(2) / round(0.10 / np.sqrt(2) / h)
    P, T, uv = askew_strip(0.10, 0.20, hh)
    L = np.ptp(P[:, 1]) - 1.5 * hh
    lo, hi = np.flatnonzero(P[:, 1] < P[:, 1].min() + hh * 0.75), np.flatnonzero(P[:, 1] > P[:, 1].max() - hh * 0.75)
    out['stretch at 45 degrees and 4.9 N/m, %'] = 100 * pull(P, T, uv, f, lo, hi, [0, 4.9 * len(T) / 2 * hh ** 2 / np.ptp(P[:, 1]), 0], step=step)[0][1] / L, 123 / f['askew']
    return out


def hang(fabric, h, step=0.005):
    """The overhang (m) at which the tip is 41.5 degrees below the edge, and what it should be."""
    f = FABRICS[fabric] if isinstance(fabric, str) else fabric
    want = 2 * (f['bend'] / (9.81 * f['weight'])) ** (1 / 3)
    got = []
    for n in range(2, 12):
        V, T = square(3, n + 1, h)
        edge = np.flatnonzero(V[:, 1] < h + 1e-9)
        _, now = pull(V, T, V, f, edge, np.array([], int), None, gravity=9.81, step=step, seconds=3.0)
        tip = now[V[:, 1] > V[:, 1].max() - 1e-9].mean(axis=0)
        got.append((n * h, np.degrees(np.arctan2(-tip[2], tip[1] - h))))
        if got[-1][1] > 41.5:
            break
    x, y = np.array(got).T
    return (float(np.interp(41.5, y, x)) if y[-1] > 41.5 > y[0] else float('nan')), want


if __name__ == '__main__':
    for name in sys.argv[1:] or list(FABRICS):
        for h, step in ((0.025, 0.01), (0.025, 0.005), (0.0125, 0.01)):
            print('%-18s mesh %.1f mm, step %g s: ' % (name, 1000 * h, step) + '; '.join('%s %.2f (measured %.2f)' % (k, *v) for k, v in table(name, h, step).items()), flush=True)
        print('%-18s hang: %.1f cm (measured %.1f)' % (name, *(100 * v for v in hang(name, 0.0075))), flush=True)
