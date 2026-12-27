"""Our cotton gown in the set-up of Georgia Tech's real dressing recordings (hub card #477).

A plate, 12 cm across and 8 cm along the pull, holds the gown at the top of one shoulder, above the sleeve (Kapusta et al., RO-MAN 2016). A linear track draws it at 0.1 m/s along the
forearm, from in front of the fist to beyond the elbow. The arm is still: forearm level and in line with the track, upper arm level and square to it. What is written down is how hard
the gown pulls on the plate, less what it pulled with at the start. The robot stops at 10 N.

Known: the plate, the track, the start (0.44 m before the upper arm), the stop, the lengths from the elbow's inside to the end of the fist (0.288 to 0.35 m), the real gown's weight (about 250 g)
and length (1.32 m). From the authors' own simulation (config.ini and gownSimulator in gt-rad/learning-forces 3047ed5): the arm's radii, the plate's height over the arm.
Not known: each person's arm, how the gown hung, what it was made of.

Axes: the forearm points to +x and the plate moves to -x, +z is up, the person's shoulder is to +y.
"""
import mujoco
import numpy as np

from assistive_mujoco.envs.agents.sleeve import CLOTH_CONTACT_BIT, Sleeve
from assistive_mujoco.envs.agents.woven import FABRICS, sheet
from tools.cotton_gown import pattern

AXIS = 1.0                                                   # m: height of the arm's middle line
FIST, WRIST, ELBOW, SHOULDER = 0.05, 0.0365, 0.05, 0.075     # m: radii
FOREARM, UPPER = 0.31, 0.32                                  # m: from the wrist's ball to the elbow's (as long as from the elbow's inside to the end of the fist), and on to the shoulder's
ABOVE = {'on': 0.1185, 'beside': 0.3085, 'caught': 0.2415}   # m: the plate over the arm's middle line when the sleeve goes on, when the hand passes under it, and between the two
START, ELBOW_X = 0.17, -0.36                                 # m: the plate's middle at the start, and the elbow, so that the plate's front edge starts 0.44 m before the upper arm, as in the real set-up
SPEED, STOP, TRAVEL = 0.10, 10.0, 0.75                       # m/s; N; m
STEP = 0.005                                                 # s
ALONG, ACROSS = 2, 2                                         # squares of the gown (about 2.5 by 2.9 cm) that the plate holds: up the shoulder seam from the armhole, and to each side; and one ring of the sleeve

BASE = dict(where='on', fabric='cotton', wide=1.0, long=0.0, friction=Sleeve.FRICTION, weight=0.0, along=0.0, askew=0.0, bend=0.0, damping=0.01, radius=Sleeve.RADIUS,
            forearm=FOREARM, thick=1.0, up=0.0, side=0.0, ahead=0.0, speed=SPEED, nudge=0.0, seed=0, step=STEP, settle=3.5, solref=0.02, cuff=0.0, fine=0, seam=0.0, hole=0.0)


def finer(g):
    """The same gown with every triangle cut in four."""
    V, T, UV, what, of, between = list(g['vertices']), [], [], list(g['what']), {}, dict(g.get('between', {}))

    def middle(a, b):
        k = (min(a, b), max(a, b))
        if k not in of:
            of[k] = len(V)
            V.append(0.5 * (g['vertices'][a] + g['vertices'][b]))
            what.append(what[k[0]] + '+' + what[k[1]])
            between[of[k]] = k
        return of[k]
    for t, uv in zip(g['elements'], g['uv']):
        a, b, c = (int(x) for x in t)
        ab, bc, ca, p, q, r = middle(a, b), middle(b, c), middle(c, a), 0.5 * (uv[0] + uv[1]), 0.5 * (uv[1] + uv[2]), 0.5 * (uv[2] + uv[0])
        T += [[a, ab, ca], [ab, b, bc], [ca, bc, c], [ab, bc, ca]]
        UV += [[uv[0], p, r], [p, uv[1], q], [r, q, uv[2]], [p, q, r]]
    return dict(g, vertices=np.array(V), elements=np.array(T), uv=np.array(UV), what=what, between=between)


