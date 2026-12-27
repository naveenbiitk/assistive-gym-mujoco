"""Is the finer cloth the same cloth? Plain tests without a person or a robot (hub card #508).

    ASSISTIVE_FRICTION=true python -m tools.finer_mesh.cloth OUT.csv 1,2,3,4 [test ...]

Pieces with squares as in the gown (2.75 by 2.9 cm, the diagonals in turn), every triangle cut into n * n, the same cotton, contacts, physics step and solver as in the gown's scene.
along, across, askew: a strip 11 x 23 cm drawn out by 2 % along the threads, 2 % across them, 5 % at 45 degrees to them: N per m of width and stretch.
droop: a strip clamped level, 11.6 cm hanging free: how far its end sinks (cm), beside the elastic line under its own weight; short: 5.8 cm hanging free.
crush: the gown's sleeve standing up, held open at both ends, its upper end comes 8 cm down: the mean and the largest force it holds against that (N).
strap: a strip 8 cm wide over an arm of 5 cm radius with 200 g on one end, drawn at the other at 5 cm/s: its pull over the weight. A rope: exp(0.39 pi) = 3.40. And how deep the cloth sinks into the arm (mm).
"""
import csv
import os
import sys
import time
from multiprocessing import Pool

import mujoco
import numpy as np

from assistive_mujoco.envs.agents.sleeve import CLOTH_CONTACT_BIT, Sleeve
from assistive_mujoco.envs.agents.woven import FABRICS, sheet
from tools.cotton_gown import pattern
from tools.finer_mesh.mesh import between, cut

A, B, STEP = 0.0275, 0.029, 0.005
SOLIMP = [0.9, 0.95, 0.001, 0.5, 2.0]                        # MuJoCo's usual contacts, as in the gown's runs; HARD (environment): the first two numbers
if os.environ.get('HARD'):
    SOLIMP[:2] = [float(os.environ['HARD'])] * 2


def strip(nx, ny, n, turn=0.0):
    """Points (x along, y across), triangles, threads, and the rows' ends."""
    V = [(i * B, j * A, 0.0) for i in range(nx + 1) for j in range(ny + 1)]
    k = lambda i, j: i * (ny + 1) + j                                                                    # noqa: E731
    T = []
    for i in range(nx):
        for j in range(ny):
            q = [k(i, j), k(i + 1, j), k(i + 1, j + 1), k(i, j + 1)]
            T += [[q[0], q[1], q[2]], [q[0], q[2], q[3]]] if (i + j) % 2 else [[q[0], q[1], q[3]], [q[1], q[2], q[3]]]
    V, c, s = np.array(V), np.cos(turn), np.sin(turn)
    uv = V[:, :2] @ np.array([[c, -s], [s, c]])
    return cut(V, T, uv[np.array(T)], n)


