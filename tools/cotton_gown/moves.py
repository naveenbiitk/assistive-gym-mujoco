"""The person moves after both robots have gone (hub card #492): do the sleeves and the lock of the cotton gown stay where they are?

    python -m tools.cotton_gown.moves --ends FOLDER --out rows.csv [--moves still,lap,reach,lean,all] [--people 557040-557079]

In the gown's scene the trunk is welded to the world, and MuJoCo lets a welded body push cloth but not drag it (card #397). So the end of a run (``Dresser.keep``, written when ENDS names a folder)
goes over into a second scene: the same person, chair and gown, without robots, in which every part of the person is a body of its own that is led along a given path at its true speed. The cloth
cannot hold the person back. Every movement starts from the same end of the run, ten seconds after the gown was let go:

still   nothing, 10 s: for comparison
lap     both hands go down onto the thighs in 2.5 s, rest there for 3 s, come back up in 2.5 s, 2 s of rest
reach   one arm, drawn for each person, stretches and rises by 30 degrees, as to a shelf; the same times
lean    the trunk leans forward by 20 degrees about the hips with head and arms; the same times
all     lap, reach and lean, one after the other
"""
import argparse
import csv
import multiprocessing as mp
import os
import time
from types import SimpleNamespace

os.environ.setdefault('OMP_NUM_THREADS', '1')

import mujoco                                                            # noqa: E402
import numpy as np                                                       # noqa: E402

THERE, HELD, SECONDS = 2.5, 5.5, 10.0                                    # s: arrived; starts back; the end
MOVES = ('still', 'lap', 'reach', 'lean', 'all')
RAISE, LEAN, CLEAR = 30.0, 20.0, 0.02                                    # degrees; m that the hand stays above the thigh, for the gown between them
HEAVY = 30.0                                                             # kg and kg m^2: a part of the person; it is put on its path before every step
X, Y, Z = np.eye(3)
SIDES = ('left', 'right')
FIELDS = ('move', 'person', 'kind', 'run', 'round_cm', 'impairment', 'side', 'start_l', 'start_r', 'low_l', 'low_r', 'held_l', 'held_r', 'end_l', 'end_r', 'hem0_l', 'hem0_r', 'hem_l', 'hem_r', 'locked', 'magnet_n', 'gap0_mm', 'gap_mm', 'part_n', 'part_of', 'all_n', 'rest_part', 'rest_all', 'after', 'was_locked',
          'hand_thigh_mm', 'nearest_mm', 'upper_deg', 'start_mm', 'error', 'wall')


def smooth(x):
    x = np.clip(x, 0, 1)
    return x ** 3 * (10 - 15 * x + 6 * x ** 2)


def share(t):
    return float(smooth(t / THERE) - smooth((t - HELD) / THERE))


def rot(axis, degrees):
    a, k = np.radians(degrees), axis / np.linalg.norm(axis)
    K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
    return np.eye(3) + np.sin(a) * K + (1 - np.cos(a)) * K @ K


def matrix(q):
    M = np.zeros(9)
    mujoco.mju_quat2Mat(M, q)
    return M.reshape(3, 3)


def quat(R):
    q = np.zeros(4)
    mujoco.mju_mat2Quat(q, np.ascontiguousarray(R).ravel())
    return q


def loose_person():
    """The person of the scene, each part a free body."""
    from tools.cotton_gown.people import HUMAN, Person

    class Loose(Person):
        def add_to_scene(self, spec, gender):
            super().add_to_scene(spec, gender)
            names = [b.name for b in spec.bodies if b.name.startswith(HUMAN)]
            shapes = {n: [dict(name=g.name, type=g.type, size=np.array(g.size), pos=np.array(g.pos), quat=np.array(g.quat), meshname=g.meshname, rgba=np.array(g.rgba), group=g.group, contype=g.contype, conaffinity=g.conaffinity, fromto=np.array(g.fromto)) for g in spec.body(n).geoms] for n in names}
            for b in [b for b in spec.worldbody.bodies if b.name.startswith(HUMAN)]:
                spec.delete(b)
            for n in names:
                b = spec.worldbody.add_body(name=n, gravcomp=1.0)
                b.add_freejoint()
                b.explicitinertial, b.mass, b.inertia, b.ipos, b.iquat = True, HEAVY, [HEAVY] * 3, [0, 0, 0], [1, 0, 0, 0]
                for g in shapes[n]:
                    more = {} if g['type'] != mujoco.mjtGeom.mjGEOM_MESH else dict(meshname=g['meshname'])
                    if np.isfinite(g['fromto']).all():
                        more['fromto'] = g['fromto']
                    b.add_geom(name=g['name'], type=g['type'], size=g['size'], pos=g['pos'], quat=g['quat'], rgba=g['rgba'], group=g['group'], contype=g['contype'], conaffinity=g['conaffinity'], **more)
    return Loose


