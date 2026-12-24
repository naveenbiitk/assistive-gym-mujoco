"""The simulated person: the gym's man or woman, free, with own muscles that are only so strong.

``add_person`` puts the body into a scene: free base, joints in the trunk, hips, knees and ankles, flat soles, arms crossed on the chest.
``Will`` is what the person wants and can: many times a second it looks for the joint torques that come nearest to getting up and staying in balance,
within the strength of each leg. It knows its own body and the ground. It does not know what a robot will do; it only feels where it is.
"""
import math

import mujoco
import numpy as np
import quadprog

from assistive_mujoco.envs.human_creation import DEFAULT_MASS, PREFIX, BodySize, add_human, params_for

from shape import lowest, under
from strength import most

SIDES = ('right', 'left')
LIVE = ('j_waist_x', 'j_waist_y', 'j_waist_z') + tuple('j_%s_%s' % (s, k) for s in SIDES for k in ('hip_x', 'hip_y', 'hip_z', 'knee', 'ankle_x', 'ankle_y'))
ARMS = {}                                                              # crossed on the chest
for side, sign in (('right', 1), ('left', -1)):
    ARMS.update({'j_%s_shoulder_x' % side: sign * 0.45, 'j_%s_shoulder_y' % side: -0.75, 'j_%s_shoulder_z' % side: sign * 0.9, 'j_%s_elbow' % side: -1.95})
SOLE = 0.012                                                           # radius of the four points a sole stands on
SHOE = 0.8                                                             # friction shoe on floor
CHAIR_MU = 0.5


def weight_of(gender, height, thickness):
    """kg: the gym's weight for the usual size, times how much more room this body takes."""
    def room(p):
        v = 0.0
        for b in p.bodies:
            for g in b.geoms:
                if g.collide and g.kind in ('capsule', 'sphere'):
                    v += math.pi * g.radius ** 2 * g.length + 4 / 3 * math.pi * g.radius ** 3
        return v
    return DEFAULT_MASS[gender] * room(params_for(gender, BodySize(None, thickness, height, 'tubes'))) / room(params_for(gender, BodySize(shape='tubes')))      # the same weight in both of the gym's bodies


def standing_points(foot):
    """Four points under a foot, in its own frame: a little in from heel and toes, and from the edges."""
    if foot.kind == 'capsule':
        half, r, y, z = foot.length / 2, foot.radius, foot.pos[1], foot.pos[2] - foot.radius
        return (-0.8 * r, y + half + 0.6 * r, z), (0.8 * r, y + half + 0.6 * r, z), (-0.9 * r, y - half - 0.4 * r, z), (0.9 * r, y - half - 0.4 * r, z)
    p = np.array(foot.points)
    out, z = [], p[:, 2].min()
    for y, share in ((p[:, 1].max() - 0.02, 0.8), (p[:, 1].min() + 0.03, 0.9)):
        x = p[np.abs(p[:, 1] - y) < 0.012][:, 0]
        c, w = (x.max() + x.min()) / 2, (x.max() - x.min()) / 2
        out += [(c - share * w, y, z), (c + share * w, y, z)]
    return out


def add_person(s, who):
    """The person into the scene ``s`` (MjSpec), standing at the zero pose."""
    size = BodySize(weight_of(who['gender'], who['height'], who['thickness']), who['thickness'], who['height'])
    add_human(s, who['gender'], LIVE, pose=dict(ARMS), size=size, gravcomp=0.0, servos=False, free_base=True)
    p = params_for(who['gender'], size)
    for n in LIVE:                                                     # the drag of living joints; the rest of the leg's flesh
        j = s.joint(PREFIX + n)
        j.damping, j.armature = [3.0 if 'waist' in n else 1.5 if 'hip' in n or 'knee' in n else 0.6, 0, 0], 0.02
        j.solref_limit = [0.02, 1]
    for side in SIDES:
        f = p.body(side + '_foot').geoms[0]
        b = s.body(PREFIX + side + '_foot')
        for g in b.geoms:
            g.contype = g.conaffinity = 0
        for n, (x, y, z) in enumerate(standing_points(f)):             # heel, heel, toe, toe
            b.add_geom(name='%s%s_sole%d' % (PREFIX, side, n), type=mujoco.mjtGeom.mjGEOM_SPHERE, size=[SOLE, 0, 0], pos=[x, y, z + SOLE],
                       mass=0, contype=2, conaffinity=2, friction=[SHOE, 0.02, 0.001], priority=2, solref=[0.01, 1], rgba=[0.2, 0.2, 0.2, 1])
    for g in s.geoms:
        if g.name.startswith(PREFIX) and 'sole' not in g.name:
            g.rgba = [0.80, 0.62, 0.50, 1]
    return p


