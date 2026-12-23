"""Two Sawyer arms put the gown on in place of the ideal hands (card 359).

Each arm stands beside the chair and carries one wide clamp: two flat fingers, 16 to 17 cm long, that hold the gown along its shoulder seam, on a 20 cm
stem that keeps the thick wrist away from the shoulder and the head. The arm follows the same script as the ideal hands (hands.py): the script says
where the clamp should be and which way its width should point (five numbers); the arm has seven joints, and uses the two left over to keep its links
away from the person and the chair. The roll of the clamp about its own width is free.
"""
import mujoco
import numpy as np
from scipy.spatial import cKDTree

from assistive_mujoco.core.scene import attach_asset, freeze_joints
from assistive_mujoco.envs.agents.sawyer import Sawyer
from tools.gown.hands import Dresser, scene_of
from tools.gown.scene import SIDES, Gown

ARM = dict(base=(0.90, -0.05, 0.80), stem=0.32, angle=105.0, at=0.9, starts=30, clear=0.12, radius=0.07, stem_clear=(0.08, 0.04), rate=1, feel=1, noise=0.2, times=2.7)
JOINTS = ['right_j%d' % i for i in range(7)]
LINKS = ['right_l0', 'right_l1', 'right_l2', 'right_l3', 'right_l4', 'right_l5', 'right_l6', 'right_hand']
TORQUE = [80.0, 80.0, 40.0, 40.0, 9.0, 9.0, 9.0]        # N m, the real arm's
SPEED = np.array([1.74, 1.33, 1.96, 1.96, 3.49, 3.49, 4.55]) * 0.6           # rad/s, 60 percent of the real arm's
WAY = dict(clear=0.045, round=1, reach=0.78)                                  # what the script does otherwise with arms: the clamp has a body now, so it keeps further off, and goes round the person's arm, not through it
STIFF, DAMP = [3000.0, 3000.0, 1500.0, 1500.0, 400.0, 400.0, 300.0], [200.0, 200.0, 90.0, 90.0, 16.0, 16.0, 10.0]
N = 'robot_%s/'


def arm_spec(way, long):
    """One Sawyer with the wide clamp, its fingers and head fixed."""
    s = mujoco.MjSpec()
    attach_asset(s, Sawyer().asset, 'a/')
    s.delete(s.body('a/right_gripper_base'))
    a = np.radians(way['angle'])
    d = np.array([np.sin(a), 0, np.cos(a)])                                      # the clamp's width in the flange's frame
    hand = s.body('a/right_hand')
    c = np.array([0, 0, way['stem']])                                            # where the stem meets the clamp
    hand.add_geom(name='a/stem', type=mujoco.mjtGeom.mjGEOM_CAPSULE, fromto=[0, 0, 0.02, *c], size=[0.018, 0, 0], mass=0.45, rgba=[0.25, 0.25, 0.28, 1])
    bar = hand.add_body(name='a/clamp', pos=list(c - way['at'] * long * d))      # its frame: at the armhole's end, z along the width
    q = np.zeros(4)
    mujoco.mju_mat2Quat(q, np.column_stack([np.cross([0, 1, 0], d), [0, 1, 0], d]).ravel())
    bar.quat = q
    for k in (-1, 1):
        bar.add_geom(name='a/finger%d' % (k > 0), type=mujoco.mjtGeom.mjGEOM_BOX, pos=[0, 0.006 * k, 0.5 * long], size=[0.011, 0.004, 0.5 * long + 0.005], mass=0.06, rgba=[0.9, 0.55, 0.15, 1])
    probe = s.compile()
    freeze_joints(s, {}, [probe.joint(j).name for j in range(probe.njnt) if probe.joint(j).name[2:] not in JOINTS])
    return s


