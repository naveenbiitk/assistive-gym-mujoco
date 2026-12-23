"""Measures the simulated person like a tailor: round, wide and long, beside the published middle US adult (card #375).

    python tools/body/measure.py [thickness of the legs, ...]
"""
import os
import sys

import mujoco
import numpy as np
from scipy.spatial import ConvexHull

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from assistive_mujoco.envs.human_creation import BodySize, human_spec                                    # noqa: E402

# middle value of US adults of 20 and over, then of 80 and over: CDC NHSR 10, tables 34, 35, 40, 41. Army 2012 (NC State tables), made
# smaller with the height; ankle: older Army data from a website; knee: only the range 31 to 45 cm is known (NASA)
REAL = {'male': dict(thigh=(53.3, 46.2), knee=None, calf=(39.2, 36.0), ankle=(22.2, None), foot_long=(26.7, None), foot_wide=(10.1, None), hips_wide=(33.9, None)),
        'female': dict(thigh=(51.6, 47.2), knee=None, calf=(37.5, 35.4), ankle=(20.5, None), foot_long=(23.7, None), foot_wide=(9.05, None), hips_wide=(34.4, None))}


def person(gender, size):
    m = human_spec(gender, size).compile()
    d = mujoco.MjData(m)
    mujoco.mj_forward(m, d)
    return m, d


def slice_(m, d, bodies, z, centre):
    """Outline (cm, seen from above) of these bodies at height z, from rays that come in from all sides."""
    ids, out, hit = {m.body(b).id for b in bodies}, [], np.zeros(1, np.int32)
    keep = m.geom_group.copy()
    m.geom_group[:] = [0 if m.geom_bodyid[g] in ids and (m.geom_contype[g] or m.geom_conaffinity[g]) else 5 for g in range(m.ngeom)]
    flat = np.array([1, 0, 0, 0, 0, 0], np.uint8)
    for shift in np.linspace(-0.25, 0.25, 101):
        for a in np.linspace(0, 2 * np.pi, 48, endpoint=False):
            u, v = np.array([np.cos(a), np.sin(a), 0]), np.array([-np.sin(a), np.cos(a), 0])
            p = np.r_[centre, z] - u + v * shift
            t = mujoco.mj_ray(m, d, p, u, flat, 1, -1, hit, None)
            if t >= 0:
                out.append((p + t * u)[:2] * 100)
    m.geom_group[:] = keep
    return np.array(out)


def around(p):
    return ConvexHull(p).area


def measure(gender, size):
    m, d = person(gender, size)
    at = {k: d.xanchor[m.joint('j_right_' + k).id].copy() for k in ('hip_x', 'knee', 'ankle_x')}
    hip, knee, ankle = (at[k] for k in ('hip_x', 'knee', 'ankle_x'))
    down = lambda a, b, u: a + (b - a) * u                                                               # noqa: E731
    leg = ['right_thigh', 'right_shin', 'right_foot']
    r = {}
    for name, u in (('thigh at the crotch', 0.27), ('thigh', 0.5)):
        c = down(hip, knee, u)
        r[name] = around(slice_(m, d, leg[:1], c[2], c[:2]))
    r['knee'] = around(slice_(m, d, leg[:2], knee[2], knee[:2]))
    r['calf'] = max(around(slice_(m, d, leg[1:2], c[2], c[:2])) for c in (down(knee, ankle, u) for u in np.linspace(0.15, 0.45, 7)))
    r['ankle'] = min(around(slice_(m, d, leg[1:2], c[2], c[:2])) for c in (down(knee, ankle, u) for u in np.linspace(0.80, 0.92, 5)))
    g = m.geom('right_foot').id
    if m.geom_type[g] == mujoco.mjtGeom.mjGEOM_MESH:
        k = m.geom_dataid[g]
        V = m.mesh_vert[m.mesh_vertadr[k]:m.mesh_vertadr[k] + m.mesh_vertnum[k]] @ d.geom_xmat[g].reshape(3, 3).T + d.geom_xpos[g]
        lo, hi = V.min(0), V.max(0)
    else:
        q, h = m.geom_size[g][0], np.abs(d.geom_xmat[g].reshape(3, 3)[:, 2]) * m.geom_size[g][1]
        lo, hi = d.geom_xpos[g] - h - q, d.geom_xpos[g] + h + q
    r['foot_long'], r['foot_wide'], r['sole under the ankle'] = 100 * (hi - lo)[1], 100 * (hi - lo)[0], 100 * (ankle - lo)[2]
    S = [slice_(m, d, ['hips', 'right_thigh', 'left_thigh'], z, (0, 0.0)) for z in np.arange(hip[2] - 0.12, hip[2] + 0.10, 0.02)]
    S = [s for s in S if len(s)]
    r['hips_wide'], r['hips deep'], r['hips'] = max(np.ptp(s[:, 0]) for s in S), max(np.ptp(s[:, 1]) for s in S), max(around(s) for s in S)
    x = [slice_(m, d, leg[:1], c[2], c[:2])[:, 0].max() for c in (down(hip, knee, u) for u in (0.3, 0.4, 0.5))]
    r['gap between the thighs'] = -2 * max(x)
    r['share of weight, thigh'] = 100 * m.body('right_thigh').mass[0] / m.body_mass.sum()
    return r


if __name__ == '__main__':
    legs = [float(x) for x in sys.argv[1:]] or [1.0]
    for gender in ('male', 'female'):
        cols = [('tubes', BodySize())] + [('real, legs %g' % k, BodySize(shape='real', legs=k)) for k in legs]
        R = [measure(gender, s) for _, s in cols]
        print('\n%s, cm%26s' % (gender, '') + ''.join('%16s' % n for n, _ in cols) + '%22s' % 'people: 20+, 80+')
        for k in R[0]:
            real = REAL[gender].get(k)
            print('%-34s' % k + ''.join('%16.1f' % r[k] for r in R) + '%22s' % (', '.join('%.1f' % v for v in real if v) if real else ''))
