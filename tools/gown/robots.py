"""Two Sawyer arms put the gown on in place of the ideal hands (card 359).

Each arm stands beside the chair and carries one wide clamp: two flat fingers, 16 to 17 cm long, that hold the gown along its shoulder seam, on a 32 cm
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

ARM = dict(base=(0.90, -0.05, 0.80), stem=0.32, angle=105.0, at=0.9, starts=30, clear=0.12, rate=1, feel=1, noise=0.2, times=2.4, times_over=2.0)
JOINTS = ['right_j%d' % i for i in range(7)]
LINKS = ['right_l0', 'right_l1', 'right_l2', 'right_l3', 'right_l4', 'right_l5', 'right_l6', 'right_hand']
TORQUE = [18.0, 18.0, 10.0, 12.0, 3.0, 3.0, 2.0]          # N m, the most a joint may push: a third more than the script ever needs, a fifth to a third of what the real arm can
SPEED = np.array([1.74, 1.33, 1.96, 1.96, 3.49, 3.49, 4.55]) * 0.6           # rad/s, 60 percent of the real arm's
WAY = dict(clear=0.045, round=1, reach=0.80, round_neck=0.09, away=(0.15, 0.0, 0.08))                                  # what the script does otherwise with arms: the clamp has a body now, so it keeps further off, and goes round the person's arm, not through it
STIFF, DAMP = [600.0, 600.0, 300.0, 300.0, 80.0, 80.0, 60.0], [70.0, 70.0, 32.0, 32.0, 6.0, 6.0, 4.0]                   # N m/rad and N m s/rad: soft, so that a touch stays light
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
        self.d, self.way, self.long = mujoco.MjData(m), way, long
        self.clamp, self.links = m.body('a/clamp').id, [m.body('a/' + k).id for k in LINKS]
        self.lo, self.hi = m.jnt_range.T
        ball, tube = int(mujoco.mjtGeom.mjGEOM_SPHERE), int(mujoco.mjtGeom.mjGEOM_CYLINDER)
        self.shapes = [(g, int(m.geom_bodyid[g]), 0.0 if m.geom_type[g] == ball else float(m.geom_size[g][1])) for g in range(m.ngeom)
                       if m.geom_bodyid[g] in self.links and m.geom_type[g] in (ball, tube) and (m.geom_contype[g] or m.geom_conaffinity[g])]
        self.jp, self.jr, self.jk = np.zeros((3, 7)), np.zeros((3, 7)), np.zeros((3, 7))

    def at(self, q):
        self.d.qpos[:] = q
        mujoco.mj_kinematics(self.m, self.d)
        mujoco.mj_comPos(self.m, self.d)
        return self.d.xpos[self.clamp].copy(), self.d.xmat[self.clamp].reshape(3, 3).copy()

    def body_points(self):
        """Points every 6 cm or less inside the links' own shapes (spheres and cylinders), the link each belongs to and how thick it is there."""
        out, of, thick = [], [], []
        for g, link, half in self.shapes:
            for f in np.linspace(-1, 1, max(1, 2 * int(np.ceil(half / 0.06)) + 1)) if half else (0.0,):
                out.append(self.d.geom_xpos[g] + f * half * self.d.geom_xmat[g].reshape(3, 3)[:, 2])
                of.append(link), thick.append(self.m.geom_size[g][0])
        return np.array(out), of, np.array(thick)

    def stem_points(self):
        """Points along the stem, from the flange to 8 cm before the clamp."""
        x, z = self.d.xpos[self.links[-1]], self.d.xmat[self.links[-1]].reshape(3, 3)[:, 2]
        n = max(2, int((self.way['stem'] - 0.08) / 0.04) + 1)
        return x + np.linspace(0.02, self.way['stem'] - 0.08, n)[:, None] * z, [self.links[-1]] * n, 0.018

    def rooms(self, around):
        """For each link, the stem and the clamp: how near it is to the person's body, head and the chair. Rows of (room beyond the least allowed (m), point, body, the way out),
        and the least room of the links."""
        a, b, r, head, chair = around
        x, X = self.d.xpos[self.clamp], self.d.xmat[self.clamp].reshape(3, 3)[:, 2]
        out, links = [], (9.0, None)
        for (p, of, radius), (to_body, to_head, to_chair) in ((self.body_points(), (0.02, 0.02, 0.0)), (self.stem_points(), (0.01, 0.03, 0.01)),
                                                              ((x + np.linspace(0, self.long, 5)[:, None] * X, [self.clamp] * 5, 0.011), (0.025, 0.025, 0.01))):
            arm, radius = np.ndim(radius) == 1, np.broadcast_to(radius, len(p))
            of = np.array(of)
            t = np.clip(((p[:, None] - a) * (b - a)).sum(2) / np.maximum(((b - a) ** 2).sum(1), 1e-12), 0, 1)
            v = p[:, None] - (a + t[..., None] * (b - a))
            n = np.linalg.norm(v, axis=2)
            h, i = np.argmin(n - r, axis=1), np.arange(len(p))
            found = [(n[i, h] - r[h], v[i, h] / np.maximum(n[i, h], 1e-9)[:, None], to_body)]
            for tree, least in ((head, to_head), (chair, to_chair)):
                f, j = tree.query(p)
                found.append((f, (p - tree.data[j]) / np.maximum(f, 1e-9)[:, None], least))
            for d, away, least in found:
                d = d - radius
                for link in np.unique(of):
                    k = np.flatnonzero(of == link)
                    k = k[np.argmin(d[k])]
                    if d[k] < 0.15:
                        out.append((d[k] - least, p[k], link, away[k]))
                    if arm and d[k] < links[0]:
                        links = (d[k], (p[k], link, away[k]))
        return out, links

    def turn(self, q, p, w, around, most, share=0.2):
        """One step of the joints towards clamp place ``p`` and width ``w`` that keeps the arm, its stem and its clamp off the person and the chair; the clamp gives way, not the
        room. Of the room left, at most ``share`` is used up in a step. Returns the joints, both errors and the links' room."""
        x, X = self.at(q)
        ep, ew = p - x, np.cross(X[:, 2], w)
        if X[:, 2] @ w < 0:
            ew = ew / max(np.linalg.norm(ew), 1e-6)
        mujoco.mj_jac(self.m, self.d, self.jp, self.jr, x, self.clamp)
        J = np.vstack([self.jp, 0.3 * (np.eye(3) - np.outer(w, w)) @ self.jr])
        e = np.concatenate([ep, 0.3 * ew])
        e = e * min(1.0, 0.15 / max(np.linalg.norm(e), 1e-9))
        g = 0.08 * (0.5 * (self.lo + self.hi) - q) / (self.hi - self.lo) ** 2                 # what the spare joints would like: the middle of their range,
        rows, (near, worst) = self.rooms(around)
        if near < self.way['clear']:                                                          # the links far from the person,
            mujoco.mj_jac(self.m, self.d, self.jk, None, worst[0], worst[1])
            g = g + 7.5 * (self.way['clear'] - near) * self.jk.T @ worst[2]
        z = self.d.xmat[self.links[-1]].reshape(3, 3)[:, 2]                                   # and the stem from above
        if z[2] > -0.3:
            g = g - 0.3 * (z[2] + 0.3) * np.cross(self.jr.T, z)[:, 2]
        H = np.linalg.inv(J.T @ J + 3e-3 * np.eye(7))
        dq = H @ (J.T @ e + 3e-3 * g)
        if rows:
            A = np.empty((len(rows), 7))
            for i, (_, at, link, away) in enumerate(rows):
                mujoco.mj_jac(self.m, self.d, self.jk, None, at, link)
                A[i] = away @ self.jk
            c = np.array([min(-share * room, 0.004) for room, *_ in rows]) - A @ dq
            if (c > 0).any():                                                                 # least change of the step that keeps the room: a small quadratic program, by its dual
                G, m = A @ H @ A.T + 1e-6 * np.eye(len(rows)), np.zeros(len(rows))
                for _ in range(25):
                    for i in range(len(rows)):
                        m[i] = max(0.0, m[i] + (c[i] - G[i] @ m) / G[i, i])
                dq = dq + H @ A.T @ m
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


