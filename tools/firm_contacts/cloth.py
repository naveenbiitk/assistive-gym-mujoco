"""The five tasks' cloth without a person or a robot: how deep it sinks, how it pulls and how it stretches, beside values worked out by hand (hub card #512).

    ASSISTIVE_FRICTION=true python -m tools.firm_contacts.cloth OUT.csv

Every cloth as its task's script has it: weight, mesh, half thickness, friction, contact times, edges, physics step, the port's solver settings and the body's contact numbers.

flat   the cloth lies on a level body: how deep it sinks under its own weight. By hand: g (1 - d) T^2 (with today's numbers 0.05 g T^2)
strap  a strip of it, its edges made unyielding, over a round body (radius 5 cm, and 15 cm), a weight on its lower end (2, 10 or 25 N per m of width), drawn at the other at 5 cm/s: pull over weight, and the depth.
       By hand: a rope, exp(pi x friction); and the depth from the pressure (tension / radius) if every point carried its own share alone: p (1 - d) T^2 / (weight per area)
drawn  a strip drawn out by 25 N per m of width: how far it stretches (%)

``mesh`` 2: squares half as wide, the same weight per area, and edges four times as unyielding, so that the finer cloth stretches as the coarse one does (an edge's stiffness goes with the points' mass too).
"""
import csv
import math
import sys
from multiprocessing import Pool

import mujoco
import numpy as np

from assistive_mujoco.core import contact, scene
from assistive_mujoco.envs.agents.sleeve import CLOTH_CONTACT_BIT, Sleeve
from tools.firm_contacts.contact import firm

# name: weight per area (kg/m^2), mesh along and across (m), half thickness (m), friction, solref of contacts and edges, solimp of the edges, physics step (s), priority of its contact numbers
CLOTHS = {
    'sleeve': dict(rho=Sleeve.AREA_DENSITY, along=Sleeve.LENGTH / (Sleeve.N_ALONG - 1), across=2 * math.pi * 0.0925 / Sleeve.N_AROUND, radius=Sleeve.RADIUS, mu=0.39, T=0.02, edge_T=0.02, edge=(0.98, 0.99), dt=0.005, first=1, flex='cloth/sleeve'),
    'bib': dict(rho=0.42, along=0.05, across=0.05, radius=0.004, mu=0.45, T=0.01, edge_T=0.02, edge=(0.9, 0.95), dt=0.005, first=0, flex='cloth/bib'),
    'blanket': dict(rho=0.32, along=0.1, across=0.1, radius=0.008, mu=0.45, T=0.01, edge_T=0.02, edge=(0.9, 0.95), dt=0.01, first=0, flex='blanket/sheet'),
    'towel': dict(rho=0.45, along=0.1, across=0.1, radius=0.008, mu=0.45, T=0.01, edge_T=0.02, edge=(0.9, 0.95), dt=0.01, first=0, flex='blanket/sheet'),
}
FIELDS = ('cloth', 'test', 'mesh', 'contact', 'step_ms', 'steady_ms', 'body_cm', 'load_n_per_m', 'value', 'by_hand', 'sinks_mean_mm', 'sinks_most_mm', 'sinks_by_hand_mm', 'slides', 'solver_full')