class Cloth:
    """A piece of the gown's cotton. ``hold``: name: points that one hand holds; ``bodies``: capsules (from, to, radius)."""

    def __init__(self, V, T, UV, hold, bodies=(), start=None, extra=None):
        spec = mujoco.MjSpec()
        o = spec.option
        o.timestep, o.gravity, o.integrator = STEP, [0, 0, -9.81], mujoco.mjtIntegrator.mjINT_DISCRETE
        o.solver, o.iterations, o.cone, o.impratio = mujoco.mjtSolver.mjSOL_CG, 1000, mujoco.mjtCone.mjCONE_ELLIPTIC, 100.0
        spec.memory = 2 ** 28
        w, start = spec.worldbody, V if start is None else start
        for a, b, r in bodies:
            w.add_geom(type=mujoco.mjtGeom.mjGEOM_CAPSULE, fromto=[*a, *b], size=[r, 0, 0], contype=CLOTH_CONTACT_BIT, conaffinity=0)
        area = 0.5 * np.linalg.norm(np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]), axis=1)
        mass = np.zeros(len(V))
        for j in range(3):
            np.add.at(mass, T[:, j], FABRICS['cotton']['weight'] * area / 3)
        self.cloth_kg = float(mass.sum())
        for ks, kg in (extra or {}).items():
            mass[list(ks)] += kg / len(ks)
        names, of = [], {k: h for h, ks in hold.items() for k in ks}
        for h in hold:
            w.add_body(name=h, mocap=True, pos=[0, 0, 0])
        for k, p in enumerate(V):
            b = w.add_body(name='v%d' % k, pos=list(p))
            b.explicitinertial, b.mass, b.inertia = True, max(mass[k], 0.02 / len(hold[of[k]])) if k in of else float(mass[k]), [1e-8] * 3
            for a, c in zip(np.eye(3), 'xyz'):
                b.add_joint(name='v%d%s' % (k, c), type=mujoco.mjtJoint.mjJNT_SLIDE, axis=list(a))
            names.append(b.name)
        f = spec.add_flex(name='cloth', dim=2, radius=Sleeve.RADIUS, vertbody=names, elem=T.ravel().tolist())
        f.vert, f.selfcollide = np.zeros(3 * len(names)).tolist(), int(mujoco.mjtFlexSelf.mjFLEXSELF_NONE)
        f.contype, f.conaffinity, f.priority, f.condim = 0, CLOTH_CONTACT_BIT, 1, 3
        f.friction, f.solref, f.solimp = [Sleeve.FRICTION, 0.005, 0.0001], list(Sleeve.SOLREF), SOLIMP
        sheet(f, 'cotton', UV.reshape(-1, 2))
        f.elemtexcoord = np.arange(3 * len(T)).tolist()
        for k, h in of.items():
            q = spec.add_equality(name='hold%d' % k, type=mujoco.mjtEq.mjEQ_CONNECT, objtype=mujoco.mjtObj.mjOBJ_BODY, name1=names[k], name2=h)
            q.solref, q.solimp, q.data = list(Sleeve.EDGE_SOLREF), list(Sleeve.EDGE_SOLIMP), np.zeros(len(q.data))
        self.m = m = spec.compile()
        self.d = d = mujoco.MjData(m)
        d.qpos[m.jnt_qposadr[m.body_jntadr[[m.body(x).id for x in names]]][:, None] + np.arange(3)] = start - V
        mujoco.mj_forward(m, d)
        self.eq = {h: [] for h in hold}
        for k, h in of.items():
            e = m.equality('hold%d' % k).id
            m.eq_data[e, :3], m.eq_data[e, 3:6] = 0, start[k]
            self.eq[h].append(e)
        self.hand = {h: int(m.body_mocapid[m.body(h).id]) for h in hold}
        self.vb = np.array([m.body(x).id for x in names])
        self.dof = m.body_dofadr[self.vb][:, None] + np.arange(3)

    def force(self, h):
        """What the cloth pulls this hand with (N)."""
        m, d, q = self.m, self.d, np.zeros(self.m.nv)
        k = (d.efc_type == int(mujoco.mjtConstraint.mjCNSTR_EQUALITY)) & np.isin(d.efc_id, self.eq[h])
        mujoco.mj_mulJacTVec(m, d, q, np.where(k, d.efc_force, 0.0))
        return -q[self.dof].sum(axis=0)

    def go(self, seconds, move=None, calm=0.0, read=None):
        out = []
        for i in range(round(seconds / STEP)):
            t = (i + 1) * STEP
            for h, p in (move(t) if move else {}).items():
                self.d.mocap_pos[self.hand[h]] = p
            self.d.qvel[:] *= 1 - calm * STEP
            mujoco.mj_step(self.m, self.d)
            if read:
                out.append(read(t))
        return np.array(out)

    @property
    def x(self):
        return self.d.xpos[self.vb]


def drawn(n, turn, stretch, nx=8, ny=4):
    """N per m of width."""
    V, T, UV, _ = strip(nx, ny, n, turn)
    long = nx * B
    c = Cloth(V, T, UV, dict(a=np.flatnonzero(V[:, 0] < 1e-9), b=np.flatnonzero(V[:, 0] > long - 1e-9)))
    c.m.opt.gravity[:] = 0
    c.go(1.0, lambda t: dict(b=[stretch * long * min(1.0, t / 0.8), 0, 0]), calm=4)
    r = c.go(1.0, calm=8, read=lambda t: c.force('b'))[-40:].mean(axis=0)
    a, b = V[:, 0] < 1e-9, V[:, 0] > long - 1e-9            # the hands give a little: by the cloth's own stretch
    return dict(value=-r[0] / (ny * A) / ((c.x[b, 0].mean() - c.x[a, 0].mean()) / long - 1), theory='')


def droop(n, free=4):
    nx, ny = 2 + free, 4
    V, T, UV, _ = strip(nx, ny, n)
    c = Cloth(V, T, UV, dict(a=np.flatnonzero(V[:, 0] < 2 * B + 1e-9)))
    c.go(6.0, calm=3)
    end = V[:, 0] > nx * B - 1e-9
    f = FABRICS['cotton']
    from scipy.integrate import solve_bvp
    long, k = free * B, f['weight'] * 9.81 / f['bend']
    x = np.linspace(0, long, 200)
    s = solve_bvp(lambda x, y: np.vstack([y[1], -k * (long - x) * np.cos(y[0])]), lambda a, b: np.array([a[0], b[1]]), x, np.vstack([1.5 * np.tanh(3 * x / long), 40 * (1 - x / long)]), max_nodes=100000)
    return dict(value=-100 * c.x[end, 2].mean(), theory=100 * np.trapezoid(np.sin(s.sol(x)[0]), x), reach=100 * (c.x[end, 0].mean() - 2 * B), reach_theory=100 * np.trapezoid(np.cos(s.sol(x)[0]), x))