class Model:
    """The arm by itself, for its movements only."""
    def __init__(self, way, long):
        s = arm_spec(way, long)
        self.m = m = s.compile()
        self.d, self.way = mujoco.MjData(m), way
        self.clamp, self.links = m.body('a/clamp').id, [m.body('a/' + k).id for k in LINKS]
        self.lo, self.hi = m.jnt_range.T
        self.jp, self.jr, self.jk = np.zeros((3, 7)), np.zeros((3, 7)), np.zeros((3, 7))

    def at(self, q):
        self.d.qpos[:] = q
        mujoco.mj_kinematics(self.m, self.d)
        mujoco.mj_comPos(self.m, self.d)
        return self.d.xpos[self.clamp].copy(), self.d.xmat[self.clamp].reshape(3, 3).copy()

    def body_points(self):
        """Points every 6 cm or less along the links (not the clamp), and the link each belongs to."""
        x, out, of = self.d.xpos[self.links], [], []
        for k in range(len(x) - 1):
            n = max(1, int(np.linalg.norm(x[k + 1] - x[k]) / 0.06))
            out += [x[k] + (x[k + 1] - x[k]) * i / n for i in range(n)]
            of += [self.links[k]] * n
        return np.array(out + [x[-1]]), of + [self.links[-1]]

    def stem_points(self):
        """Points along the stem, from the flange to 8 cm before the clamp."""
        x, z = self.d.xpos[self.links[-1]], self.d.xmat[self.links[-1]].reshape(3, 3)[:, 2]
        n = max(2, int((self.way['stem'] - 0.08) / 0.04) + 1)
        return x + np.linspace(0.02, self.way['stem'] - 0.08, n)[:, None] * z, [self.links[-1]] * n

    def nearest(self, people, chair, points, radius):
        """(distance to the nearest part of the person or the chair, the point of the arm, its link, the way out), all in the arm's own frame."""
        p, of = points
        a, b, r = people[:3]
        ab = b - a
        t = np.clip(((p[:, None] - a) * ab).sum(2) / np.maximum((ab * ab).sum(1), 1e-12), 0, 1)
        v = p[:, None] - (a + t[..., None] * ab)
        n = np.linalg.norm(v, axis=2)
        k, h = np.unravel_index(np.argmin(n - r), n.shape)
        best = n[k, h] - r[h], v[k, h] / max(n[k, h], 1e-9)
        f, i = chair.query(p)
        j = int(np.argmin(f))
        if f[j] < best[0]:
            k, best = j, (f[j], (p[j] - chair.data[i[j]]) / max(f[j], 1e-9))
        return best[0] - radius, p[k], of[k], best[1]

    def turn(self, q, p, w, people, chair, most):
        """One step of the joints towards clamp place ``p`` and width ``w``. Returns the step, both errors and the distance to the person."""
        x, X = self.at(q)
        ep, ew = p - x, np.cross(X[:, 2], w)
        if X[:, 2] @ w < 0:
            ew = ew / max(np.linalg.norm(ew), 1e-6)
        mujoco.mj_jac(self.m, self.d, self.jp, self.jr, x, self.clamp)
        J = np.vstack([self.jp, 0.3 * (np.eye(3) - np.outer(w, w)) @ self.jr])
        e = np.concatenate([ep, 0.3 * ew])
        e = e * min(1.0, 0.15 / max(np.linalg.norm(e), 1e-9))
        g = 0.08 * (0.5 * (self.lo + self.hi) - q) / (self.hi - self.lo) ** 2
        room = []
        head, stem = people[3], self.stem_points()
        for points, radius, clear, whom in ((self.body_points(), self.way['radius'], self.way['clear'], slice(None)), (stem, 0.02, self.way['stem_clear'][0], head), (stem, 0.02, self.way['stem_clear'][1], ~head)):
            near, at, link, out = self.nearest([x[whom] for x in people[:3]], chair, points, radius)
            room.append(near)
            if near < clear:
                mujoco.mj_jac(self.m, self.d, self.jk, None, at, link)
                g = g + 7.5 * (clear - near) * self.jk.T @ out
        near = min(room[0], room[1] + 0.07)                                     # the stem is always near the neck at the end, whatever the posture
        z = self.d.xmat[self.links[-1]].reshape(3, 3)[:, 2]                      # the stem comes from above
        if z[2] > -0.3:
            g = g - 0.3 * (z[2] + 0.3) * np.cross(self.jr.T, z)[:, 2]
        Ji = J.T @ np.linalg.inv(J @ J.T + 1e-4 * np.eye(6))
        dq = Ji @ e + (np.eye(7) - Ji @ J) @ g
        dq = dq * min(1.0, float(np.min(most / np.maximum(np.abs(dq), 1e-9))))
        return np.clip(q + dq, self.lo + 0.02, self.hi - 0.02), float(np.linalg.norm(ep)), float(np.arccos(np.clip(X[:, 2] @ w, -1, 1))), near


