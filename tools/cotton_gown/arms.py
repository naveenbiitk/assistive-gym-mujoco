"""Two Sawyer arms carry the tools in place of the ideal hands (hub card #425).

The tool's stem lies in line with the arm's last joint, as in card #420, so the hoop turns at the elbow by that joint alone. Each arm stands at one side of the chair. Where, and in which
posture it starts, is chosen before from the told place of the person: of several tries the one from which the tool's whole way is in reach and the links keep furthest away. The postures
along that way are kept: a Sawyer has seven joints for the tool's six numbers, and the one left over follows them, or a joint ends at its stop halfway. While it works, a small quadratic program in every physics step follows the tool's way and never lets a link come nearer to person or chair than it may (card #359's arms, tools/gown/robots.py).
"""
import mujoco
import numpy as np
from scipy.spatial import cKDTree

from assistive_mujoco.core.scene import attach_asset, freeze_joints
from assistive_mujoco.envs.agents.sawyer import Sawyer
from tools.cotton_gown.dress import Dresser, capped, rotvec, turned
from tools.cotton_gown.scene import OUT, SIDES, STEM, UP, quat
from tools.gown.robots import DAMP, JOINTS, LINKS, N, SPEED, STIFF, ArmDresser as Older

GRIPPER, GRIPPER_KG = 0.12, 0.45                             # m, kg: what stands between flange and stem
TORQUE = [40.0, 40.0, 20.0, 20.0, 6.0, 6.0, 4.0]             # N m, the most a joint may push: half or less of what the real arm can (80, 80, 40, 40, 9, 9, 9)
STAND = ((0.75, 1.45), (-1.1, 0.4), (0.55, 1.15), 1.2)      # m: how far to the side, before (-) or behind the shoulders, how high; rad that the arm may be turned away
WAY = dict(clear=0.10, tries=30, keep=0.3, enough=1.0, hold=1.0)          # hold: 1/s, how fast an arm that the gown pulls aside comes back to where it should be; keep: how firmly the joint left over follows the plan; enough: with less than this score it goes on looking, up to six times as long


def arm_spec():
    s = mujoco.MjSpec()
    attach_asset(s, Sawyer().asset, 'a/')
    s.delete(s.body('a/right_gripper_base'))
    hand = s.body('a/right_hand')
    hand.add_geom(name='a/gripper', type=mujoco.mjtGeom.mjGEOM_CAPSULE, fromto=[0, 0, 0.02, 0, 0, GRIPPER], size=[0.025, 0, 0], mass=GRIPPER_KG, rgba=[0.25, 0.25, 0.28, 1])
    probe = s.compile()
    freeze_joints(s, {}, [probe.joint(j).name for j in range(probe.njnt) if probe.joint(j).name[2:] not in JOINTS])
    return s


def tool_in_hand(radius):
    """The tool's frame in the flange's: its x points back along the stem to the flange."""
    return np.array([0, 0, GRIPPER + STEM + radius + OUT]), np.array([[0, 0, 1.0], [0, 1.0, 0], [-1.0, 0, 0]])


def add_arms(spec, gown):
    p, R = tool_in_hand(gown.r)
    for s in SIDES:
        f = spec.worldbody.add_frame(pos=[UP[s] * 1.0, -0.4, 0.8])
        spec.attach(arm_spec(), prefix=N % s, frame=f)
        for k, j in enumerate(JOINTS):
            name = N % s + 'a/' + j
            spec.joint(name).armature = 0.1 if k < 4 else 0.02
            u = spec.add_actuator(name=name, target=name, trntype=mujoco.mjtTrn.mjTRN_JOINT)
            u.set_to_position(kp=STIFF[k], kv=DAMP[k])
            u.forcelimited, u.forcerange = mujoco.mjtLimited.mjLIMITED_TRUE, [-TORQUE[k], TORQUE[k]]
        bits = (8, 17) if s == 'left' else (16, 9)            # an arm touches the person, the chair and the other arm; not itself, and not the gown
        for b in spec.bodies:
            if b.name.startswith(N % s):
                b.gravcomp = 1.0
                for x in b.geoms:
                    if x.contype or x.conaffinity:
                        x.contype, x.conaffinity = bits
        body = spec.body(N % s + 'a/right_hand').add_body(name=gown.n('hoop_' + s), pos=list(p), quat=list(quat(R)))
        gown.add_tool(spec, body, s, bits)