def crush(n, way=0.08):
    r0, r1, long, N, R = pattern.BASE, pattern.CUFF, pattern.LENGTH, pattern.AROUND, pattern.RINGS
    a, V, T, UV, w = 2 * np.pi * np.arange(N) / N, [], [], [], np.pi * (r0 + r1)
    for r in range(R):
        q = r0 + (r1 - r0) * r / (R - 1)
        V += [(q * np.cos(x), q * np.sin(x), long * r / (R - 1)) for x in a]
    for r in range(R - 1):
        for j in range(N):
            k = [(r, j), (r, j + 1), (r + 1, j + 1), (r + 1, j)]
            for t in ((0, 1, 2), (0, 2, 3)) if (r + j) % 2 else ((0, 1, 3), (1, 2, 3)):
                T.append([k[i][0] * N + k[i][1] % N for i in t])
                UV.append([(k[i][1] / N * w, k[i][0] / (R - 1) * long) for i in t])
    V, T, UV, of = cut(np.array(V), np.array(T), np.array(UV), n)
    ends = [np.flatnonzero(abs(V[:, 2] - z) < 1e-9) for z in (0, long)]
    rng = np.random.default_rng(508)
    c = Cloth(V, T, UV, dict(a=ends[0], b=ends[1]), start=V + 0.0005 * rng.standard_normal(V.shape))
    c.go(0.5, calm=4)
    tare = c.go(0.3, calm=4, read=lambda t: c.force('b')).mean(axis=0)
    f = c.go(way / 0.05, lambda t: dict(b=[0, 0, -0.05 * t]), read=lambda t: c.force('b'))[:, 2] - tare[2]
    return dict(value=f[len(f) // 4:].mean(), theory='', most=f.max())


def strap(n, load=0.2, speed=0.05):
    nx, ny, r = 20, 3, 0.05
    V, T, UV, _ = strip(nx, ny, n)
    bow = np.pi * (r + Sleeve.RADIUS)
    x, start = V[:, 0] - 3.2 * B, V.copy()                    # 3.2 squares hang on the load's side, the rest where it is drawn
    a = np.clip(x, 0, bow) / (r + Sleeve.RADIUS)
    start[:, 0] = -(r + Sleeve.RADIUS + 0.0005) * np.cos(a)
    start[:, 2] = 1 + (r + Sleeve.RADIUS + 0.0005) * np.sin(a) + np.minimum(x, 0) - np.maximum(x - bow, 0)
    start[:, 1] = V[:, 1] - 1.5 * A
    lo, hi = np.flatnonzero(V[:, 0] < 1e-9), np.flatnonzero(V[:, 0] > nx * B - 1e-9)
    # the load's end slides up as the other one goes down: it starts low
    c = Cloth(V, T, UV, dict(b=hi), bodies=[((0, -0.3, 1), (0, 0.3, 1), r)], start=start, extra={tuple(lo): load})
    c.go(1.0, calm=6)
    out = c.go(1.6, lambda t: dict(b=[0, 0, -speed * t]), read=lambda t: (c.force('b')[2], -1000 * c.d.contact.dist[:c.d.ncon].min() if c.d.ncon else 0, c.d.ncon))
    k = out[-160:]
    own = c.cloth_kg / nx                                    # what of the strip itself hangs on either side, at the middle of the reading
    side = 3.2 - speed * 1.2 / B, nx - bow / B - 3.2 + speed * 1.2 / B
    return dict(value=(k[:, 0].mean() / 9.81 - own * side[1]) / (load + own * side[0]), theory=np.exp(Sleeve.FRICTION * np.pi), sinks_mm=np.median(k[:, 1]), contacts=k[:, 2].mean())


TESTS = dict(along=lambda n: drawn(n, 0.0, 0.02), across=lambda n: drawn(n, np.pi / 2, 0.02), askew=lambda n: drawn(n, np.pi / 4, 0.05), droop=droop, short=lambda n: droop(n, 2), crush=crush, strap=strap)


def one(job):
    name, n = job
    t = time.time()
    r = TESTS[name](n)
    return [name, n, '%.3f' % r.pop('value'), r['theory'] if r['theory'] == '' else '%.3f' % r['theory'], ' '.join('%s=%.2f' % x for x in r.items() if x[0] != 'theory'), '%.0f' % (time.time() - t)]


def main():
    assert os.environ.get('ASSISTIVE_FRICTION') == 'true'
    out, ns, names = sys.argv[1], [int(x) for x in sys.argv[2].split(',')], sys.argv[3:] or list(TESTS)
    new = not os.path.exists(out)
    with open(out, 'a', newline='') as f, Pool(4) as pool:
        w = csv.writer(f, lineterminator='\n')
        if new:
            w.writerow(['test', 'mesh', 'value', 'theory', 'more', 'seconds'])
        for row in pool.imap_unordered(one, [(t, n) for n in ns for t in names]):
            w.writerow(row)
            f.flush()
            print(*row, flush=True)


if __name__ == '__main__':
    main()