def scene_with_arms(number, way, arm):
    """The person's scene with the two arms in it."""
    base = scene_of(number, way)

    class Scene(base):
        LONG = {}

        @classmethod
        def add_task_objects(cls, spec):
            super().add_task_objects(spec)
            g = Gown(cls.FILE, cls.GOWN)
            for s in SIDES:
                long = float((g.vertices[g.corner(s)] - g.hold[s][1]) @ g.hold[s][2])
                pos, quat = place(s, arm)
                f = spec.worldbody.add_frame(pos=list(pos), quat=list(quat))
                spec.attach(arm_spec(arm, long), prefix=N % s, frame=f)
                for j, k, t, kp, kv in zip(JOINTS, range(7), TORQUE, STIFF, DAMP):
                    name = N % s + 'a/' + j
                    spec.joint(name).armature = 0.1 if k < 4 else 0.02
                    u = spec.add_actuator(name=name, target=name, trntype=mujoco.mjtTrn.mjTRN_JOINT)
                    u.set_to_position(kp=kp, kv=kv)
                    u.forcelimited, u.forcerange = mujoco.mjtLimited.mjLIMITED_TRUE, [-t, t]
                for b in spec.bodies:
                    if b.name.startswith(N % s):
                        b.gravcomp = 1.0
                        for x in b.geoms:                                       # an arm touches the person, the chair and the other arm; not itself, and not the gown (which stays 20 cm from its links)
                            if x.contype or x.conaffinity:
                                x.contype, x.conaffinity = (8, 17) if s == 'left' else (16, 9)
    Scene.__name__ = Scene.__qualname__ = base.__name__ + '_arms'
    return Scene


def place(s, arm):
    x, y, z = arm['base']
    out = 1 if s == 'left' else -1
    yaw = np.arctan2(-0.4 - y, 0.15 * out - x * out)
    return np.array([x * out, y, z]), np.array([np.cos(yaw / 2), 0, 0, np.sin(yaw / 2)])


def plan(M, P, W, people, chair, good=0.06):
    """(joints to start in, largest miss (m), largest turn missed (rad), nearest to the person or chair (m)): of several postures, the one from which
    the arm follows the whole expected path and keeps furthest away. All in the arm's frame."""
    best, rng = None, np.random.default_rng(359)
    for k in range(M.way['starts']):
        q = rng.uniform(M.lo, M.hi) if k else 0.5 * (M.lo + M.hi)
        q[0] = rng.normal(0, 0.6)
        miss, bend, near, first = 0.0, 0.0, 9.0, None
        for i, (p, w) in enumerate(zip(P, W)):
            for n in range(4 if i else 80):
                q, e, t, c = M.turn(q, p, w, people, chair, np.full(7, 0.15))
                if i == 0 and n > 10 and e < 0.002 and t < 0.02 and c > 0.1:
                    break
            first = q.copy() if i == 0 else first
            miss, bend, near = max(miss, e), max(bend, t), min(near, c)
            if miss > 0.08 or bend > 0.6 or best is not None and best[0][0] and near < best[0][1]:
                break
        else:
            i = len(P)
        key = (i == len(P) and miss < 0.02 and bend < 0.12, near if i == len(P) else i / len(P) - 9)
        if best is None or key > best[0]:
            best = (key, first, miss, bend, near)
        if best[0][0] and near >= good:
            break
    return best[1:]


