"""Plain cloth on a body, no person and no robot: does a contact go in as far as the measured bodies do? (hub card #513)

    ASSISTIVE_FRICTION=true python -m tools.skin_contact.plain OUT.csv [test or cloth ...]

flat   the cloth lies on a level body under an even pressure (kPa) that is added as a force, not as weight. mm per kPa
edge   the same, with 100 N per m on one free edge alone (10 N along 10 cm). mm
held   the same edge with the points as the hand holds them: 5 g each. mm
round  the same three on the upper third of a round body of 5 cm radius (flat: 1 kPa towards its axis). There a contact belongs to a triangle, not to a point, and the triangles are chords: they dip into the
       body by up to square^2 / (8 x radius) while their points stay above it. The depth is the mean of the contacts weighted by force for flat cloth, and of the edge's points for the two edges
strap  a strip with unyielding edges over a round body of 5 cm radius, a load on one end, drawn at the other: pull over load against a rope's exp(pi x friction), the depth, and how much the force on the
       body trembles (standard deviation / mean over the last 0.4 s)

``mesh`` 2: squares half as wide, the same weight per area. ``step``: the physics step as a part of the task's own. The cloths are those of card #512's cloth.py (their numbers are copied from there).
Contacts: today; 0.999 (firm, card #512); 0.99; and the kinds of ``skin.BODIES``.
"""
import csv
import math
import os
import sys
import time
from multiprocessing import Pool

import mujoco
import numpy as np

from assistive_mujoco.core import contact, scene
from assistive_mujoco.envs.agents.sleeve import CLOTH_CONTACT_BIT, Sleeve
from tools.skin_contact import spots
from tools.skin_contact.skin import BODIES, TIMES, like_skin

CLOTHS = {
    'sleeve': dict(rho=Sleeve.AREA_DENSITY, along=Sleeve.LENGTH / (Sleeve.N_ALONG - 1), across=2 * math.pi * 0.0925 / Sleeve.N_AROUND, radius=Sleeve.RADIUS, mu=0.39, T=0.02, dt=0.005, first=1, flex='cloth/sleeve'),
    'bib': dict(rho=0.42, along=0.05, across=0.05, radius=0.004, mu=0.45, T=0.01, dt=0.005, first=0, flex='cloth/bib'),
    'blanket': dict(rho=0.32, along=0.1, across=0.1, radius=0.008, mu=0.45, T=0.01, dt=0.01, first=0, flex='blanket/sheet'),
    'towel': dict(rho=0.45, along=0.1, across=0.1, radius=0.008, mu=0.45, T=0.01, dt=0.01, first=0, flex='blanket/sheet'),
}
FIELDS = ('cloth', 'test', 'mesh', 'contact', 'step', 'load', 'depth_mm', 'deepest_mm', 'pull', 'by_hand', 'trembles', 'solver_full', 'seconds')


def set_contact(m, kind):
    """today, a number (both solimp values, as card #512's ``firm``), or a kind of BODIES."""
    contact.apply(m)
    if kind == 'today':
        return
    if kind in BODIES:
        like_skin(m, *BODIES[kind])
        return
    name = mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_FLEX, 0)
    m.flex_solimp[0, :2] = float(kind)
    if name in TIMES:
        m.flex_priority[0], m.flex_solref[0] = 1, (TIMES[name], 1.0)