class Mover:
    def __init__(self, file):
        from tools.cotton_gown.people import scene_of
        from tools.cotton_gown.scene import CottonGown
        from tools.gown.lock import CATCH, GRAMS, TIP
        with np.load(file) as f:
            e = self.e = {k: f[k][()] if f[k].ndim == 0 else f[k] for k in f.files}
        none = lambda x: float(x) or None                                                                # noqa: E731
        cls = scene_of(int(e['person']), str(e['kind']), str(e['pose']), float(e['wide']), str(e['fabric']), None, none(e['front']), none(e['rear']), float(e['lining']), none(e['cuff']))
        make = loose_person()
        cls.make_human = classmethod(lambda c: make(*c.WHO))
        m = self.m = cls.build_model(str(e['gender']))
        for g in range(m.ngeom):                                         # the person's parts touch the cloth only
            if m.body(m.geom_bodyid[g]).name.startswith('human/'):
                m.geom_contype[g] &= 4
                m.geom_conaffinity[g] = 0
        for b in range(m.nbody):                                         # led, not falling: with the scene's own weight for people each part would sink 5 mm/s in every step and take the cloth along
            if m.body(b).name.startswith('human/'):
                m.body_gravcomp[b] = 1.0
        m.opt.timestep, m.opt.gravity[:] = cls.TIME_STEP / float(e['fine']), (0, 0, cls.GRAVITY)
        m.opt.solver, m.opt.iterations, m.opt.tolerance = int(e['solver']), int(e['iterations']), 1e-8
        m.stat.meaninertia = 0.005                                       # as in the gown's scene, where it is the cloth's: the solver's tolerance goes by it, and with the heavy parts it would stop too soon and the cloth creep (card #397)
        d = self.d = mujoco.MjData(m)
        g = self.g = CottonGown(cls.FABRIC, cls.WIDE, cls.FRONT, cls.BACK, cls.LINING, cls.CUFF)
        g.bind(SimpleNamespace(model=m, data=d))
        for s in SIDES:
            g.mass[g.corner(s)] += GRAMS / 1000
        self.names = [str(n) for n in e['bodies']]
        ids = [m.body(n).id for n in self.names]
        self.q0, self.v0 = (np.array([a[m.body_jntadr[b]] for b in ids]) for a in (m.jnt_qposadr, m.jnt_dofadr))
        self.pos, self.rot = np.array(e['pos']), np.array([matrix(q) for q in e['quat']])
        k = g.neck
        m.tendon_range[k], m.tendon_lengthspring[k], m.tendon_stiffness[k], m.tendon_damping[k] = e['neck_range'], e['neck_spring'], e['neck_stiffness'], e['neck_damping']
        self.reel = float(e['ribbon']), float(e['slip']), 2 * float(e['least']) + 2 * TIP + CATCH, float(e['longest'])
        self.put(self.pos, self.rot)
        d.qpos[g.qadr], d.qvel[g.dofadr] = e['cloth'], e['cloth_v']
        for s in SIDES:
            d.eq_active[g.grips[s]] = 0
            g.weigh(list(g.hold[s]))
        mujoco.mj_forward(m, d)
        self.env = SimpleNamespace(sim=SimpleNamespace(model=m, data=d), gender=str(e['gender']), gown=g)
        self.of = np.full(m.ngeom + 1, -1)
        self.parts = [n[6:] for n in self.names] + ['band on neck']
        for x in range(m.ngeom):
            n = m.body(m.geom_bodyid[x]).name
            if n in self.names:
                self.of[x] = self.names.index(n)
        self.start = d.qpos.copy(), d.qvel.copy(), d.eq_active.copy(), d.qacc_warmstart.copy(), m.tendon_range[k].copy(), float(m.tendon_stiffness[k].flat[0])
        self.side = SIDES[int(np.random.default_rng([492, int(e['person'])]).integers(2))]
        self.info, self.laps = {}, {}

    # ---------------------------------------------------------------- the person
    def put(self, pos, R):
        q = self.d.qpos
        q[self.q0[:, None] + np.arange(3)], q[self.q0[:, None] + np.arange(3, 7)] = pos, [quat(r) for r in R]

    def i(self, name):
        return self.names.index('human/' + name)

    def with_arm(self, P, R, s, lower, bend, out, twist):
        """The arm of this side turned about its shoulder: lowered (degrees), its elbow bent further, the elbow moved out, the arm turned about itself."""
        a, b, c = (self.i(s + k) for k in ('_upperarm', '_forearm', '_hand'))
        up, sign = self.pos[b] - self.pos[a], 1.0 if s == 'left' else -1.0
        T = rot(Y, -sign * out) @ rot(X, lower) @ rot(up, sign * twist)
        fore = self.pos[c] - self.pos[b]
        hinge = np.cross(fore, up)
        hinge = hinge if np.linalg.norm(hinge) > 0.02 * np.linalg.norm(up) * np.linalg.norm(fore) and hinge[0] > 0 else X
        E = T @ rot(hinge, -bend)
        P[b] = P[a] + T @ up
        P[c] = P[b] + E @ fore
        R[a], R[b], R[c] = T @ self.rot[a], E @ self.rot[b], E @ self.rot[c]

    def bent(self, s):
        a, b, c = (self.pos[self.i(s + k)] for k in ('_upperarm', '_forearm', '_hand'))
        u, f = b - a, c - b
        return float(np.degrees(np.arccos(np.clip(u @ f / np.linalg.norm(u) / np.linalg.norm(f), -1, 1))))

    def shapes(self, *parts):
        m = self.m
        return [g for g in range(m.ngeom) if m.geom_contype[g] & 4 and m.body(m.geom_bodyid[g]).name in ['human/' + p for p in parts]]

    def lap(self, s):
        """The posture with this hand on its thigh, the gown between them: looked for by trying, with the least change of the elbow outwards and nothing pressed into trunk, thighs or chair."""
        if s in self.laps:
            return self.laps[s]
        m, d, line = self.m, mujoco.MjData(self.m), np.zeros(6)
        d.qpos[:] = self.d.qpos
        chest, trunk = self.shapes('chest'), self.shapes('waist', 'hips', 'left_thigh', 'right_thigh')
        body = chest + trunk
        chair = [g for g in range(m.ngeom) if m.geom_contype[g] & 4 and not m.body(m.geom_bodyid[g]).name.startswith(('human/', 'gown/')) and m.geom_bodyid[g] and m.geom_type[g] != mujoco.mjtGeom.mjGEOM_PLANE]
        upper, low, hand, thigh = self.shapes(s + '_upperarm'), self.shapes(s + '_forearm'), self.shapes(s + '_hand'), self.shapes(s + '_thigh')
        far = lambda A, B, most: min([mujoco.mj_geomDistance(m, d, a, b, most, line) for a in A for b in B] or [most])      # noqa: E731
        drop = np.degrees(np.arcsin((self.pos[self.i(s + '_upperarm')] - self.pos[self.i(s + '_forearm')])[2] / np.linalg.norm(self.pos[self.i(s + '_forearm')] - self.pos[self.i(s + '_upperarm')])))
        mujoco.mj_kinematics(m, d)
        at_first = min(0.0, far(upper, chest, 0.2) - 0.02)               # at the shoulder both shapes always overlap

        def look(x):
            P, R = self.pos.copy(), self.rot.copy()
            self.with_arm(P, R, s, *x)
            q = d.qpos
            q[self.q0[:, None] + np.arange(3)], q[self.q0[:, None] + np.arange(3, 7)] = P, [quat(r) for r in R]
            mujoco.mj_kinematics(m, d)
            on, rooms = far(hand, thigh, 0.5), [far(upper, chest, 0.2) - at_first, far(upper, trunk + chair, 0.2), far(low, body + chair, 0.2), far(hand, body + chair, 0.2)]
            near = min(rooms)
            bad = 60 * abs(on - CLEAR) + 100 * sum(max(0.0, 0.02 - r) for r in rooms) + 0.03 * abs(drop + x[0] - 70) + 0.02 * abs(x[2]) + 0.04 * abs(x[3]) + 0.05 * (max(0, x[1] + self.bent(s) - 120) + max(0, -x[1]) + max(0, -x[2] - 5))
            return bad, on, near
        rng, best = np.random.default_rng([492, int(self.e['person']), s == 'left']), None
        for k in range(900):
            x = np.array([rng.uniform(40, 85) - drop, rng.uniform(20, 100), rng.uniform(0, 30), rng.uniform(-30, 45)]) if k < 250 else best[1] + rng.normal(size=4) * [6, 8, 5, 7] * 0.3 ** ((k - 250) / 300)
            v = look(x)
            if best is None or v[0] < best[0][0]:
                best = v, x
        self.laps[s] = best[1]
        self.info.update(hand_thigh_mm=max(self.info.get('hand_thigh_mm', -999), 1000 * best[0][1]), nearest_mm=min(self.info.get('nearest_mm', 999), 1000 * best[0][2]), upper_deg=min(self.info.get('upper_deg', 99), drop + best[1][0]))
        return best[1]

    def path(self, move, t):
        """Places and turns of all parts, t seconds after the movement began."""
        P, R, x = self.pos.copy(), self.rot.copy(), share(t)
        if move == 'lap':
            for s in SIDES:
                self.with_arm(P, R, s, *(x * self.lap(s)))
        elif move == 'reach':
            self.with_arm(P, R, self.side, -RAISE * x, -(self.bent(self.side) - 2) * x, 0, 0)
        elif move == 'lean':
            pivot = self.pos[self.i('hips')]
            for n in range(len(self.names)):
                name = self.names[n][6:]
                turn = 0.5 if name == 'waist' else 0 if name == 'hips' or name.endswith(('thigh', 'shin', 'foot')) else 1
                T = rot(X, LEAN * turn * x)
                P[n], R[n] = pivot + T @ (P[n] - pivot), T @ R[n]
        return P, R

    # ---------------------------------------------------------------- time
    def back(self):
        m, d, k = self.m, self.d, self.g.neck
        mujoco.mj_resetData(m, d)
        d.qpos[:], d.qvel[:], d.eq_active[:], d.qacc_warmstart[:] = self.start[:4]
        m.tendon_range[k], m.tendon_stiffness[k] = self.start[4:]
        mujoco.mj_forward(m, d)
        self.caught, self.gave, self.magnet_n = bool(self.e['caught']), bool(self.e['gave']), 0.0

    def lock(self):
        """The magnets and the ribbons' reels, as in dress.py."""
        m, d, k = self.m, self.d, self.g.neck
        strap = self.g.strap_on_neck() / 2
        pull = strap + float(m.tendon_stiffness[k].flat[0]) * max(0.0, float(d.ten_length[k] - m.tendon_lengthspring[k, 1]))
        if self.caught and not self.gave:
            self.magnet_n = max(self.magnet_n, pull)
            if pull > float(self.e['magnet']):
                m.tendon_range[k], m.tendon_stiffness[k], self.gave = [0, 9.0], 0.0, True
            elif self.reel[0]:
                ribbon, slip, least, longest = self.reel
                now, dt = float(m.tendon_range[k, 1]), m.opt.timestep
                if now > least and strap < ribbon:
                    m.tendon_range[k, 1] = max(least, now - 0.08 * (1 - strap / ribbon) * dt)
                elif strap > slip:
                    m.tendon_range[k, 1] = min(now + 0.40 * dt, longest)
        return 2 * pull

    def press(self, band):
        """What cloth and band press on each part of the person (N, sizes added up)."""
        d, n, P = self.d, self.d.ncon, np.zeros(len(self.parts))
        who, a = self.of[d.contact.geom[:n]].max(axis=1), d.contact.efc_address[:n]
        i = np.flatnonzero((a >= 0) & (who >= 0))
        if len(i):
            A, F = a[i], d.efc_force
            np.add.at(P, who[i], np.sqrt(F[A] ** 2 + F[A + 1] ** 2 + F[A + 2] ** 2))
        P[-1] = band
        return P

    def ups(self, which='ring'):
        from tools.gown.scene import up_the_arm
        return [up_the_arm(self.env, s, which) for s in SIDES]

    def run(self, move, watch=None):
        m, d, h = self.m, self.d, self.m.opt.timestep
        t0 = time.time()
        self.back()
        row = dict(move=move, person=int(self.e['person']), kind=str(self.e['kind']), round_cm=200 * np.pi * float(self.e['arm_r']), impairment=str(self.e['impairment']), side=self.side)
        row['was_locked'] = int(self.caught and not self.gave)
        row['start_mm'] = 1000 * float(np.abs(d.qpos[self.g.qadr] - self.e['cloth']).max())
        (row['start_l'], row['start_r']), (row['hem0_l'], row['hem0_r']), row['gap0_mm'] = self.ups(), self.ups('armhole'), 1000 * self.g.neck_gap()
        parts = ('lap', 'reach', 'lean') if move == 'all' else (move,)
        low, held, most, total, rest = np.full(2, 9.0), np.full(2, 9.0), (0.0, ''), 0.0, (0.0, 0.0)
        after = []
        P, R = self.path(parts[0], 0.0)
        for part in parts:
            for k in range(round(SECONDS / h)):
                P1, R1 = self.path(part, (k + 1) * h)
                self.put(P, R)
                w = np.zeros((len(R), 3))
                for j in np.flatnonzero(np.abs(R1 - R).sum(axis=(1, 2)) > 1e-12):
                    mujoco.mju_quat2Vel(w[j], quat(R[j].T @ R1[j]), h)      # in the part's own frame, as a free joint wants it
                d.qvel[self.v0[:, None] + np.arange(3)], d.qvel[self.v0[:, None] + np.arange(3, 6)] = (P1 - P) / h, w
                mujoco.mj_step(m, d)
                P, R = P1, R1
                now = self.press(self.lock())
                if now.max() > most[0]:
                    most = float(now.max()), '%s: %s' % (part, self.parts[int(now.argmax())])
                total = max(total, float(now.sum()))
                if (k + 1) % round(0.1 / h) == 0:
                    self.put(P, R)
                    mujoco.mj_kinematics(m, d)
                    mujoco.mj_flex(m, d)
                    up = np.array(self.ups())
                    low = np.minimum(low, up)
                    if THERE <= (k + 1) * h <= HELD:
                        held = np.minimum(held, up)
                    if watch:
                        watch(self, part, (k + 1) * h)
                if (k + 1) * h > SECONDS - 1:
                    rest = max(rest[0], float(now.max())), max(rest[1], float(now.sum()))
            if d.warning[mujoco.mjtWarning.mjWARN_BADQACC].number or not np.isfinite(d.qpos).all():
                raise FloatingPointError('unstable')
            after.append('%s %.3f %.3f %d' % (part, *self.ups(), self.caught and not self.gave))
        (row['end_l'], row['end_r']), (row['hem_l'], row['hem_r']) = self.ups(), self.ups('armhole')
        row.update(low_l=low[0], low_r=low[1], held_l=held[0], held_r=held[1], locked=int(self.caught and not self.gave), magnet_n=self.magnet_n, gap_mm=1000 * self.g.neck_gap(), part_n=most[0], part_of=most[1], all_n=total, rest_part=rest[0], rest_all=rest[1], after='; '.join(after), wall=time.time() - t0)
        if 'lap' in parts:
            row.update(self.info)
        return row