class Piece:
    def __init__(self, name, nx, ny, n, d, start, body=None, load=0.0, draw=None, tie=True, gravity=9.81, unyielding=False):
        c = self.c = CLOTHS[name]
        self.a, self.b, nx, ny = c['along'] / n, c['across'] / n, nx * n, ny * n
        s = scene.new_world(c['dt'], (0, 0, -gravity), name='cloth')
        if body is not None:
            s.worldbody.add_geom(name='human/body', type=body[0], size=body[1], pos=body[2], quat=body[3], contype=1 | CLOTH_CONTACT_BIT, conaffinity=1)
        P = np.array([start(i * self.a, j * self.b) for i in range(nx + 1) for j in range(ny + 1)])
        k = lambda i, j: i * (ny + 1) + j                                                                # noqa: E731
        T = [t for i in range(nx) for j in range(ny) for t in ((k(i, j), k(i + 1, j), k(i + 1, j + 1)), (k(i, j), k(i + 1, j + 1), k(i, j + 1)))]
        flat = np.array([(i * self.a, j * self.b, 0) for i in range(nx + 1) for j in range(ny + 1)])
        self.width, self.mass = ny * self.b, c['rho'] * nx * self.a * ny * self.b
        point = self.mass / len(flat)                                     # as MuJoCo's flexcomp and the sleeve do it: every point the same mass
        self.low, self.high = [k(0, j) for j in range(ny + 1)], [k(nx, j) for j in range(ny + 1)]
        names, w = [], s.worldbody
        hand = w.add_body(name='hand', mocap=True, pos=list(P[self.high].mean(axis=0)))
        for i, p in enumerate(flat):
            q = w.add_body(name='v%d' % i, pos=list(p))
            q.explicitinertial, q.inertia = True, [1e-8] * 3
            q.mass = point + (load * self.width / 9.81 / (ny + 1) if i in self.low else 0.0) + (0.05 / (ny + 1) if i in self.high and tie else 0.0)
            for a, x in zip(np.eye(3), 'xyz'):
                q.add_joint(name='v%d%s' % (i, x), type=mujoco.mjtJoint.mjJNT_SLIDE, axis=list(a))
            names.append(q.name)
        f = s.add_flex(name=c['flex'], dim=2, radius=c['radius'], vertbody=names, elem=np.array(T).ravel().tolist())
        f.vert, f.selfcollide = np.zeros(3 * len(names)).tolist(), int(mujoco.mjtFlexSelf.mjFLEXSELF_NONE)
        f.contype, f.conaffinity, f.priority, f.condim, f.friction, f.solref = 0, CLOTH_CONTACT_BIT, c['first'], 3, [c['mu'], 0.005, 0.0001], [c['T'], 1.0]
        e = s.add_equality(name='edges', type=mujoco.mjtEq.mjEQ_FLEX, objtype=mujoco.mjtObj.mjOBJ_FLEX, name1=f.name)
        give = lambda x: 1 - (1 - x) / n ** 2                                                            # noqa: E731
        e.solref, e.solimp = [c['edge_T'], 1.0], [give(c['edge'][0]), give(c['edge'][1]), 0.001, 0.5, 2.0] if not unyielding else [0.9995, 0.9995, 0.001, 0.5, 2.0]
        if tie:
            for i in self.high:
                q = s.add_equality(name='hold%d' % i, type=mujoco.mjtEq.mjEQ_CONNECT, objtype=mujoco.mjtObj.mjOBJ_BODY, name1=names[i], name2=hand.name)
                q.solref, q.solimp = [0.02, 1.0], [0.99, 0.99, 0.001, 0.5, 2.0]
        self.m = m = s.compile()
        contact.apply(m)
        if d:
            firm(m, d)
        self.d = x = mujoco.MjData(m)
        self.v = np.array([m.body(q).id for q in names])
        self.dof = m.body_dofadr[self.v][:, None] + np.arange(3)
        x.qpos[m.jnt_qposadr[m.body_jntadr[self.v]][:, None] + np.arange(3)] = P - flat
        mujoco.mj_forward(m, x)
        self.holds = [m.equality('hold%d' % i).id for i in self.high] if tie else []
        for i, h in zip(self.high, self.holds):
            m.eq_data[h, :3], m.eq_data[h, 3:6] = 0, P[i] - x.mocap_pos[0]
        self.home, self.full = x.mocap_pos[0].copy(), 0

    def pull(self):
        q, d = np.zeros(self.m.nv), self.d
        k = (d.efc_type == int(mujoco.mjtConstraint.mjCNSTR_EQUALITY)) & np.isin(d.efc_id, self.holds)
        mujoco.mj_mulJacTVec(self.m, d, q, np.where(k, d.efc_force, 0.0))
        return -q[self.dof].sum(axis=0)

    def depth(self):
        """(force times depth, force, the deepest; mm) of the contacts now."""
        d = self.d
        k = np.flatnonzero(d.contact.efc_address[:d.ncon] >= 0)
        deep, f = -1000 * d.contact.dist[k], d.efc_force[d.contact.efc_address[k]]
        return (float((deep * f).sum()), float(f.sum()), float(deep.max())) if len(k) else (0.0, 0.0, 0.0)

    def go(self, seconds, move=None, calm=0.0, read=None):
        out, dt = [], self.m.opt.timestep
        for i in range(round(seconds / dt)):
            if move is not None:
                self.d.mocap_pos[0] = self.home + move(i * dt)
            self.d.qvel[:] *= 1 - calm * dt
            mujoco.mj_step(self.m, self.d)
            self.full += int(self.d.solver_niter[0] >= self.m.opt.iterations)
            if read:
                out.append(read())
        return np.array(out)


def steady(name, n, tension):
    """The largest physics step (s) at which cloth under this tension (N per m) stays quiet, by hand: a wave crosses at most one square a step. The tension's pull sideways is not in MuJoCo's implicit part."""
    c = CLOTHS[name]
    return min(c['along'], c['across']) / n / math.sqrt(tension / c['rho'])


def flat(name, n, d):
    c = CLOTHS[name]
    p = Piece(name, 6, 6, n, d, lambda x, y: (x, y, c['radius']), body=(mujoco.mjtGeom.mjGEOM_BOX, [1, 1, 0.5], [0, 0, -0.5], [1, 0, 0, 0]), tie=False)
    p.go(2.0, calm=5)
    a, b, most = p.depth()
    T = c['T'] if c['first'] else (c['T'] + contact.SOLREF[0]) / 2
    return dict(value=b, by_hand=p.mass * 9.81, sinks_mean_mm=a / b, sinks_most_mm=most, sinks_by_hand_mm=1000 * 9.81 * (1 - (d or 0.95)) * T ** 2, solver_full=p.full)