def plan(M, P, W, around, good=0.06):
    """(joints to start in, largest miss (m), largest turn missed (rad), nearest to the person or chair (m)): of several postures, the one from which
    the arm follows the whole expected path and keeps furthest away. All in the arm's frame."""
    best, rng = None, np.random.default_rng(359)
    for k in range(M.way['starts']):
        q = rng.uniform(M.lo, M.hi) if k else 0.5 * (M.lo + M.hi)
        q[0] = rng.normal(0, 0.6)
        miss, bend, near, first = 0.0, 0.0, 9.0, None
        for i, (p, w) in enumerate(zip(P, W)):
            for n in range(4 if i else 80):
                q, e, t, c = M.turn(q, p, w, around, np.full(7, 0.15), 0.6)
                if i == 0 and n > 10 and e < 0.002 and t < 0.02 and c > 0.1:
                    break
            first = q.copy() if i == 0 else first
            miss, bend, near = max(miss, e), max(bend, t), min(near, c, 0.3 * float(np.min(np.minimum(q - M.lo, M.hi - q)[:4])))        # 0.2 rad from the end of a big joint counts as 6 cm from the person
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
        self.meshes = {}
        self.chair = self.chair_points()
        self.ticks = self.off = 0

    def chair_points(self):
        m, d = self.env.sim.model, self.d
        return np.vstack([d.geom_xpos[g] + self.mesh_points(g, 0.03) @ d.geom_xmat[g].reshape(3, 3).T for g in self.env.furniture_geoms if m.geom_dataid[g] >= 0])

    def person(self):
        """The person as capsules (ends, radii) and the points of the head, as wrong as the arms are taken to be."""
        m, d, a, b, r, head = self.env.sim.model, self.d, [], [], [], []
        for g in self.env.human_geoms:
            x, X, t = d.geom_xpos[g] + self.wrong, d.geom_xmat[g].reshape(3, 3), m.geom_type[g]
            if t == mujoco.mjtGeom.mjGEOM_MESH:
                head.append(x + self.mesh_points(g) @ X.T)
            else:
                along = X[:, 2] * (m.geom_size[g][1] if t == mujoco.mjtGeom.mjGEOM_CAPSULE else 0.0)
                a.append(x - along), b.append(x + along), r.append(m.geom_size[g][0])
        return np.array(a), np.array(b), np.array(r), np.vstack(head)

    def mesh_points(self, g, apart=0.015):
        """Points over a mesh geom's surface, about ``apart`` (m) from each other, in its own frame."""
        m, k = self.env.sim.model, self.env.sim.model.geom_dataid[g]
        if (g, apart) not in self.meshes:
            v = m.mesh_vert[m.mesh_vertadr[k]:m.mesh_vertadr[k] + m.mesh_vertnum[k]]
            t = v[m.mesh_face[m.mesh_faceadr[k]:m.mesh_faceadr[k] + m.mesh_facenum[k]]]
            fine = [v]
            for i in range(9):
                for j in range(9 - i):
                    fine.append((i * t[:, 0] + j * t[:, 1] + (8 - i - j) * t[:, 2]) / 8)
            v = np.vstack(fine)
            self.meshes[g, apart] = v[np.unique(np.round(v / apart).astype(int), axis=0, return_index=True)[1]]
        return self.meshes[g, apart]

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

    def stuck(self):
        """Has a clamp been over 10 cm off its place for 1.5 s?"""
        self.off = self.off + 1 if max(self.robot[s].get('miss', 0.0) for s in SIDES) > 0.10 else 0
        return self.off > 15

    def feel(self):
        """With ``feel`` the arms go only by the pull in their own wrists, less half the gown's weight each, times ``times`` (over the shoulders ``times_over``), over the last half second."""
        if not self.armway['feel']:
            return self.now
        if not hasattr(self, 'rng'):
            self.rng, self.half, self.pulled = np.random.default_rng(359), np.array([0, 0, 0.5 * 9.81 * float(self.g.mass.sum())]), []
        self.pulled.append(sum(float(np.linalg.norm(f - self.half)) for f in self.pulls().values()))
        return self.armway['times_over' if self.phase == 'over the shoulders' else 'times'] * float(np.mean(self.pulled[-5:]))

    def seen_from(self, s, people):
        r = self.robot[s]
        return (people[0] - r['p']) @ r['R'], (people[1] - r['p']) @ r['R'], people[2], cKDTree((people[3] - r['p']) @ r['R']), r['tree']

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
        self.start[s] = plan(r['model'], (P - r['p']) @ r['R'], W @ r['R'], self.seen_from(s, people))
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
            self.seen = {s: self.seen_from(s, people) for s in SIDES}
            return
        self.ticks += 1
        if self.ticks % self.armway['rate']:
            return
        dt = self.armway['rate'] * self.env.sim.timestep
        if self.ticks % (self.armway['rate'] * 5) == 0:
            people = self.person()
            self.seen = {s: self.seen_from(s, people) for s in SIDES}
        for s in SIDES:
            r = self.robot[s]
            p, w = (self.hand[s] - r['p']) @ r['R'], self.width[s] @ r['R']
            r['now'], r['miss'], r['bend'], r['near'] = r['model'].turn(r['now'], p, w, self.seen[s], SPEED * dt)
            self.d.ctrl[r['u']] = r['now']