class Piece:
    def __init__(self, name, nx, ny, n, kind, start, body, step=1.0, heavy=False, tie=False, stiff=False):
        c = self.c = CLOTHS[name]
        a, b, nx, ny = c['along'] / n, c['across'] / n, nx * n, ny * n
        self.a, self.b, self.nx, self.ny, self.width = a, b, nx, ny, ny * b
        s = scene.new_world(c['dt'] * step, (0, 0, -9.81), name='cloth')
        for i, b_ in enumerate(body if isinstance(body, list) else [body]):    # one shape, or a list of them that may lie in each other
            s.worldbody.add_geom(name='human/body' + ('%d' % i if i else ''), type=b_[0], size=b_[1], pos=b_[2], quat=b_[3], contype=1 | CLOTH_CONTACT_BIT, conaffinity=1)
        k = lambda i, j: i * (ny + 1) + j                                                                # noqa: E731
        T = [t for i in range(nx) for j in range(ny) for t in ((k(i, j), k(i + 1, j), k(i + 1, j + 1)), (k(i, j), k(i + 1, j + 1), k(i, j + 1)))]
        flat = np.array([(i * a, j * b, 0) for i in range(nx + 1) for j in range(ny + 1)])
        P = np.array([start(x, y) for x, y, _ in flat])
        self.grid = np.arange(len(flat)).reshape(nx + 1, ny + 1)
        point = c['rho'] * nx * a * ny * b / len(flat)
        first, last = set(self.grid[0].tolist()), self.grid[-1].tolist()
        names, w = [], s.worldbody
        hand = w.add_body(name='hand', mocap=True, pos=list(P[last].mean(axis=0)))
        for i, p in enumerate(flat):
            q = w.add_body(name='v%d' % i, pos=list(p))
            q.explicitinertial, q.inertia, q.mass = True, [1e-8] * 3, 0.005 if heavy and i in first else point
            for axis, x in zip(np.eye(3), 'xyz'):
                q.add_joint(name='v%d%s' % (i, x), type=mujoco.mjtJoint.mjJNT_SLIDE, axis=list(axis))
            names.append(q.name)
        f = s.add_flex(name=c['flex'], dim=2, radius=c['radius'], vertbody=names, elem=np.array(T).ravel().tolist())
        f.vert, f.selfcollide = np.zeros(3 * len(names)).tolist(), int(mujoco.mjtFlexSelf.mjFLEXSELF_NONE)
        f.contype, f.conaffinity, f.priority, f.condim, f.friction, f.solref = 0, CLOTH_CONTACT_BIT, c['first'], 3, [c['mu'], 0.005, 0.0001], [c['T'], 1.0]
        e = s.add_equality(name='edges', type=mujoco.mjtEq.mjEQ_FLEX, objtype=mujoco.mjtObj.mjOBJ_FLEX, name1=f.name)
        q = 1 - 0.02 / n ** 2
        e.solref, e.solimp = [0.02, 1.0], [0.9995, 0.9995, 0.001, 0.5, 2.0] if stiff else [q, q, 0.001, 0.5, 2.0]
        if tie:
            for i in last:
                q = s.add_equality(name='hold%d' % i, type=mujoco.mjtEq.mjEQ_CONNECT, objtype=mujoco.mjtObj.mjOBJ_BODY, name1=names[i], name2=hand.name)
                q.solref, q.solimp = [0.02, 1.0], [0.99, 0.99, 0.001, 0.5, 2.0]
        self.m = m = s.compile()
        set_contact(m, kind)
        self.d = d = mujoco.MjData(m)
        self.v = np.array([m.body(x).id for x in names])
        self.dof = m.body_dofadr[self.v][:, None] + np.arange(3)
        d.qpos[m.jnt_qposadr[m.body_jntadr[self.v]][:, None] + np.arange(3)] = P - flat
        mujoco.mj_forward(m, d)
        self.holds = [m.equality('hold%d' % i).id for i in last] if tie else []
        for i, h in zip(last, self.holds):
            m.eq_data[h, :3], m.eq_data[h, 3:6] = 0, P[i] - d.mocap_pos[0]
        self.home, self.full = d.mocap_pos[0].copy(), 0
        self.known = None
        if 'shared' in kind:                                               # as in the runner: spots.py between setting up the contacts and solving them
            self.known = spots.points(m, *BODIES[kind][:2])

    def step(self):
        if self.known is None:
            mujoco.mj_step(self.m, self.d)
            return
        mujoco.mj_step1(self.m, self.d)
        spots.share(self.m, self.d, self.known)
        mujoco.mj_step2(self.m, self.d)

    def go(self, seconds, move=None, calm=0.0, read=None):
        out, dt = [], self.m.opt.timestep
        for i in range(round(seconds / dt)):
            if move is not None:
                self.d.mocap_pos[0] = self.home + move(i * dt)
            if calm:
                self.d.qvel[:] *= 1 - calm * dt
            self.step()
            self.full += int(self.d.solver_niter[0] >= self.m.opt.iterations)
            if read:
                out.append(read())
        return np.array(out)

    def pressed(self):
        """(force times depth, force, deepest) of the contacts, mm and N."""
        d = self.d
        k = np.flatnonzero(d.contact.efc_address[:d.ncon] >= 0)
        if not len(k):
            return 0.0, 0.0, 0.0
        deep, f = -1000 * d.contact.dist[k], d.efc_force[d.contact.efc_address[k]]
        return float((deep * f).sum()), float(f.sum()), float(deep.max())

    def pull(self):
        q, d = np.zeros(self.m.nv), self.d
        k = (d.efc_type == int(mujoco.mjtConstraint.mjCNSTR_EQUALITY)) & np.isin(d.efc_id, self.holds)
        mujoco.mj_mulJacTVec(self.m, d, q, np.where(k, d.efc_force, 0.0))
        return -q[self.dof].sum(axis=0)[2]