def strap(name, n, d, r, load, small=True, unyielding=True):
    """The strip hangs over a level cylinder; its loaded end hangs free, the other is drawn straight down."""
    c = CLOTHS[name]
    R, hang, travel = r + c['radius'], 0.10, 0.12
    down = hang + travel + 0.05                                            # the loaded side is longer at the start, by the way it will go
    nx, ny = math.ceil((math.pi * R + down + hang) / c['along']), max(2, round(0.15 / c['across']))

    def start(x, y):
        s = x - down
        if s < 0:
            return (-R, y, s)
        if s < math.pi * R:
            return (-R * math.cos(s / R), y, R * math.sin(s / R))
        return (R, y, -(s - math.pi * R))
    turn = np.zeros(4)
    mujoco.mju_quatZ2Vec(turn, np.array([0.0, 1.0, 0.0]))
    p = Piece(name, nx, ny, n, d, start, body=(mujoco.mjtGeom.mjGEOM_CAPSULE, [r, 1.0, 0], [0, 0, 0], turn), load=load, unyielding=unyielding)
    if small:                                                              # see ``steady``
        p.m.opt.timestep = min(c['dt'], 0.4 * steady(name, n, load * math.exp(math.pi * c['mu'])))
    p.go(1.5, calm=3)
    p.go(travel / 0.05, move=lambda t: np.array([0, 0, -0.05 * t]), read=None if p.full < 0 else (lambda: 0))
    was = p.d.xpos[p.v[p.low]][:, 2].mean()
    q = p.go(0.02 / 0.05, move=lambda t: np.array([0, 0, -travel - 0.05 * t]), read=lambda: (p.pull()[2], *p.depth()))
    z = p.d.xpos[p.v][:, 2].reshape(nx * n + 1, -1).mean(axis=1)
    left, right = p.d.xpos[p.v][:, 0].reshape(nx * n + 1, -1).mean(axis=1) < 0, (z < 0)
    per_row = p.mass / (nx * n + 1) * 9.81
    heavy = load * p.width + per_row * (left & right).sum()                 # what hangs on each side below the axis
    light = per_row * (~left & right).sum() + 0.05 * 9.81
    T = c['T'] if c['first'] else (c['T'] + contact.SOLREF[0]) / 2
    pull = q[:, 0].mean() + light
    slides = (p.d.xpos[p.v[p.low]][:, 2].mean() - was) / 0.02            # 1: the loaded end comes up as fast as the other goes down
    middle = math.sqrt(math.exp(math.pi * c['mu']))                         # the rope's tension half way round
    return dict(step_ms=1000 * p.m.opt.timestep, steady_ms=1000 * steady(name, n, load * math.exp(math.pi * c['mu'])), body_cm=100 * r, load_n_per_m=load, value=pull / heavy, by_hand=math.exp(math.pi * c['mu']), sinks_mean_mm=q[:, 1].sum() / q[:, 2].sum() if q[:, 2].sum() else '', sinks_most_mm=q[:, 3].max(), slides=slides,
                sinks_by_hand_mm=1000 * heavy / p.width * middle / r * (1 - (d or 0.95)) * T ** 2 / c['rho'], solver_full=p.full)


def drawn(name, n, load=25.0):
    c = CLOTHS[name]
    p = Piece(name, 8, 4, n, None, lambda x, y: (0, y, x), load=load)
    p.go(3.0, calm=3)
    z = p.d.xpos[p.v][:, 2]
    return dict(load_n_per_m=load, value=100 * ((z[p.high].mean() - z[p.low].mean()) / (8 * c['along']) - 1), by_hand='', solver_full=p.full)


def one(job):
    name, test, n, d, *more = job
    r = dict(flat=lambda: flat(name, n, d), strap=lambda: strap(name, n, d, *more), drawn=lambda: drawn(name, n))[test]()
    return dict({k: round(v, 4) if isinstance(v, float) else v for k, v in r.items()}, cloth=name, test=test, mesh=n, contact=d or 'today')


def main():
    J = [(c, 'drawn', n, None) for c in CLOTHS for n in (1, 2)] + [(c, 'flat', n, d) for c in CLOTHS for n in (1, 2) for d in (None, 0.999)]
    J += [(c, 'strap', n, d, r, load, small) for c in CLOTHS for r in (0.05, 0.15) for load in (2.0, 10.0, 25.0) for n in (1, 2) for d in (None, 0.999) for small in (True, False)]
    J.sort(key=lambda j: (j[2] if j[1] == 'strap' else 0, -j[5] if j[1] == 'strap' else 0))
    if len(sys.argv) > 2:
        J = [j for j in J if j[1] in sys.argv[2:] or j[0] in sys.argv[2:]]
    with open(sys.argv[1], 'w', newline='') as f, Pool(int(__import__('os').environ.get('WORKERS', 1))) as pool:
        w = csv.DictWriter(f, FIELDS)
        w.writeheader()
        for r in pool.imap(one, J):
            w.writerow(r)
            f.flush()
            print({k: v for k, v in r.items()}, flush=True)


if __name__ == '__main__':
    main()