class Model:
    """The arm by itself, for its movements only."""

    def __init__(self, radius, way):
        s, (p, R) = arm_spec(), tool_in_hand(radius)
        s.body('a/right_hand').add_body(name='a/tool', pos=list(p), quat=list(quat(R)))
        self.m = m = s.compile()
        self.d, self.way = mujoco.MjData(m), way
        self.tool, self.links = m.body('a/tool').id, [m.body('a/' + k).id for k in LINKS]
        self.lo, self.hi = m.jnt_range.T
        ball, tube, stick = (int(t) for t in (mujoco.mjtGeom.mjGEOM_SPHERE, mujoco.mjtGeom.mjGEOM_CYLINDER, mujoco.mjtGeom.mjGEOM_CAPSULE))
        self.shapes = [(g, int(m.geom_bodyid[g]), 0.0 if m.geom_type[g] == ball else float(m.geom_size[g][1])) for g in range(m.ngeom)
                       if m.geom_bodyid[g] in self.links and m.geom_type[g] in (ball, tube, stick) and (m.geom_contype[g] or m.geom_conaffinity[g])]
        self.jp, self.jr, self.jk = np.zeros((3, 7)), np.zeros((3, 7)), np.zeros((3, 7))

    def at(self, q):
        self.d.qpos[:] = q
        mujoco.mj_kinematics(self.m, self.d)
        mujoco.mj_comPos(self.m, self.d)
        return self.d.xpos[self.tool].copy(), self.d.xmat[self.tool].reshape(3, 3).copy()

    def rooms(self, around):
        """For each link: how near it is to the person's body, head and legs, and the chair. Rows of (room beyond the least allowed (m), point, body, the way out), and the least room."""
        a, b, r, head, chair = around
        p, of, thick = [], [], []
        for g, link, half in self.shapes:
            for f in np.linspace(-1, 1, max(1, 2 * int(np.ceil(half / 0.06)) + 1)) if half else (0.0,):
                p.append(self.d.geom_xpos[g] + f * half * self.d.geom_xmat[g].reshape(3, 3)[:, 2]), of.append(link), thick.append(self.m.geom_size[g][0])
        p, of, thick = np.array(p), np.array(of), np.array(thick)
        t = np.clip(((p[:, None] - a) * (b - a)).sum(2) / np.maximum(((b - a) ** 2).sum(1), 1e-12), 0, 1)
        v = p[:, None] - (a + t[..., None] * (b - a))
        n = np.linalg.norm(v, axis=2)
        h, i = np.argmin(n - r, axis=1), np.arange(len(p))
        found = [(n[i, h] - r[h], v[i, h] / np.maximum(n[i, h], 1e-9)[:, None], 0.03)]
        for tree, least in ((head, 0.03), (chair, 0.01)):
            f, j = tree.query(p)
            found.append((f, (p - tree.data[j]) / np.maximum(f, 1e-9)[:, None], least))
        out, near = [], (9.0, None)
        for d, away, least in found:
            d = d - thick
            for link in np.unique(of):
                k = np.flatnonzero(of == link)
                k = k[np.argmin(d[k])]
                if d[k] < 0.15:
                    out.append((d[k] - least, p[k], link, away[k]))
                if d[k] < near[0]:
                    near = (d[k], (p[k], link, away[k]))
        return out, near

    def turn(self, q, p, R, around, most, share=0.2, like=None):
        """One step of the joints towards the tool's place that keeps the links off the person and the chair; the tool gives way, not the room. Returns the joints, both errors, the room."""
        x, X = self.at(q)
        ep, er = p - x, rotvec(R @ X.T)
        mujoco.mj_jac(self.m, self.d, self.jp, self.jr, x, self.tool)
        J = np.vstack([self.jp, 0.2 * self.jr])
        e = np.concatenate([ep, 0.2 * er])
        e = e * min(1.0, 0.15 / max(np.linalg.norm(e), 1e-9))
        g = 0.08 * (0.5 * (self.lo + self.hi) - q) / (self.hi - self.lo) ** 2 if like is None or self.way.get('both') else 0.0      # both: towards the joints' middles as well as after the plan (card #405)
        if like is not None:
            g = g + self.way['keep'] * (like - q)
        rows, (near, worst) = self.rooms(around)
        if near < self.way['clear']:
            mujoco.mj_jac(self.m, self.d, self.jk, None, worst[0], worst[1])
            g = g + 7.5 * (self.way['clear'] - near) * self.jk.T @ worst[2]
        H = np.linalg.inv(J.T @ J + 1e-3 * np.eye(7))
        dq = H @ (J.T @ e + 1e-3 * g)
        if rows:
            A = np.empty((len(rows), 7))
            for i, (_, at, link, away) in enumerate(rows):
                mujoco.mj_jac(self.m, self.d, self.jk, None, at, link)
                A[i] = away @ self.jk
            c = np.array([min(-share * room, 0.004) for room, *_ in rows]) - A @ dq
            if (c > 0).any():                                # least change of the step that keeps the room, by the dual
                G, m = A @ H @ A.T + 1e-6 * np.eye(len(rows)), np.zeros(len(rows))
                for _ in range(25):
                    for i in range(len(rows)):
                        m[i] = max(0.0, m[i] + (c[i] - G[i] @ m) / G[i, i])
                dq = dq + H @ A.T @ m
        dq = dq * min(1.0, float(np.min(most / np.maximum(np.abs(dq), 1e-9))))
        return np.clip(q + dq, self.lo + 0.02, self.hi - 0.02), float(np.linalg.norm(ep)), float(np.linalg.norm(er)), near