LEVEL = (mujoco.mjtGeom.mjGEOM_BOX, [1, 1, 0.5], [0, 0, -0.5], [1, 0, 0, 0])


def lying(name, n, kind, step, load, test):
    c = CLOTHS[name]
    p = Piece(name, 6, 6, n, kind, lambda x, y: (x, y, c['radius'] - 1e-4), LEVEL, step, heavy=test == 'held')
    if test == 'flat':
        share = np.zeros((p.nx + 1, p.ny + 1))                             # every point's area
        share[:-1, :-1] += 1; share[1:, :-1] += 1; share[:-1, 1:] += 1; share[1:, 1:] += 1                # noqa: E702
        p.d.xfrc_applied[p.v, 2] = -1000 * load * share.ravel() * p.a * p.b / 4
    else:
        length = np.full(p.ny + 1, p.b)
        length[[0, -1]] /= 2
        p.d.xfrc_applied[p.v[p.grid[0]], 2] = -load * length
    full = p.d.xfrc_applied.copy()
    for i in range(50):                                                    # the load comes on in half a second
        p.d.xfrc_applied[:] = full * (i + 1) / 50
        p.go(0.01, calm=5)
    p.go(1.0, calm=5)
    F = p.go(0.3, read=p.pressed)
    z = 1000 * (c['radius'] - p.d.xpos[p.v][:, 2].reshape(p.nx + 1, p.ny + 1))
    inside = z[2 * n:-2 * n, 2 * n:-2 * n].mean() if test == 'flat' else z[0, n:-n].mean()
    return p, dict(depth_mm=inside / load if test == 'flat' else inside, deepest_mm=z.max(), trembles=F[:, 1].std() / F[:, 1].mean())


def round_body(name, n, kind, step, what):
    c, r = CLOTHS[name], 0.05
    R = r + c['radius'] - 1e-4
    turn = np.zeros(4)
    mujoco.mju_quatZ2Vec(turn, np.array([0.0, 1.0, 0.0]))
    nx = max(2, round(math.radians(120) * R / c['along']))
    a = nx * c['along']
    p = Piece(name, nx, 4, n, kind, lambda x, y: (R * math.sin((x - a / 2) / R), y, R * math.cos((x - a / 2) / R)), (mujoco.mjtGeom.mjGEOM_CAPSULE, [r, 1.0, 0], [0, 0, 0], turn), step, heavy=what == 'held')
    N = p.d.xpos[p.v] * [1, 0, 1]
    N /= np.linalg.norm(N, axis=1)[:, None]
    full = np.zeros_like(N)
    if what == 'flat':
        w = lambda k: np.r_[0.5, np.ones(k - 1), 0.5]                                                    # noqa: E731
        full = -1000 * p.a * p.b * np.outer(w(p.nx), w(p.ny)).ravel()[:, None] * N
    else:
        L = np.full(p.ny + 1, p.b)
        L[[0, -1]] /= 2
        full[p.grid[0]] = -100 * L[:, None] * N[p.grid[0]]
    for i in range(50):
        p.d.xfrc_applied[p.v, :3] = full * (i + 1) / 50
        p.go(0.01, calm=20)
    p.go(1.0, calm=20)
    F = p.go(0.3, read=p.pressed)
    z = 1000 * (r + c['radius'] - np.linalg.norm(p.d.xpos[p.v][:, [0, 2]], axis=1)).reshape(p.nx + 1, p.ny + 1)
    return p, dict(depth_mm=F[:, 0].sum() / F[:, 1].sum() if what == 'flat' else z[0, n:-n].mean(), deepest_mm=F[:, 2].max(), trembles=F[:, 1].std() / F[:, 1].mean())