class ArmDresser(Dresser):
    """The script of hands.py with each hand carried by a robot arm."""
    TITLE = 'Hospital gown, two Sawyer arms'

    def __init__(self, number, take=None, arm=None, **way):
        self.armway = dict(ARM, **(arm or {}))
        self.worst = [0.0, 0.0, 9.0, 0.0, 0.0]           # robot on person (N), clamp off its place (m), nearest link (m), largest share of a joint's torque, arm on arm (N)
        super().__init__(number, take, **dict(WAY, **way))

    def step(self):
        super().step()
        m, d, w = self.env.sim.model, self.d, self.worst
        for s in SIDES:
            r = self.robot[s]
            w[1] = max(w[1], float(np.linalg.norm(d.xpos[r['clamp']] - self.hand[s])))
            w[2] = min(w[2], r.get('near', 9.0))
            w[3] = max(w[3], float(np.max(np.abs(d.actuator_force[r['u']]) / m.actuator_forcerange[r['u'], 1])))

    def make(self, number, way):
        return scene_with_arms(number, way, self.armway)()

    def setup(self):
        """Joint numbers, the arms' own models and the best posture to start in."""
        m, d = self.env.sim.model, self.d
        self.robot = {}
        for s in SIDES:
            p, q = place(s, self.armway)
            R = np.zeros(9)
            mujoco.mju_quat2Mat(R, q)
            name = [N % s + 'a/' + j for j in JOINTS]
            self.robot[s] = dict(model=Model(self.armway, self.long[s]), p=p, R=R.reshape(3, 3), clamp=m.body(N % s + 'a/clamp').id,
                                 q=np.array([m.joint(k).qposadr[0] for k in name]), u=np.array([m.actuator(k).id for k in name]),
                                 geoms=[g for g in range(m.ngeom) if m.body(m.geom_bodyid[g]).name.startswith(N % s) and m.geom_contype[g]])
        self.chair = self.chair_points()
        self.ticks = 0

    def chair_points(self):
        m, d, out = self.env.sim.model, self.d, []
        for g in self.env.furniture_geoms:
            k = m.geom_dataid[g]
            if k >= 0:
                v = m.mesh_vert[m.mesh_vertadr[k]:m.mesh_vertadr[k] + m.mesh_vertnum[k]]
                f = m.mesh_face[m.mesh_faceadr[k]:m.mesh_faceadr[k] + m.mesh_facenum[k]]
                out.append(d.geom_xpos[g] + np.vstack([v, v[f].mean(axis=1)]) @ d.geom_xmat[g].reshape(3, 3).T)
        out = np.vstack(out)
        return out[np.unique(np.round(out / 0.03).astype(int), axis=0, return_index=True)[1]]

    def person(self):
        """The person as capsules, as wrong as the arms are taken to be: ends, radii, and which are head or neck."""
        m, d, a, b, r = self.env.sim.model, self.d, [], [], []
        head = np.array([m.body(m.geom_bodyid[g]).name.endswith(('head', 'neck')) for g in self.env.human_geoms])
        for g in self.env.human_geoms:
            x, t = d.geom_xpos[g] + self.wrong, m.geom_type[g]
            h = m.geom_size[g][1] if t == mujoco.mjtGeom.mjGEOM_CAPSULE else 0.0
            along = d.geom_xmat[g].reshape(3, 3)[:, 2] * h
            a.append(x - along), b.append(x + along)
            r.append(m.geom_size[g][0] if t in (mujoco.mjtGeom.mjGEOM_CAPSULE, mujoco.mjtGeom.mjGEOM_SPHERE) else m.geom_rbound[g])
        return np.array(a), np.array(b), np.array(r), head

    def hands_on_person(self):
        """What the arms press on the person (N); how they press on each other is kept too."""
        m, d, f, on = self.env.sim.model, self.d, np.zeros(6), [0.0, 0.0]
        if not hasattr(self, 'kind'):
            self.kind = np.zeros(m.ngeom, int)
            self.kind[list(self.env.human_geoms)] = 4
            for k, s in enumerate(SIDES):
                self.kind[self.robot[s]['geoms']] = 1 + k
        for i in range(d.ncon):
            a, b = d.contact[i].geom
            k = {self.kind[a], self.kind[b]} if a >= 0 and b >= 0 else set()
            if k in ({1, 4}, {2, 4}, {1, 2}):
                mujoco.mj_contactForce(m, d, i, f)
                on[k == {1, 2}] += float(np.linalg.norm(f[:3]))
        self.worst[0], self.worst[4] = max(self.worst[0], on[0]), max(self.worst[4], on[1])
        return on[0]

    def pulls(self):
        """The force of each clamp on the gown (N), as a sensor in the wrist would read it."""
        d, out = self.d, {}
        for s in SIDES:
            k = (d.efc_type == int(mujoco.mjtConstraint.mjCNSTR_EQUALITY)) & np.isin(d.efc_id, self.g.grips[s])
            f = d.efc_force[k]
            out[s] = f.reshape(-1, 3).sum(axis=0) + self.rng.normal(size=3) * self.armway['noise'] if len(f) else np.zeros(3)
        return out

    def feel(self):
        """With ``feel`` the arms go only by the pull in their own wrists, less half the gown's weight each, times ``times``, over the last half second."""
        if not self.armway['feel']:
            return self.now
        if not hasattr(self, 'rng'):
            self.rng, self.half, self.pulled = np.random.default_rng(359), np.array([0, 0, 0.5 * 9.81 * float(self.g.mass.sum())]), []
        self.pulled.append(sum(float(np.linalg.norm(f - self.half)) for f in self.pulls().values()))
        return self.armway['times'] * float(np.mean(self.pulled[-5:]))

    def seen_from(self, s, people):
        r = self.robot[s]
        return (people[0] - r['p']) @ r['R'], (people[1] - r['p']) @ r['R'], people[2], people[3]

    def expected(self, s):
        """The clamp's path as the script will ask for it if nothing pulls: places and widths, every 5 cm or 10 degrees."""
        w, a = self.way, self.arm(s)
        way = np.array([a.tip + w['thread'] * a.along, a.tip, a.elbow, a.elbow + w['reach'] * (a.shoulder - a.elbow)])
        rest = self.hand[s] - self.opening(s)
        place = [self.hand[s]] + [p + rest for p in way]
        width = [self.look[s]] * 5
        for f in (0.25, 0.5, 0.75, 1.0):
            p, d, _ = self.over_place(s, f, 0.0, place[4], place[4] + self.long[s] * self.look[s])
            place.append(p), width.append(d)
        P, W = [place[0]], [width[0]]
        for p0, p1, w0, w1 in zip(place, place[1:], width, width[1:]):
            n = max(1, int(max(np.linalg.norm(p1 - p0) / 0.05, np.arccos(np.clip(w0 @ w1, -1, 1)) / 0.17)))
            for i in range(1, n + 1):
                P.append(p0 + (p1 - p0) * i / n)
                v = w0 + (w1 - w0) * i / n
                W.append(v / np.linalg.norm(v))
        return np.array(P), np.array(W)

    def choose(self, s, people):
        r = self.robot[s]
        P, W = self.expected(s)
        r['tree'] = cKDTree((self.chair - r['p']) @ r['R'])
        self.start[s] = plan(r['model'], (P - r['p']) @ r['R'], W @ r['R'], self.seen_from(s, people), r['tree'])
        return self.start[s][0]

    def put(self):
        """Before the start: the arms jump to where the hands are, and take hold of the gown there. Then: the joints are driven."""
        if not hasattr(self, 'robot'):
            self.env.sim.forward()
            self.setup()
            self.start, people = {}, self.person()
            m, d = self.env.sim.model, self.d
            for s in SIDES:
                q = self.choose(s, people)
                d.qpos[self.robot[s]['q']], d.ctrl[self.robot[s]['u']], self.robot[s]['now'] = q, q, q
            mujoco.mj_kinematics(m, d)
            for s in SIDES:
                c, i = self.robot[s]['clamp'], self.g.mocap[s]
                for q in self.g.grips[s]:
                    m.eq_obj2id[q] = c
                    m.eq_data[q, 3:6] = d.xmat[c].reshape(3, 3).T @ (d.xpos[m.eq_obj1id[q]] - d.xpos[c])
            self.seen = people
            return
        self.ticks += 1
        if self.ticks % self.armway['rate']:
            return
        dt = self.armway['rate'] * self.env.sim.timestep
        if self.ticks % (self.armway['rate'] * 5) == 0:
            self.seen = self.person()
        for s in SIDES:
            r = self.robot[s]
            p, w = (self.hand[s] - r['p']) @ r['R'], self.width[s] @ r['R']
            r['now'], r['miss'], r['bend'], r['near'] = r['model'].turn(r['now'], p, w, self.seen_from(s, self.seen), r['tree'], SPEED * dt)
            self.d.ctrl[r['u']] = r['now']