class ArmDresser(Dresser):
    ARMS = staticmethod(add_arms)
    mesh_points, chair_points, person_shape = Older.mesh_points, Older.chair_points, Older.person

    def __init__(self, person, kind='usual', watch=None, **v):
        self.armway = dict(WAY, **{k[4:]: v.pop(k) for k in list(v) if k.startswith('arm_')})
        self.miss, self.near, self.off = 0.0, 9.0, 0
        super().__init__(person, kind, watch, **v)

    def expected(self, s):
        """The tool's whole way as the script will ask for it if nothing presses: from where the gown is taken, along the arm, to the lock, and away."""
        far = self.goal_on_arm(s, 0.0)[-1]
        way = [(self.p[s], self.R[s])]
        way += [self.goal_on_arm(s, x)[:2] for x in np.linspace(0, far[-1], 18)]
        way = [(way[0][0] + x * (way[1][0] - way[0][0]), turned(way[0][1], x * rotvec(way[1][1] @ way[0][1].T))) for x in (0, 0.25, 0.5, 0.75)] + way[1:]
        first, off, tilt = self.tip_of(s, *self.goal_on_arm(s, far[-1])[:3]), np.zeros(3), self.tilt
        way += [self.lock_goal(s, far[-1], x, first, off)[:2] for x in np.linspace(0.15, 1, 7)]
        v, end = self.v, self.lock_goal(s, far[-1], 1.0, first, off)[:3]
        if v['haul']:                                        # and up onto the shoulder before it leaves (card #442)
            tab, leaning = v['tab'], self.leaning
            for x in (0.0, 0.5, 1.0):
                v['tab'], self.leaning = tab + x * min(0.0, v['haul'] - tab), v['haul_lean']
                end = self.lock_goal(s, far[-1], 1.0, first, off)[:3]
                way.append(end[:2])
            v['tab'], self.leaning = tab, leaning
        way += [w[:2] for w in self.way_out(s, *end)]
        self.tilt = tilt
        return way

    def seen_from(self, base, shape):
        p, R = base
        return (shape[0] - p) @ R, (shape[1] - p) @ R, shape[2], cKDTree((shape[3] - p) @ R), cKDTree((self.chair - p) @ R)

    def choose(self, s, model, shape):
        """The best of several stands and postures: (score, base place, base axes, joints at the start)."""
        rng, best, way = np.random.default_rng([425, self.person, s == 'left']), None, self.expected(s)
        mid = len(way) // 2
        order = (range(mid, len(way)), range(mid - 1, -1, -1))
        xs, ys, zs, away = STAND
        most, count = np.full(7, 0.2), 0
        for k in range(int(240 * self.armway['tries'])):
            fair = best is not None and best[0] > self.armway['enough']
            if fair and (count >= self.armway['tries'] or k >= 40 * self.armway['tries']) or count >= 6 * self.armway['tries']:
                break
            p = np.array([UP[s] * rng.uniform(*xs), rng.uniform(*ys), rng.uniform(*zs)])
            yaw, q = np.arctan2(*(way[mid][0] - p)[[1, 0]]) + rng.uniform(-away, away), rng.uniform(model.lo, model.hi)
            if best is not None and k % 2:                   # every other one near the best so far
                p, yaw, q = best[1] + rng.normal(size=3) * 0.08, best[6] + rng.normal() * 0.2, best[7] + rng.normal(size=7) * 0.1
                p = np.clip(p, *np.sort([[UP[s] * xs[0], ys[0], zs[0]], [UP[s] * xs[1], ys[1], zs[1]]], axis=0))
            R = np.array([[np.cos(yaw), -np.sin(yaw), 0], [np.sin(yaw), np.cos(yaw), 0], [0, 0, 1]])
            goals = [((q - p) @ R, R.T @ Q) for q, Q in way]
            around = self.seen_from((p, R), shape)
            for _ in range(40):
                q, e, t, near = model.turn(q, *goals[mid], around, np.full(7, 0.3), 0.6)
                if e < 0.004 and t < 0.02:
                    break
            if e > 0.02 or t > 0.1 or near < 0.03:
                continue
            count += 1
            half, first, miss, bend, room, margin, plan = q.copy(), q, 0.0, 0.0, near, 9.0, np.zeros((len(way), 7))
            for part in order:
                q = half.copy()
                for i in part:
                    for _ in range(12):
                        q, e, t, near = model.turn(q, *goals[i], around, most, 0.6)
                        if e < 0.004 and t < 0.03:
                            break
                    miss, bend, room, plan[i] = max(miss, e), max(bend, t), min(room, near), q
                    margin = min(margin, float(np.minimum(q - model.lo, model.hi - q).min()))
                    if miss > 0.06 or bend > 0.4:
                        break
                else:
                    first = q
                    continue
                break
            else:
                score = min(room, 0.12) / 0.12 + 0.5 * min(margin, 0.3) / 0.3 - 20 * max(0, miss - 0.01) - 4 * max(0, bend - 0.05)
                if best is None or score > best[0]:
                    best = (score, p, R, first, dict(score=round(score, 2), room=round(room, 3), miss=round(miss, 3), bend=round(bend, 3), margin=round(margin, 2), stand=p.round(2).tolist(), tried=count), (goals, plan), yaw, half)
                if score > 1.45:
                    break
        if best is None:
            raise RuntimeError('no stand from which the way is in reach')
        return best

    def take_hold(self):
        """Before the start: the arms jump to where the tools are."""
        m, d = self.m, self.d
        self.env.sim.forward()
        self.meshes = {}
        self.chair, shape = self.chair_points(), self.person_shape()
        self.model, self.robot = Model(self.g.r, self.armway), {}
        for s in SIDES:
            best = self.choose(s, self.model, shape)
            root = m.body(N % s + 'a/base').id
            assert m.body_parentid[root] == 0
            m.body_pos[root], m.body_quat[root] = best[1], quat(best[2])
            name = [N % s + 'a/' + j for j in JOINTS]
            r = self.robot[s] = dict(p=best[1], R=best[2], now=best[3], q=np.array([m.joint(k).qposadr[0] for k in name]), u=np.array([m.actuator(k).id for k in name]), like=best[4], goals=best[5][0], plan=best[5][1], along=0,
                                     geoms=[g for g in range(m.ngeom) if m.body(m.geom_bodyid[g]).name.startswith(N % s)])
            d.qpos[r['q']], d.ctrl[r['u']] = best[3], best[3]
            self.side_of[r['geoms']] = 1 + SIDES.index(s)
        mujoco.mj_kinematics(m, d)
        for s in SIDES:
            p, _ = self.g.pose(s)
            assert np.linalg.norm(p - self.p[s]) < 0.03, (s, p, self.p[s])
        self.seen = {s: self.seen_from((self.robot[s]['p'], self.robot[s]['R']), shape) for s in SIDES}
        self.ticks = 0
        self.arm_geoms = {g for s in SIDES for g in self.robot[s]['geoms']}
        self.counts.arms_too()

    def like(self, s, p, R):
        """The planned posture for this place of the tool: between the two planned places next to it, looked for near where it was before."""
        r = self.robot[s]
        lo, best = max(0, r['along'] - 2), (9.0, 0, 0.0)
        for i in range(lo, min(len(r['plan']) - 1, r['along'] + 4)):
            (a, A), (b, _) = r['goals'][i], r['goals'][i + 1]
            x = float(np.clip((p - a) @ (b - a) / max((b - a) @ (b - a), 1e-9), 0, 1))
            B = turned(A, x * rotvec(r['goals'][i + 1][1] @ A.T))
            miss = float(np.linalg.norm(p - a - x * (b - a))) + 0.1 * float(np.linalg.norm(rotvec(R @ B.T)))
            if miss < best[0] - 1e-6:
                best = (miss, i, x)
        _, i, x = best
        r['along'] = i
        return (1 - x) * r['plan'][i] + x * r['plan'][i + 1]

    def stay(self, s):
        super().stay(s)
        self.robot[s]['now'] = self.d.qpos[self.robot[s]['q']].copy()

    def leave(self):
        """Nothing has to be carried any more: the joints get softer, so that a tool that catches on the arm gives way."""
        for s in SIDES:
            u, x = self.robot[s]['u'], self.v['limp']
            self.m.actuator_gainprm[u, 0] *= x
            self.m.actuator_biasprm[u, 1] *= x
            self.m.actuator_biasprm[u, 2] *= x ** 0.5
        super().leave()

    def drive(self):
        self.ticks += 1
        if self.ticks % 5 == 0:
            shape = self.person_shape()
            self.seen = {s: self.seen_from((self.robot[s]['p'], self.robot[s]['R']), shape) for s in SIDES}
        for s in SIDES:
            r = self.robot[s]
            if self.phase in ('let go', 'alone'):
                r['held'] = np.zeros(3)
            elif self.latest < self.v['soft']:
                r['held'] = capped(r.get('held', np.zeros(3)) + self.armway['hold'] * self.env.sim.timestep * (self.p[s] - self.g.pose(s)[0]), 0.03)
            p, R = (self.p[s] + r.get('held', 0) - r['p']) @ r['R'], r['R'].T @ self.R[s]
            if 'want' not in r or self.ticks % 5 == 0:
                r['want'] = self.like(s, p, R)
            r['now'], r['miss'], r['bend'], near = self.model.turn(r['now'], p, R, self.seen[s], SPEED * self.env.sim.timestep, like=r['want'])
            self.d.ctrl[r['u']] = r['now']
            self.near = min(self.near, near)
            self.miss = max(self.miss, float(np.linalg.norm(self.g.pose(s)[0] - self.p[s])))