def one(job):
    file, moves = job
    rows = []
    try:
        x = Mover(file)
    except Exception as err:                                                                             # noqa: BLE001
        return [dict(move=k, person=int(os.path.basename(file).split('_')[0]), run=os.path.basename(file), error='%s: %s' % (type(err).__name__, str(err)[:90])) for k in moves]
    for k in moves:
        try:
            r = x.run(k)
        except Exception as err:                                                                         # noqa: BLE001
            if os.environ.get('LOUD'):
                raise
            r = dict(move=k, person=int(x.e['person']), error='%s: %s' % (type(err).__name__, str(err)[:90]))
        rows.append(dict(r, run=os.path.basename(file)))
    return rows


def table(paths):
    """For each file and movement, of the people whose lock was closed and whose sleeves were both up before: how many still have both, and where the lower sleeve is."""
    f = lambda r, k: float(r[k] or 0)                                                                    # noqa: E731
    lower = lambda r, k: min(f(r, k + '_l'), f(r, k + '_r'))                                             # noqa: E731
    groups = ((0, 31.416, 'up to 31 cm'), (31.416, 35, '31 to 35 cm'), (35, 99, 'from 35 cm'), (0, 99, 'all'))
    for p in paths:
        with open(p) as x:
            R = list(csv.DictReader(x))
        print('\n' + os.path.basename(p), len({r['run'] for r in R}), 'ends of runs;', sum(bool(r['error']) for r in R), 'errors', sorted({(r['person'], r['error']) for r in R if r['error']})[:3])
        for k in MOVES:
            for lo, hi, name in groups:
                v = [r for r in R if r['move'] == k and not r['error'] and lo <= f(r, 'round_cm') < hi]
                b = [r for r in v if lower(r, 'start') > 0 and r.get('was_locked', '1') == '1']
                if not b:
                    continue
                kept = [r for r in b if lower(r, 'end') > 0 and r['locked'] == '1']
                q = lambda key: np.median([lower(r, key) for r in b])                                    # noqa: E731
                print('  %-5s %-12s %3d before, %3d after (%3d all the time, lock %3d); lower sleeve %.2f before, %.2f while held, %.2f after, seam %.2f to %.2f; lock %.0f to %.0f mm, magnets %.1f (%.1f) N; hardest part %.1f, 90 %% %.1f, most %.1f N; at rest after %.1f, all %.1f N%s' % (
                    k, name, len(b), len(kept), sum(lower(r, 'low') > 0 and r['locked'] == '1' for r in b), sum(r['locked'] == '1' for r in b), q('start'), q('held'), q('end'), q('hem0'), q('hem'), np.median([f(r, 'gap0_mm') for r in b]), np.median([f(r, 'gap_mm') for r in b]),
                    np.median([f(r, 'magnet_n') for r in b]), max(f(r, 'magnet_n') for r in b), np.median([f(r, 'part_n') for r in b]), np.percentile([f(r, 'part_n') for r in b], 90), max(f(r, 'part_n') for r in b), np.median([f(r, 'rest_part') for r in b]), np.median([f(r, 'rest_all') for r in b]),
                    '; lost: ' + ' '.join(r['person'] for r in b if r not in kept) if len(kept) < len(b) else ''))