class Pull:
    """One gown on the plate, one arm."""

    def __init__(self, **way):
        self.v = v = dict(BASE, **way)
        unknown = set(way) - set(BASE)
        assert not unknown, unknown
        cut = {k: getattr(pattern, k) for k in ('LONG', 'LOWER', 'SEAM', 'CORNER', 'BASE')}
        try:
            if v['long']:                                    # the gown's length, shoulder to hem, with rows as far apart as before
                pattern.LONG = v['long']
                pattern.LOWER = 1 + round((v['long'] - np.pi * pattern.BASE) / (cut['LONG'] - np.pi * pattern.BASE) * (cut['LOWER'] - 1))
            if v['seam']:                                    # the shoulder seam, from the armhole to the neck
                pattern.SEAM, pattern.CORNER = v['seam'], v['seam'] + cut['CORNER'] - cut['SEAM']
            pattern.BASE = v['hole'] or cut['BASE']          # the armhole's radius
            self.gown = g = pattern.make(v['wide'], cuff=v['cuff'] or pattern.CUFF * v['wide'])
            self.squares = 2 * np.pi * pattern.BASE * v['wide'] / pattern.AROUND, pattern.SEAM / 4
        finally:
            for k, x in cut.items():
                setattr(pattern, k, x)
        for _ in range(v['fine']):
            self.gown = g = finer(g)
        fabric = dict(FABRICS[v['fabric']])
        fabric.update({k: v[k] for k in ('weight', 'along', 'askew', 'bend') if v[k]}, damping=v['damping'])
        self.fabric, self.flat, tri = fabric, g['vertices'], g['elements']
        area = pattern.areas(g)
        self.mass = np.zeros(len(self.flat))
        for k in range(3):
            np.add.at(self.mass, tri[:, k], fabric['weight'] * area / 3)
        self.what = {n: k for k, n in enumerate(g['what'])}
        self.held = self.on_plate()
        for n, k in list(self.what.items()):                 # the points between two that the plate holds, on a finer mesh
            if '+' in n:
                a, b = g['between'][k]
                if a in self.held and b in self.held:
                    self.held[k] = 0.5 * (self.held[a] + self.held[b])
        self.build(tri, g['uv'])

    def on_plate(self):
        """The points under the plate, and where on it: laid flat, x from the armhole's seam out along the sleeve, y towards the front. The right sleeve."""
        w, out, half = self.what, {}, pattern.AROUND
        arc, up = self.squares
        for j in range(-ACROSS, ACROSS + 1):
            for r in (0, 1):
                out[w['right sleeve %d %d' % (r, j % half)]] = (r * pattern.LENGTH / (pattern.RINGS - 1), -j * arc)        # the back is j > 0
            for c in range(1, 1 + max(1, round(ALONG * pattern.SEAM / 4 / up))):
                name = 'right shoulder %d' % c if j == 0 else 'right %s %d %d' % ('back' if j > 0 else 'front', abs(j), c)
                out[w[name]] = (-c * up, -j * arc)
        xy = np.array(list(out.values()))
        mid = 0.5 * (xy.min(axis=0) + xy.max(axis=0))
        self.plate = np.ptp(xy, axis=0)
        return {k: np.array([*(p - mid), 0.0]) for k, p in zip(out, xy)}

    def build(self, tri, uv):
        v, spec = self.v, mujoco.MjSpec()
        o = spec.option
        o.timestep, o.gravity, o.integrator = v['step'], [0, 0, -9.81], mujoco.mjtIntegrator.mjINT_DISCRETE
        o.solver, o.iterations, o.cone, o.impratio = mujoco.mjtSolver.mjSOL_CG, 1000, mujoco.mjtCone.mjCONE_ELLIPTIC, 100.0       # as card #425's script, true friction (card #381)
        spec.memory = 2 ** 29
        w = spec.worldbody
        arm = w.add_body(name='arm')
        elbow, self.arm_x = ELBOW_X, (ELBOW_X, ELBOW_X + v['forearm'])
        fist = elbow + v['forearm']
        ball, stick = mujoco.mjtGeom.mjGEOM_SPHERE, mujoco.mjtGeom.mjGEOM_CAPSULE
        look = dict(contype=CLOTH_CONTACT_BIT, conaffinity=0, rgba=[0.85, 0.65, 0.5, 1])

        def limb(name, a, b, ra, rb, n):                     # a limb that gets thicker: short capsules
            a, b = np.array(a), np.array(b)
            for k in range(n):
                arm.add_geom(name='%s%d' % (name, k), type=stick, fromto=[*(a + (b - a) * k / n), *(a + (b - a) * (k + 1) / n)], size=[v['thick'] * (ra + (rb - ra) * (k + 0.5) / n), 0, 0], **look)
        arm.add_geom(name='fist', type=ball, pos=[fist, 0, AXIS], size=[v['thick'] * FIST, 0, 0], **look)
        limb('forearm', (fist, 0, AXIS), (elbow, 0, AXIS), WRIST, ELBOW, 4)
        limb('upper', (elbow, 0, AXIS), (elbow, UPPER, AXIS), ELBOW, SHOULDER, 4)
        self.home = np.array([START + v['ahead'], v['side'], AXIS + ABOVE[v['where']] + v['up']])
        w.add_body(name='plate', mocap=True, pos=list(self.home)).add_geom(type=mujoco.mjtGeom.mjGEOM_BOX, size=[*(self.plate / 2), 0.003], contype=0, conaffinity=0, rgba=[0.2, 0.2, 0.25, 1])
        rng, far = np.random.default_rng(v['seed']), self.start()
        far = far + v['nudge'] * rng.standard_normal(far.shape)
        names = []
        for k, p in enumerate(far):
            b = w.add_body(name='v%d' % k, pos=list(p))
            b.explicitinertial, b.mass, b.inertia = True, 12 * Sleeve.HOLD_MASS / len(self.held) if k in self.held else float(self.mass[k]), [1e-8] * 3
            for a, c in zip(np.eye(3), 'xyz'):
                b.add_joint(name='v%d%s' % (k, c), type=mujoco.mjtJoint.mjJNT_SLIDE, axis=list(a))
            names.append(b.name)
        f = spec.add_flex(name='cloth', dim=2, radius=v['radius'], vertbody=names, elem=tri.ravel().tolist())
        f.vert = np.zeros(3 * len(names)).tolist()
        f.selfcollide = int(mujoco.mjtFlexSelf.mjFLEXSELF_NONE)
        f.contype, f.conaffinity, f.priority, f.condim = 0, CLOTH_CONTACT_BIT, 1, 3
        f.friction, f.solref, f.rgba = [v['friction'], 0.005, 0.0001], [v['solref'], 1.0], [0.55, 0.76, 0.86, 1]
        flat = uv.reshape(-1, 2)
        sheet(f, self.fabric, flat)
        f.elemtexcoord = np.arange(len(flat)).tolist()
        for k, p in self.held.items():
            q = spec.add_equality(name='hold%d' % k, type=mujoco.mjtEq.mjEQ_CONNECT, objtype=mujoco.mjtObj.mjOBJ_BODY, name1=names[k], name2='plate')
            q.solref, q.solimp, q.data = list(Sleeve.EDGE_SOLREF), list(Sleeve.EDGE_SOLIMP), np.zeros(len(q.data))
        self.m = m = spec.compile()
        self.d = d = mujoco.MjData(m)
        self.first = {}
        mujoco.mj_forward(m, d)
        for k, p in self.held.items():
            e = m.equality('hold%d' % k).id
            m.eq_data[e, :3], m.eq_data[e, 3:6] = 0, d.xpos[m.body('v%d' % k).id] - self.home
            self.first[e] = (m.eq_data[e, 3:6].copy(), p)
        self.eq = np.array(list(self.first))
        self.vb = np.array([m.body('v%d' % k).id for k in range(len(names))])
        self.dof = m.body_dofadr[self.vb][:, None] + np.arange(3)
        self.arm_geoms = [g for g in range(m.ngeom) if m.geom_bodyid[g] == m.body('arm').id]
        self.weight = 9.81 * float(m.body_mass[self.vb].sum())

    def start(self):
        """The gown as cut, hung by the right shoulder: turned so that the right sleeve points along the forearm to the hand and the front lies towards the person's shoulder."""
        mid = np.mean([self.flat[k] for k in self.held], axis=0)
        return self.home + (self.flat - [mid[0], 0, 0]) * [-1, -1, 1]

    def through(self):
        """How many of the sleeve's nine rings the arm goes through, from the armhole (first number: is it through the armhole's ring) to the cuff."""
        p, out = self.d.xpos[self.vb], []
        for ring in self.gown['sleeve_right'].astype(int):
            q = p[ring] - [0, 0, AXIS]
            a = np.arctan2(q[:, 2], q[:, 1])
            turn = (np.diff(np.append(a, a[0])) + np.pi) % (2 * np.pi) - np.pi
            out.append(abs(turn.sum()) > np.pi and self.arm_x[0] - 0.05 < q[:, 0].mean() < self.arm_x[1] + 0.05)
        return out

    # ---------------------------------------------------------------- the run
    def grip(self):
        """The force of the gown on the plate (N), x, y, z."""
        m, d = self.m, self.d
        k = (d.efc_type == int(mujoco.mjtConstraint.mjCNSTR_EQUALITY)) & np.isin(d.efc_id, self.eq)
        rows, q = np.where(k, d.efc_force, 0.0), np.zeros(m.nv)
        mujoco.mj_mulJacTVec(m, d, q, rows)
        return -q[self.dof].sum(axis=0)

    def touch(self):
        """All presses of the cloth on the arm added up (N), and the number of contacts."""
        m, d, f, s = self.m, self.d, np.zeros(6), 0.0
        for i in range(d.ncon):
            mujoco.mj_contactForce(m, d, i, f)
            s += np.linalg.norm(f[:3])
        return s, d.ncon

    def hang(self, look=None):
        """The gown is taken by the plate and hangs until it is still. Meanwhile somebody opens it, front to one side and back to the other, as for a person: the arm's way in is free."""
        m, d, v = self.m, self.d, self.v
        m.geom_contype[self.arm_geoms] = 0
        n, reads = round(v['settle'] / v['step']), []
        rows = np.array([np.mean([('front' in q or q.startswith('left')) - 1.0 * q.startswith('right back') for q in n_.split('+')]) for n_ in self.gown['what']])
        for i in range(n):
            t = i * v['step']
            x = min(1.0, t / 0.5)
            for e, (a, b) in self.first.items():
                m.eq_data[e, 3:6] = a + (b - a) * x
            open_ = 1.0 if t < 1.2 else max(0.0, 1 - (t - 1.2) / 0.5)
            d.xfrc_applied[self.vb, 1] = 12.0 * open_ * rows * m.body_mass[self.vb]
            d.qvel[:] *= 1 - (4 if t < v['settle'] - 0.5 else 1) * v['step']
            mujoco.mj_step(m, d)
            if i >= n - round(0.3 / v['step']):
                reads.append(self.grip())
            if look:
                look(self, 'hang', t)
        d.xfrc_applied[:] = 0
        m.geom_contype[self.arm_geoms] = CLOTH_CONTACT_BIT
        return np.mean(reads, axis=0)

    def run(self, travel=TRAVEL, look=None, stop=STOP):
        """Rows (travel m, pull N, up N, side N, all presses on the arm N, contacts), one for each 5 mm, forces averaged over it."""
        m, d, v = self.m, self.d, self.v
        self.tare = tare = self.hang(look)
        rows, box, moved = [], [], 0.0
        each = max(1, round(0.005 / (v['speed'] * v['step'])))
        for i in range(round(travel / v['speed'] / v['step'])):
            moved += v['speed'] * v['step']
            d.mocap_pos[0] = self.home - [moved, 0, 0]
            mujoco.mj_step(m, d)
            box.append([moved, *(self.grip() - tare), *self.touch()])
            if look:
                look(self, 'pull', moved)
            if len(box) == each:
                rows.append(np.mean(box, axis=0))
                box = []
                if max(abs(rows[-1][1]), abs(rows[-1][3])) >= stop:
                    break
        r = np.array(rows)
        self.sleeve = self.through()
        assert np.isfinite(r).all() and abs(d.time - (round(v['settle'] / v['step']) + i + 1) * v['step']) < 1e-6, 'the physics broke down'
        return r[:, [0, 1, 3, 2, 4, 5]]


def at(rows, x, col=1):
    """The value at a travel, over 1 cm; nothing if the run stopped before."""
    k = abs(rows[:, 0] - x) <= 0.0051
    return float(rows[k, col].mean()) if k.any() and rows[-1, 0] >= x - 0.003 else float('nan')