def add_chair(s, who):
    """A plain chair without armrests: seat height, 42 cm deep, a back."""
    G, h = mujoco.mjtGeom, who['seat']
    b = s.worldbody.add_body(name='chair')
    wood, seat = [0.55, 0.40, 0.27, 1], [0.30, 0.42, 0.40, 1]
    kw = dict(contype=1, conaffinity=1, friction=[CHAIR_MU, 0.01, 0.001], priority=1)
    b.add_geom(name='seat', type=G.mjGEOM_BOX, size=[0.23, 0.21, 0.025], pos=[0, 0, h - 0.025], rgba=seat, solref=[0.03, 1], **kw)
    b.add_geom(name='back', type=G.mjGEOM_BOX, size=[0.21, 0.012, 0.12], pos=[0, 0.235, h + 0.36], rgba=wood, **kw)
    for x in (-0.21, 0.21):
        b.add_geom(name='post%d' % (x > 0), type=G.mjGEOM_CAPSULE, size=[0.014, 0, 0], fromto=[x, 0.215, 0.02, x, 0.24, h + 0.47], rgba=wood, **kw)
        b.add_geom(name='leg%d' % (x > 0), type=G.mjGEOM_CAPSULE, size=[0.014, 0, 0], fromto=[x, -0.18, 0.02, x, -0.18, h - 0.04], rgba=wood, **kw)


def soft_seat(s):
    """The cushion gives way under the thighs: only the hips rest on it."""
    for side in SIDES:
        for k in ('_thigh', '_shin'):
            s.add_exclude(bodyname1=PREFIX + side + k, bodyname2='chair')


def rot(axis, a):
    q = np.zeros(4)
    mujoco.mju_axisAngle2Quat(q, np.asarray(axis, float), a)
    return q