def main():
    from tools.cotton_gown.run import people
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--ends')
    p.add_argument('--out')
    p.add_argument('--table', nargs='+')
    p.add_argument('--moves', default=','.join(MOVES))
    p.add_argument('--people')
    p.add_argument('--workers', type=int, default=4)
    a = p.parse_args()
    if a.table:
        return table(a.table)
    os.environ.update(ASSISTIVE_FRICTION='true', ASSISTIVE_BODY='real')
    seen = set()
    if os.path.exists(a.out):
        with open(a.out) as f:
            seen = {(r['run'], r['move']) for r in csv.DictReader(f)}
    who = set(people(a.people)) if a.people else None
    files = [f for f in sorted(os.listdir(a.ends)) if f.endswith('.npz') and (who is None or int(f.split('_')[0]) in who)]
    jobs = [(os.path.join(a.ends, f), todo) for f in files for todo in [[k for k in a.moves.split(',') if (f, k) not in seen]] if todo]
    with open(a.out, 'a', newline='') as f, mp.get_context('spawn').Pool(a.workers, maxtasksperchild=4) as pool:
        out = csv.DictWriter(f, FIELDS)
        if not seen and f.tell() == 0:
            out.writeheader()
        for rows in pool.imap_unordered(one, jobs):
            for r in rows:
                out.writerow({k: (round(v, 3) if isinstance(v, float) else v) for k, v in ((k, r.get(k, '')) for k in FIELDS)})
            f.flush()


if __name__ == '__main__':
    main()