def strap(name, n, kind, step, load):
    c = CLOTHS[name]
    r = 0.05
    R, hang, travel = r + c['radius'], 0.08, 0.10
    down = hang + travel + 0.05
    nx, ny = math.ceil((math.pi * R + down + hang) / c['along']), max(2, round(0.15 / c['across']))

    def start(x, y):
        s = x - down
        return (-R, y, s) if s < 0 else (-R * math.cos(s / R), y, R * math.sin(s / R)) if s < math.pi * R else (R, y, -(s - math.pi * R))
    turn = np.zeros(4)
    mujoco.mju_quatZ2Vec(turn, np.array([0.0, 1.0, 0.0]))
    p = Piece(name, nx, ny, n, kind, start, (mujoco.mjtGeom.mjGEOM_CAPSULE, [r, 1.0, 0], [0, 0, 0], turn), step, tie=True, stiff=True)
    p.d.xfrc_applied[p.v[p.grid[0]], 2] = -load * p.width / (p.ny + 1)
    p.go(1.0, calm=3)
    p.go(travel / 0.05, move=lambda t: np.array([0, 0, -0.05 * t]))
    q = p.go(0.4, move=lambda t: np.array([0, 0, -travel - 0.05 * t]), read=lambda: (p.pull(), *p.pressed()))
    z = p.d.xpos[p.v][:, 2].reshape(p.nx + 1, -1).mean(axis=1)
    x = p.d.xpos[p.v][:, 0].reshape(p.nx + 1, -1).mean(axis=1)
    row = c['rho'] * p.a * p.width * 9.81
    heavy, light = load * p.width + row * ((x < 0) & (z < 0)).sum(), row * ((x > 0) & (z < 0)).sum()
    return p, dict(depth_mm=q[:, 1].sum() / max(1e-9, q[:, 2].sum()), deepest_mm=q[:, 3].max(), pull=(q[:, 0].mean() + light) / heavy, by_hand=math.exp(math.pi * c['mu']), trembles=q[:, 2].std() / q[:, 2].mean())


def one(job):
    name, test, n, kind, step, load = job
    t = time.time()
    with np.errstate(all='ignore'):
        p, r = strap(name, n, kind, step, load) if test == 'strap' else round_body(name, n, kind, step, load) if test == 'round' else lying(name, n, kind, step, load, test)
    r = {k: float('%.4g' % v) for k, v in r.items()}
    return dict(r, cloth=name, test=test, mesh=n, contact=kind, step=step, load=load, solver_full=p.full, seconds=round(time.time() - t, 2))


def jobs():
    kinds = ('today', '0.99', '0.999', 'arm', 'bone', 'leg', 'soft end', 'hard end')
    J = [(c, 'flat', n, k, 1.0, p) for c in CLOTHS for n in (1, 2) for k in kinds for p in (0.5, 5.0)]
    J += [(c, t, n, k, 1.0, 100.0) for c in CLOTHS for t in ('edge', 'held') for n in (1, 2) for k in kinds]
    J += [(c, 'round', n, k, 0.5, what) for c in CLOTHS for n in (1, 2) for k in kinds for what in ('flat', 'edge', 'held')]
    J += [(c, 'strap', n, k, s, l) for c in CLOTHS for n in (1, 2) for k in kinds for s in (1.0, 0.5, 0.25) for l in (5.0, 25.0)]
    return J


def main():
    assert os.environ.get('ASSISTIVE_FRICTION') == 'true'
    J = [j for j in jobs() if len(sys.argv) < 3 or all(a in map(str, j) for a in sys.argv[2:])]
    with open(sys.argv[1], 'w', newline='') as f, Pool(4) as pool:
        w = csv.DictWriter(f, FIELDS)
        w.writeheader()
        for r in pool.imap_unordered(one, J):
            w.writerow(r)
            f.flush()


if __name__ == '__main__':
    main()