class Will:
    """The person's own control. ``model``/``data``: the scene; it reads its own joints and nothing else."""

    def __init__(self, model, who, chair=True):
        self.who, self.big = who, model
        s = mujoco.MjSpec.from_string('<mujoco><option timestep=".002" cone="elliptic"/><worldbody><geom name="floor" type="plane" size="4 4 .1" contype="3" conaffinity="3"/></worldbody></mujoco>')
        self.params = add_person(s, who)
        if chair:
            add_chair(s, who)
            soft_seat(s)
        self.m = m = s.compile()                                       # the person's picture of their own body
        self.d = mujoco.MjData(m)
        q = lambda n: (model.jnt_qposadr[model.joint(PREFIX + n).id], model.jnt_dofadr[model.joint(PREFIX + n).id], m.jnt_qposadr[m.joint(PREFIX + n).id], m.jnt_dofadr[m.joint(PREFIX + n).id])   # noqa: E731
        base = q('base')
        J = [q(n) for n in LIVE]
        self.bq = np.r_[np.arange(base[0], base[0] + 7), [j[0] for j in J]]
        self.bv = np.r_[np.arange(base[1], base[1] + 6), [j[1] for j in J]]
        self.sq = np.r_[np.arange(base[2], base[2] + 7), [j[2] for j in J]]
        self.sv = np.r_[np.arange(base[3], base[3] + 6), [j[3] for j in J]]
        self.n = m.nv
        self.jv = np.array([j[3] for j in J])
        self.jq = np.array([j[2] for j in J])
        self.root, self.hips = m.body(PREFIX + 'chest').id, m.body(PREFIX + 'hips').id
        self.mass = float(m.body_subtreemass[self.root])
        self.weight = self.mass * 9.81
        self.tall = self.standing_height()
        self.wh = self.weight * self.tall
        self.sole = np.array([[m.geom('%s%s_sole%d' % (PREFIX, side, k)).id for k in range(4)] for side in SIDES])
        self.foot = [m.body(PREFIX + side + '_foot').id for side in SIDES]
        self.lo, self.hi = m.jnt_range[[m.joint(PREFIX + n).id for n in LIVE]].T
        self.tau = np.zeros(len(LIVE))                                 # what the muscles do now
        self.want = np.zeros(len(LIVE))
        self.fails, self.helped = 0, 0.0
        self.anchor = None                                             # where the soles stand
        self.fit, self.knee = 1.0, np.ones(2)                          # share of the strength that is used now; a knee that gives way
        self.shaky, self.noise = np.random.default_rng(who.get('person', 0) + 7), np.zeros(len(LIVE))
        self.felt = np.zeros(self.n)                                   # what others do to the body, as joint torques
        names = [model.geom(g).name for g in range(model.ngeom)]
        self.mine = np.array([n.startswith(PREFIX) for n in names] + [False])
        self.sewn = np.array([model.body(model.geom_bodyid[g]).name.startswith('handle') for g in range(model.ngeom)] + [False])
        self.ground = np.array([n in ('floor', 'seat', 'back', 'post0', 'post1') for n in names] + [False])

    def standing_height(self):
        d = self.d
        d.qpos[:] = self.m.qpos0
        mujoco.mj_forward(self.m, d)
        top = max(d.geom_xpos[g][2] + self.m.geom_rbound[g] * 0.8 for g in range(self.m.ngeom) if self.m.geom(g).name.startswith(PREFIX + 'head'))
        low = min(d.geom_xpos[g][2] for g in range(self.m.ngeom) if 'sole' in self.m.geom(g).name) - SOLE
        return float(top - low)

    # ------------------------------------------------------------- where the person is
    def look(self, data):
        self.d.qpos[self.sq], self.d.qvel[self.sv] = data.qpos[self.bq], data.qvel[self.bv]
        mujoco.mj_forward(self.m, self.d)
        f, on = np.zeros(6), 0.0                                       # what feet and seat carry; what is missing somebody else carries. Felt with a little lag
        for c in np.flatnonzero(self.mine[data.contact.geom[:data.ncon]].any(axis=1) & self.ground[data.contact.geom[:data.ncon]].any(axis=1)):
            mujoco.mj_contactForce(self.big, data, c, f)
            on += (data.contact.frame[c].reshape(3, 3).T @ f[:3])[2] * (1 if self.mine[data.contact.geom[c][1]] else -1)
        self.helped += (1 - on / self.weight - self.helped) * 0.1
        self.feel(data)

    def feel(self, data):
        """The belt's push on the body, felt with a lag of 0.1 s. Without it the muscles would work against the help."""
        n = data.ncon
        flex, geom = data.contact.flex[:n], data.contact.geom[:n]
        f, F = np.zeros(6), {}
        for c in np.flatnonzero(((flex >= 0).any(axis=1) | self.sewn[geom].any(axis=1)) & self.mine[geom].any(axis=1)):
            mujoco.mj_contactForce(self.big, data, c, f)
            k = 0 if self.mine[geom[c][0]] else 1
            w = data.contact.frame[c].reshape(3, 3).T @ f[:3] * (1 if k else -1)
            b = self.big.geom_bodyid[geom[c][k]]
            o = F.setdefault(b, np.zeros(6))
            o[:3] += w
            o[3:] += np.cross(data.contact.pos[c] - data.xpos[b], w)
        q = np.zeros(self.n)
        for b, o in F.items():
            mujoco.mj_applyFT(self.m, self.d, o[:3], o[3:], self.d.xpos[self.m.body(self.big.body(b).name).id], self.m.body(self.big.body(b).name).id, q)
        self.felt += (q - self.felt) * 0.1

    def limits(self):
        """Least and greatest torque of every joint now, N m, muscles only."""
        q, v, s = self.d.qpos[self.jq], self.d.qvel[self.jv], np.array(self.who['strength']) * self.fit
        g, wh, lo, hi = self.who['gender'], self.wh, np.zeros(len(LIVE)), np.zeros(len(LIVE))
        general = max(np.mean(s), 0.35)                                # the trunk: not weaker than this
        for i, n in enumerate(LIVE):
            if n.startswith('j_waist'):
                a = 0.16 * wh * general * 1.5 if n.endswith('_x') else 0.10 * wh * general * 1.5
                lo[i], hi[i] = -a, a
                continue
            k = SIDES.index('right' if 'right' in n else 'left')
            if n.endswith('hip_x'):                                    # negative: bent
                hi[i], lo[i] = s[k] * most(g, 'hip_extension', -q[i], v[i], wh), -s[k] * most(g, 'hip_flexion', -q[i], -v[i], wh)
            elif n.endswith('knee'):                                   # positive: bent
                lo[i], hi[i] = -s[k] * self.knee[k] * most(g, 'knee_extension', q[i], -v[i], wh), s[k] * most(g, 'knee_flexion', q[i], v[i], wh)
            elif n.endswith('ankle_x'):                                # negative: toes up
                hi[i], lo[i] = s[k] * most(g, 'plantar', -q[i], v[i], wh), -s[k] * most(g, 'dorsi', -q[i], -v[i], wh)
            else:                                                      # sideways and turning: not measured there, taken as a part of the hip's or ankle's strength
                a = s[k] * (0.6 * most(g, 'hip_extension', 0.5, 0, wh) if 'hip' in n else 0.35 * most(g, 'plantar', 0.2, 0, wh))
                lo[i], hi[i] = -a, a
        return lo, hi

    def think(self, goal):
        """The torques that come nearest to ``goal``: dict of middle (x, y) of the weight and its speed, height of the hips and its speed, lean of the trunk and its speed."""
        m, d, n = self.m, self.d, self.n
        M = np.zeros((n, n))
        mujoco.mj_fullM(m, d, M)
        h = d.qfrc_bias - d.qfrc_passive - self.felt                  # weight, and the joints' own drag
        # contacts that can carry: soles on the floor, seat
        P, mu, foot = [], [], []
        for side in range(2):
            for g in self.sole[side]:
                p = d.geom_xpos[g] - [0, 0, SOLE]
                if p[2] < 0.012:
                    P.append((p, self.foot[side]))
                    mu.append(SHOE * 0.8)
                    foot.append(True)
        for c in range(d.ncon):
            a, b = d.contact.geom[c]
            na, nb = m.geom(a).name, m.geom(b).name
            if 'seat' in (na, nb):
                other = b if na == 'seat' else a
                P.append((d.contact.pos[c].copy(), m.geom_bodyid[other]))
                mu.append(CHAIR_MU * 0.7)
                foot.append(False)
        k = len(P)
        J = np.zeros((3 * k, n))
        for i, (p, b) in enumerate(P):
            mujoco.mj_jac(m, d, J[3 * i:3 * i + 3], None, p, b)
        qd = d.qvel
        N = n + 3 * k
        A, y, w = [], [], []

        def task(rows, target, weight):
            rows = np.atleast_2d(rows)
            A.append(np.hstack([rows, np.zeros((len(rows), 3 * k))]))
            y.append(np.atleast_1d(target))
            w.append(np.full(len(rows), float(weight)))
        # feet stay where they are, flat on the floor
        at = d.geom_xpos[self.sole.ravel()]
        if self.anchor is None:
            self.anchor = at.copy()
            self.anchor[:, 2] = SOLE
        off = self.anchor - at
        slid = np.linalg.norm(off[:, :2], axis=1).reshape(2, 4).min(axis=1) > 0.03      # a foot that has slid stands where it is now
        for side in np.flatnonzero(slid):
            self.anchor[4 * side:4 * side + 4, :2] = at[4 * side:4 * side + 4, :2]
        Jf = np.zeros((24, n))
        for i, g in enumerate(self.sole.ravel()):
            mujoco.mj_jac(m, d, Jf[3 * i:3 * i + 3], None, at[i], self.foot[i // 4])
        on = np.repeat(at[:, 2] < SOLE + 0.012, 3)
        go = 100 * np.clip(self.anchor - at, -0.03, 0.03).ravel() - 20 * (Jf @ qd)
        for part, weight in ((on, 300), (~on, 3)):                     # a heel may leave the floor for a moment
            if part.any():
                task(Jf[part], go[part], weight)
        Jc = np.zeros((3, n))
        mujoco.mj_jacSubtreeCom(m, d, Jc, self.root)
        c, cv = d.subtree_com[self.root], Jc @ qd
        goes = c[1] + cv[1] * math.sqrt(max(c[2], 0.3) / 9.81)           # where the weight would come to rest; near the toes balance goes before everything else
        near = np.clip((goal.get('toe', -9) + 0.12 - goes) / 0.05, 0, 1)
        task(Jc[:2], 9 * (np.clip(4 * (goal['com'] - c[:2]), -0.3, 0.3) - cv[:2]), 2 if goal['stay'] else 10 + 100 * near)      # not faster than the feet can catch
        Jp, Jr = np.zeros((3, n)), np.zeros((3, n))
        mujoco.mj_jacBody(m, d, Jp, None, self.hips)
        z, zv = d.xpos[self.hips][2], Jp[2] @ qd
        top = np.clip((goal['share'] - 0.8) / 0.15, 0, 1)                # nearly up: from height to straight knees
        task(Jp[2], 50 * (goal['z'] - z) + 14 * (goal['z_v'] - zv), 3 - 2.8 * top)
        if goal['stay']:                                               # still on the seat: do not slide forward on it
            task(Jp[1], 60 * (goal['y0'] - d.xpos[self.hips][1]) - 14 * (Jp[1] @ qd), 40)
        mujoco.mj_jacBody(m, d, None, Jr, self.root)
        q, e = d.xquat[self.root], np.zeros(3)
        want, back, err = rot((1, 0, 0), goal['lean']), np.zeros(4), np.zeros(4)
        mujoco.mju_negQuat(back, q)
        mujoco.mju_mulQuat(err, want, back)
        mujoco.mju_quat2Vel(e, err, 1.0)
        task(Jr, 60 * e + 15 * (np.array([goal['lean_v'], 0, 0]) - Jr @ qd), 8)
        mujoco.mj_jacBody(m, d, None, Jr, self.hips)
        task(Jr[2], -10 * (Jr[2] @ qd), 1)
        # posture: hips and knees out of the way of each other, back straight
        post = np.zeros((len(LIVE), n))
        post[np.arange(len(LIVE)), self.jv] = 1
        q0, kp = np.zeros(len(LIVE)), np.zeros(len(LIVE))
        for i, name in enumerate(LIVE):
            if 'waist' in name:
                q0[i], kp[i] = goal['bend'] if name.endswith('_x') else 0, 40
            elif name.endswith(('hip_y', 'hip_z', 'ankle_y')):
                q0[i], kp[i] = 0, 20
        knees = [i for i, name in enumerate(LIVE) if name.endswith('knee')]
        if top > 0:
            task(post[knees], 40 * (0.12 - d.qpos[self.jq][knees]) - 12 * qd[self.jv][knees], 1.0 * top)
        task(post, kp * (q0 - d.qpos[self.jq]) - 2 * np.sqrt(kp + 1) * qd[self.jv], 0.05)
        A, y, w = np.vstack(A), np.concatenate(y), np.concatenate(w)
        G = (A * w[:, None]).T @ A
        a = A.T @ (w * y)
        G[np.arange(n), np.arange(n)] += 1e-3
        if k:                                                          # forces: as small and even as can be
            i = np.arange(n, N)
            G[i, i] += np.where(np.repeat(foot, 3), 1e-6, 2e-5)
        # torque = M qacc + h - J' f; a little effort is spared
        T = np.hstack([M, -J.T]) if k else M
        Ta = T[self.jv]
        eff = 2e-6
        G += eff * Ta.T @ Ta
        a -= eff * Ta.T @ h[self.jv]
        eq, eb = T[:6], -h[:6]                                         # nobody pushes the trunk itself
        lo, hi = self.limits()
        C, b = [Ta, -Ta], [lo - h[self.jv], h[self.jv] - hi]
        if k:
            for i in range(k):
                r = np.zeros((5, N))
                r[:, n + 3 * i + 2] = [1, mu[i], mu[i], mu[i], mu[i]]
                r[1:, n + 3 * i:n + 3 * i + 2] = np.array([[1, 0], [-1, 0], [0, 1], [0, -1]]) * math.sqrt(2)
                C.append(r)
                b.append(np.zeros(5))
        q, v = d.qpos[self.jq], qd[self.jv]                            # joints do not run into their ends
        near = [(i, sign) for i in range(len(LIVE)) for sign, room in ((1, q[i] - self.lo[i]), (-1, self.hi[i] - q[i])) if room < 0.25 and 'knee' not in LIVE[i]]
        ends, at = np.zeros((len(near), N)), np.zeros(len(near))
        for r, (i, sign) in enumerate(near):
            ends[r, self.jv[i]] = sign
            at[r] = 60 * (0.06 - (q[i] - self.lo[i] if sign > 0 else self.hi[i] - q[i])) - 16 * sign * v[i]
        C, b = np.vstack([eq, *C]), np.concatenate([eb, *b])
        try:
            try:
                x = quadprog.solve_qp(G, a, np.vstack([C, ends]).T, np.r_[b, at], 6)[0]
            except ValueError:
                x = quadprog.solve_qp(G, a, C.T, b, 6)[0]
            self.want = np.clip(Ta @ x + h[self.jv], lo, hi)
            self.floor = x[n:].reshape(-1, 3)
        except ValueError:
            self.fails += 1
        self.range = lo, hi
        return self.want

    def act(self, dt):
        """Muscles follow what is wanted with a lag of 40 ms and tremble a little. Returns the joint torques."""
        self.tau += (self.want - self.tau) * min(dt / 0.04, 1)
        self.noise += -self.noise * dt / 0.1 + self.shaky.normal(size=len(LIVE)) * math.sqrt(2 * dt / 0.1)
        return self.tau * (1 + self.who.get('noise', 0.0) * self.noise)



class Wish:
    """How the person means to get up: lean forward until the weight is over the feet, then rise and straighten the back. The rise waits for the body:
    a person who does not come up keeps trying at the height where they are."""

    def __init__(self, will, who, start):
        self.w, self.who = will, who
        d = will.d
        self.c0 = d.subtree_com[will.root][:2].copy()
        self.z0 = float(d.xpos[will.hips][2])
        self.y0 = float(d.xpos[will.hips][1])
        self.lean0 = who.get('lean0', 0.05)
        self.z1 = will.up - 0.010
        self.buckled = self.told = self.down = None
        self.at, self.start, self.rising, self.gave_up, self.sure = 0.0, start, None, None, False
        self.feet()
        # nobody leans further than their hips can hold the trunk
        m = will.m
        up = [b for b in range(m.nbody) if m.body(b).name.startswith(PREFIX) and not any(k in m.body(b).name for k in ('hips', 'thigh', 'shin', 'foot'))]
        c = (m.body_mass[up, None] * d.xipos[up]).sum(axis=0) / m.body_mass[up].sum()
        turn = m.body_mass[up].sum() * 9.81 * np.linalg.norm(c - d.xpos[m.body(PREFIX + 'right_thigh').id] * [0, 1, 1] - c * [1, 0, 0])
        hold = sum(k * most(who['gender'], 'hip_extension', 1.5, 0, will.wh) for k in who['strength'])
        self.lean = min(who['lean'], math.asin(min(0.75 * hold / turn, 1.0)))
        self.can = self.able()

    def able(self):
        """What the legs can do at the moment the hips leave the seat, as a share of what it takes without help (more than 1: gets up alone). At rest, best place of the
        weight over the feet and best lean."""
        w, who = self.w, self.who
        m, d, keep = w.m, w.d, w.d.qpos.copy()
        name = lambda b: m.body(PREFIX + b).id                                                            # noqa: E731
        ankle, l1, l2 = d.xpos[name('right_foot')].copy(), m.body_pos[name('right_shin')][2], m.body_pos[name('right_foot')][2]
        best, hip0 = 0.0, d.xpos[name('right_thigh')].copy()
        for lean in np.linspace(0.3, 1.0, 5) * who['lean']:
            for cop in np.linspace(self.heel - 0.03, self.mid[1] - 0.05, 5):
                y = hip0[1]
                for _ in range(4):                                     # hips so far forward that the weight is over this place
                    r2 = np.array([y - ankle[1], hip0[2] + 0.03 - ankle[2]])
                    D = min(np.linalg.norm(r2), abs(l1) + abs(l2) - 1e-4)
                    k = math.pi - math.acos((l1 * l1 + l2 * l2 - D * D) / (2 * l1 * l2))                    # knee bend
                    a = math.acos(np.clip((l2 * l2 + D * D - l1 * l1) / (2 * abs(l2) * D), -1, 1))
                    shin = a + math.atan2(-r2[0], r2[1])               # the shin's lean forward
                    q = keep.copy()
                    q[w.sq[3:7]] = rot((1, 0, 0), lean)
                    v = m.body_pos[name('hips')] + m.body_pos[name('right_thigh')] * [0, 1, 1] + m.body_pos[name('waist')]
                    q[w.sq[1]] = y - (v[1] * math.cos(lean) - v[2] * math.sin(lean))
                    q[w.sq[2]] = hip0[2] + 0.03 - (v[1] * math.sin(lean) + v[2] * math.cos(lean))
                    for i, n in enumerate(LIVE):
                        q[w.jq[i]] = 0 if 'waist' in n else shin - k - lean if n.endswith('hip_x') else k if n.endswith('knee') else -shin if n.endswith('ankle_x') else keep[w.jq[i]]
                    d.qpos[:] = q
                    mujoco.mj_kinematics(m, d)
                    mujoco.mj_comPos(m, d)
                    y += cop - d.subtree_com[w.root][1]
                if D >= abs(l1) + abs(l2) - 1e-3:
                    continue
                p = {n: d.xpos[name('right_' + n)][1] for n in ('thigh', 'shin', 'foot')}
                leg = w.weight * (1 - 0.08) / 2                        # one leg's half, without the shins and feet
                need = dict(hip_extension=leg * (p['thigh'] - cop), knee_extension=leg * (cop - p['shin']), plantar=leg * (p['foot'] - cop))
                bend = dict(hip_extension=k + lean - shin, knee_extension=k, plantar=shin)
                c = 0.0
                for s in who['strength']:
                    c += min(s * most(who['gender'], n, bend[n], 0.0, w.wh) / max(need[n], 1.0) for n in need) / 2
                best = max(best, c)
        d.qpos[:] = keep
        mujoco.mj_forward(m, d)
        return best
    def feet(self):
        g = np.array([self.w.d.geom_xpos[k] for k in self.w.sole.ravel()])
        heel, toe = g[[0, 1, 4, 5]].mean(axis=0), g[[2, 3, 6, 7]].mean(axis=0)
        self.mid = (heel + 0.42 * (toe - heel))[:2]                     # a little in front of the ankle
        self.heel, self.toe = heel[1], toe[1]

    def share(self):
        """How far up the hips are: 0 sitting, 1 standing."""
        return float((self.w.d.xpos[self.w.hips][2] - self.z0) / (self.z1 - self.z0))

    def goal(self, t, dt):
        who, w = self.who, self.w
        t = t - self.start
        w.fit = 1 - who.get('lazy', 0.0) * np.clip(w.helped / 0.4, 0, 1)      # some people do less the more they are helped
        if who.get('gives_way') and self.buckled is None and self.share() > who['gives_way']:
            self.buckled = t
        if self.buckled is not None:                                   # one knee goes soft for a moment, or both
            w.knee[slice(None) if who.get('both') else who['side']] = 0.1 if t - self.buckled < who['soft'] else 1.0
        if self.told is not None and t > self.told + 0.4:              # "please sit down again"
            self.at = min(self.at, self.share())
            self.down = max((self.share() if self.down is None else self.down) - 0.15 * dt / (self.z1 - self.z0), -0.05)
            h = np.clip(self.share(), 0, 1)
            aim = self.c0 + (self.mid - self.c0) * _smooth(h / 0.7 if h < 0.7 else 1)
            return dict(com=aim, com_v=np.zeros(2), z=self.z0 + (self.z1 - self.z0) * self.down, z_v=-0.15 if self.down > 0 else 0.0, lean=0.05 + 0.5 * (1 - abs(2 * h - 1)), lean_v=0.0, bend=0.0,
                        stay=h < 0.03, share=h, y0=self.y0)
        T1, T2 = who['quick'], who['quick'] * 1.7
        u = np.clip(t / T1, 0, 1)
        s, sv = u * u * (3 - 2 * u), 6 * u * (1 - u) / T1
        most_lean = self.lean
        com = w.d.subtree_com[w.root]
        lean, lean_v = self.lean0 + (most_lean - self.lean0) * s, (most_lean - self.lean0) * sv
        if self.gave_up is None and self.rising is not None and t - self.rising > who['patience'] and self.share() < 0.12:
            self.gave_up = t                                           # does not come up: sits back
        if self.gave_up is not None:
            s = _smooth(np.clip((t - self.gave_up) / 1.0, 0, 1))
            return dict(com=self.c0, com_v=np.zeros(2), z=self.z0, z_v=0.0, lean=most_lean + (self.lean0 - most_lean) * s, lean_v=0.0, bend=0.0, stay=True, share=0.0, y0=self.y0)
        if self.rising is None and t > 0.75 * T1 and (com[1] < self.heel - 0.0 or t > 1.5 * T1):
            self.rising = t
        zv = 0.0
        if self.rising is not None:
            self.feet()
            lag = self.z0 + (self.z1 - self.z0) * _smooth(self.at) - w.d.xpos[w.hips][2]
            pace = np.clip(1.5 - lag / 0.06, 0, 1.0)
            before = _smooth(self.at)
            if self.sure or self.at < 0.08 or self.share() > 0.1:
                self.at = min(self.at + dt * pace / T2, 1.0)
            zv = (self.z1 - self.z0) * (_smooth(self.at) - before) / dt
            h = np.clip(self.share(), 0, 1)
            lean, lean_v = 0.04 + (most_lean - 0.04) * (1 - _smooth(h)), 0.0
        u = np.clip(t / (1.3 * T1), 0, 1)
        s, sv = u * u * (3 - 2 * u), 6 * u * (1 - u) / (1.3 * T1)
        # people know what their legs can do: the hips only leave their place on the seat when legs and felt help together are enough
        self.sure = self.can > (1 - max(w.helped, 0)) * (0.95 if self.sure else 1.1)      # getting up takes a tenth more than holding still
        aim = self.mid.copy()                                          # the weight comes over the ankles first and further forward only as the body rises
        aim[1] += (self.heel - 0.05 - aim[1]) * (1 - np.clip(self.share() / 0.4, 0, 1))
        return dict(com=self.c0 + (aim - self.c0) * s, com_v=(aim - self.c0) * sv, z=self.z0 + (self.z1 - self.z0) * _smooth(self.at), z_v=zv, lean=lean, lean_v=lean_v, bend=0.0, stay=self.share() < 0.1 and not self.sure, share=self.share(), y0=self.y0, toe=self.toe)


def _smooth(u):
    return u * u * (3 - 2 * u)


def sit(will, who):
    """The seated posture: qpos of the person's own model. The back upright, soles flat, ankles ``who['tuck']`` m behind the knees."""
    m, d = will.m, will.d
    d.qpos[:] = m.qpos0
    mujoco.mj_forward(m, d)
    name = lambda b: m.body(PREFIX + b).id                                                                # noqa: E731
    hip, knee, ankle = (d.xpos[name('right_' + k)].copy() for k in ('thigh', 'shin', 'foot'))
    sole = min(d.geom_xpos[g][2] for g in will.sole.ravel()) - SOLE
    l1, l2, high = hip[2] - knee[2], knee[2] - ankle[2], ankle[2] - sole
    will.up = float(d.xpos[will.hips][2] - sole)                       # hips' height when standing
    lean = who.get('lean0', 0.05)
    R = np.zeros(9)
    mujoco.mju_quat2Mat(R, rot((1, 0, 0), lean))                       # the hips lean with the chest; how far down from the hips' joints does the seat begin?
    R = R.reshape(3, 3)
    own = [g for g in range(m.ngeom) if m.geom_bodyid[g] == will.hips and m.geom_contype[g]]
    r = -min(lowest(m, g, R @ (d.geom_xpos[g] - [0, *hip[1:]]), R @ d.geom_xmat[g].reshape(3, 3)) for g in own)
    root, hips = d.xpos[will.root].copy(), hip[2]
    beta = math.asin(np.clip(who['tuck'] / l2, -0.9, 0.9))             # shin: the ankle behind the knee
    K_z, thigh = high + l2 * math.cos(beta) - 0.001, m.geom(PREFIX + 'right_thigh').id
    H = np.array([0.03, who['seat'] + r - 0.004])                      # people sit so far to the front that the seat's edge does not press the thigh more than 2 cm in
    while H[0] > -0.11:
        a = math.asin(np.clip((H[1] - K_z) / l1, -0.6, 0.9))
        if a <= 0 or H[1] - (H[0] + 0.21) * math.tan(a) - under(m, thigh, (H[0] + 0.21) / math.cos(a)) / math.cos(a) >= who['seat'] - 0.02:
            break
        H[0] -= 0.01
    H[0] -= who['forward']
    alpha = math.asin(np.clip((H[1] - K_z) / l1, -0.6, 0.9))           # thigh below the horizontal
    # chest leans about the hips' joint; the hips lean with it
    v = root - np.array([hip[0], hip[1], hips])
    d.qpos[will.sq[:3]] = [0, H[0] + v[1] * math.cos(lean) - v[2] * math.sin(lean), H[1] + v[1] * math.sin(lean) + v[2] * math.cos(lean)]
    d.qpos[will.sq[3:7]] = rot((1, 0, 0), lean)
    thigh = -(math.pi / 2 - alpha)
    for side in SIDES:
        put = lambda n, a: d.qpos.__setitem__(m.jnt_qposadr[m.joint(PREFIX + 'j_%s_%s' % (side, n)).id], a)      # noqa: B023,E731
        put('hip_x', thigh - lean)
        put('knee', -thigh + beta)
        put('ankle_x', -beta)
        put('hip_y', (-1 if side == 'right' else 1) * who.get('wide', 0.0))
    mujoco.mj_forward(m, d)
    return d.qpos.copy()
