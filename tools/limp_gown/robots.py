"""Three robot arms take the place of the three ideal hands (hub card #405).

A KUKA iiwa 14 carries the slim hand and holds the limp arm, as in card #369 (tools/limp_arm/robots.py). Two Sawyers carry the hoops, as in card #425 (tools/cotton_gown/arms.py). The script
is the same as in dress.py. What is real now: the arms' reach, joint ranges, speeds, the weight of the tools and the motors' torques; and no link may touch the person, the chair or another arm.
"""
import mujoco
import numpy as np

from assistive_mujoco.envs.human_creation import PREFIX
from tools.cotton_gown import arms as sawyers
from tools.cotton_gown.arms import JOINTS, SPEED, ArmDresser, Model, N
from tools.cotton_gown.dress import rotvec
from tools.cotton_gown.scene import SIDES, UP, quat
from tools.limp_arm import hands, slim
from tools.limp_arm.robots import ARMS, LIMIT, SLIM_ON_FLANGE, Robot
from tools.limp_arm.scene import TOOL_BIT, frame, norm
from tools.limp_gown.dress import Light, ThreeHands, Tools

STAND = ((0.75, 1.25), (-1.0, 0.5), (0.55, 1.05), 1.2)      # m: how far to the side, before (-) or behind the shoulders, how high; rad that a Sawyer may be turned away
PEDESTAL = 0.18                                             # m, a Sawyer's: how far it reaches round its middle
BIT = 16                                                     # the iiwa's; the Sawyers have 8 and 16 of their own and look for 8 or 16 of the others


class Holder:
    """The iiwa instead of the first ideal hand. Goes before ThreeHands or Light."""
    SLIM, TITLE = 'a_tool', 'an iiwa 14 holds the arm, two Sawyers dress'

    def __init__(self, who=None, watch=None, **way):
        self.arms = {**ARMS, **{k[2:]: way[k] for k in way if k[:2] == 'i_' and k[2:] in ARMS}}
        self.ways = {k: way.pop(k) for k in list(way) if k[:2] in ('i_', 's_')}
        way = {'long': self.arms['long'], 'damp': self.arms['damp_a'], **way}
        super().__init__(who, watch, **way)

    def add_slim(self, spec):
        w = self.arms
        for g in spec.geoms:
            if g.type == mujoco.mjtGeom.mjGEOM_PLANE:
                g.conaffinity |= TOOL_BIT
        self.a = Robot('a', w['base_a'], w['rest_a'], BIT, BIT | TOOL_BIT, w['track_a'], 0)
        slim.add(spec, self.a.build(spec, [0, 0, w['long']], SLIM_ON_FLANGE), self.cup, self.way['tube'], w['long'], bits=BIT)

    def bind_tools(self):
        self.a.bind(self.m)
        self.away, self.ticks, self.least = np.zeros(7), 0, 9.0
        super().bind_tools()
        self.is_tool |= self.a.links

    def park(self):
        self.d.qpos[self.a.adr], self.d.qvel[self.a.dof] = 0, 0

    def wrist(self, at, R):
        return at - (self.arms['long'] + 0.126) * R[:, 1]

    def start(self):
        self.jaws.put(self.d)
        r = self.a
        q = self.posture() if self.mine['careful'] else None
        at = self.root(self.at, self.R, self.jaws.want)
        self.d.qpos[r.cadr] = self.d.ctrl[r.cact] = r.stand(self.wrist(at, self.R))
        self.d.qpos[r.adr] = r.settle(self.m, self.d, at, self.R) if q is None else q

    def way_ahead(self):
        """About where the slim hand will lead the limp hand: [(the cup's middle, the tube's turn)] while the arm is held up, and above the lap."""
        S, x = self.seen()[0], self.hold_place()
        lap = self.lap() + [0, 0, 0.06]
        L = self.lengths[0]
        out = []
        for h, down in ((x, 0.25), (lap, 0.9)):              # the elbow hangs under the line from hand to shoulder, on the lap nearly under the shoulder
            v = S - h
            e = h + 0.55 * v - [0, 0, down * L * 0.8]
            out.append((h, frame((e - h) / norm(e - h))))
        return out

    def posture(self):
        """The iiwa's joints at the start, and how far off the slim hand waits: of several postures that reach its first place the one from which the whole way can be gone without a joint coming
        to its end. The first place is moved nearer to the hand when the arm can't reach it. Before, the arm started in the nearest posture to a place that was 24 cm out of its reach for some
        people, with two joints at their stops: the slim hand then stood across the body when the arm was up, and with it the gown (card #469)."""
        r, m, d, keep = self.a, self.m, self.d, self.d.qpos.copy()
        rng, best, tried = np.random.default_rng(469), None, 0
        for back in [b for b in (0.45, 0.36, 0.28, 0.20, 0.14, 0.10) if b <= self.mine['back']]:
            first = self.near - back * self.R[:, 1]
            at, found = self.root(first, self.R, self.jaws.want), []
            for k in range(40):
                d.qpos[r.cadr] = r.stand(self.wrist(at, self.R))
                d.qpos[r.adr] = np.clip(r.rest + (rng.normal(0, 0.8, 7) if k else 0), -0.9 * LIMIT, 0.9 * LIMIT)
                for i in range(100):
                    mujoco.mj_kinematics(m, d)
                    mujoco.mj_comPos(m, d)
                    e = r.follow(m, d, at, self.R, np.zeros(7), 0.2, 0.3)
                    if i > 30 and e[0] < 1e-4 and e[1] < 1e-3:
                        break
                q = d.qpos[r.adr].copy()
                if e[0] > 0.005 or e[1] > 0.03 or any(np.abs(q - f[1]).max() < 0.15 for f in found):
                    continue
                mujoco.mj_kinematics(m, d)
                mujoco.mj_collision(m, d)
                mujoco.mj_comPos(m, d)
                r.clear(m, d, 0.0)
                found.append((20 * max(0.0, 0.03 - r.room) + 0.05 * norm(q - r.rest), q))
            tried += len(found)
            for bad, q0 in sorted(found, key=lambda f: f[0])[:8]:
                end, miss = self.go_ahead(at, q0)
                bad += 5 * max(0.0, 0.10 - end) + 5 * miss
                if best is None or bad < best[0] - 0.02:
                    best = bad, q0, first, end, miss, back
            d.qpos[:] = keep
            if best is not None and best[3] > 0.05 and best[4] < 0.03 and best[0] < 0.6:
                break
        self.posed = None if best is None else (round(best[0], 2), round(best[3], 2), round(best[4], 3), best[5], tried)
        if best is None:
            return r.settle(m, d, self.root(self.at, self.R, self.jaws.want), self.R)
        self.at = best[2]
        self.last = self.at.copy()
        return best[1]

    def go_ahead(self, x0, q0):
        """From posture ``q0``, along the way to where the arm is held up and laid down: how near a joint comes to its end (a share of its range), and how far off the way the slim hand gets."""
        r, m, d = self.a, self.m, self.d
        d.qpos[r.adr] = q0
        R0, end, miss = self.R, 9.0, 0.0
        for x1, R1 in self.way_ahead():
            R1 = min((R1, R1 @ np.diag([-1.0, 1.0, -1.0])), key=lambda R: norm(hands.turn_between(R0, R)))      # noqa: B023    the two jaws are alike
            x1 = self.root(x1, R1, 0.0)
            way = self.between(x0, R0, x1, R1)
            for u in np.linspace(0.05, 1, 20):
                x, R = way(u)
                d.qpos[r.cadr] = r.stand(self.wrist(x, R))
                for _ in range(4):
                    mujoco.mj_kinematics(m, d)
                    mujoco.mj_comPos(m, d)
                    e = r.follow(m, d, x, R, np.zeros(7), 0.2, 0.2)
                end, miss = min(end, float(np.min(1 - np.abs(d.qpos[r.adr]) / LIMIT))), max(miss, e[0] + 0.3 * e[1])
            x0, R0 = x1, R1
        return end, miss

    def damp_inside(self, yes):
        """Long steps need the damping inside the solver: here in the joints."""
        self.m.dof_damping[self.a.dof] = np.array([60, 60, 40, 40, 15, 8, 4.0]) if yes else 0.0
        self.damped = bool(yes)

    def lead(self, goal, R):
        w, r = self.arms, self.a
        if self.ticks % 5 == 0:
            self.away = r.clear(self.m, self.d, w['near'], self.wrong, w['last'])
            self.least = min(self.least, r.room)
        self.ticks += 1
        r.roll(self.d, self.wrist(self.root(goal, R, self.jaws.bent), R), 0.15 * hands.STEP)
        f, t = self.wrench(goal, R)
        r.push(self.m, self.d, np.concatenate([f, t]), self.slim_at()[0], self.away, w)

    def row(self):
        r = super().row()
        r['more'] += ' | iiwa room %.3f torque %.2f speed %.2f' % (self.least, self.a.tried.max(), self.a.fast.max())
        return r


class LightArm(Holder, Light):
    pass


class ArmTools(Tools, ArmDresser):
    """The two hoops on two Sawyers."""

    def __init__(self, h, armway=None, **v):
        self.armway = dict(sawyers.WAY, both=1, spare=0.6, worth=1.5, enough=2.35, tries=100, fair=1.6, **(armway or {}))
        self.miss, self.near, self.off, self.reached = 0.0, 9.0, 0, True
        super().__init__(h, **dict(dict(lag=0.08, gentle=1.5, follow_good=0.0, entry=0.0, least=0.08), **v))      # a robot's joints give way more than an ideal hand
        self.side_of = np.zeros(self.m.ngeom + 1, int)

    def chair_points(self):
        m, d = self.m, self.d
        return np.vstack([d.geom_xpos[g] + self.mesh_points(g, 0.03) @ d.geom_xmat[g].reshape(3, 3).T for g in range(m.ngeom)
                          if m.geom(g).name.startswith('furniture/') and m.geom_dataid[g] >= 0 and m.geom_contype[g]])

    def person_shape(self):
        """The person, and beside them the lap cushion's corners and the arm that holds the limp hand."""
        a, b, r, head = super().person_shape()
        m, d, h = self.m, self.d, self.h
        A, B, Q = [], [], []
        for g in np.flatnonzero(h.a.links[:-1]):
            if m.geom_type[g] in (mujoco.mjtGeom.mjGEOM_CAPSULE, mujoco.mjtGeom.mjGEOM_CYLINDER, mujoco.mjtGeom.mjGEOM_SPHERE):
                x, z = d.geom_xpos[g], d.geom_xmat[g].reshape(3, 3)[:, 2] * (0.0 if m.geom_type[g] == mujoco.mjtGeom.mjGEOM_SPHERE else m.geom_size[g][1])
                A.append(x - z), B.append(x + z), Q.append(m.geom_size[g][0])
        x, X = h.tube_at()
        A.append(x.copy()), B.append(x - self.h.arms['long'] * X[:, 1]), Q.append(self.h.way['tube'])
        return np.vstack([a, A]), np.vstack([b, B]), np.concatenate([r, Q]), head

    def may_stand(self, p):
        """Not where the arm that holds the limp hand is, nor on its track (card #442: a pedestal had stood 15 mm inside that arm's elbow and pushed it, which pulled the shoulder with four times
        the arm's weight)."""
        m, d, h = self.m, self.d, self.h
        g = m.geom('a_track').id
        if np.all(np.abs(p[:2] - d.geom_xpos[g][:2]) < m.geom_size[g][:2] + PEDESTAL):
            return False
        for g in np.flatnonzero(h.a.links[:-1]):
            long = m.geom_type[g] in (mujoco.mjtGeom.mjGEOM_CAPSULE, mujoco.mjtGeom.mjGEOM_CYLINDER)
            z = d.geom_xmat[g].reshape(3, 3)[:, 2] * (m.geom_size[g][1] if long else 0.0)
            for x in np.linspace(d.geom_xpos[g] - z, d.geom_xpos[g] + z, 5):
                if x[2] < p[2] + 0.10 and norm(x[:2] - p[:2]) < PEDESTAL + (m.geom_size[g][0] if long else m.geom_rbound[g]) + 0.06:
                    return False
        return True

    def expected(self, s):
        """The tool's whole way as the script will ask for it if nothing presses: from where the gown is taken, over the place where the good side's tool waits, along the arm, to the lock, and away."""
        far = self.goal_on_arm(s, 0.0)[-1]
        way = [(self.p[s], self.R[s])]
        way += [self.goal_on_arm(s, x)[:2] for x in np.linspace(0, far[-1], 18)]
        first, off = self.tip_of(s, *self.goal_on_arm(s, far[-1])[:3]), np.zeros(3)
        way += [self.lock_goal(s, far[-1], x, first, off)[:2] for x in np.linspace(0.15, 1, 7)]
        way += [w[:2] for w in self.way_out(s, *self.lock_goal(s, far[-1], 1.0, first, off)[:3])]
        if s == 'right':
            way[0:1] = [way[0], self.wait_goal()[:2]]
        v = self.v
        if v['haul']:                                        # and with the way up onto the shoulder, before it leaves (card #442)
            end = self.goal_on_arm(s, 0.0)[-1][-1]
            first, tab, up, out = self.tip_of(s, *self.goal_on_arm(s, end)[:3]), v['tab'], [], len(self.way_out(s, *self.goal_on_arm(s, end)[:3]))
            for x in (0.0, 0.5, 1.0):
                v['tab'], self.leaning = tab + x * min(0.0, v['haul'] - tab), v['haul_lean']
                up.append(self.lock_goal(s, end, 1.0, first, np.zeros(3)))
            way = way[:-out] + [u[:2] for u in up] + [w[:2] for w in self.way_out(s, *up[-1][:3])]
            v['tab'], self.leaning = tab, 0.0
        self.planned = {**getattr(self, 'planned', {}), s: way}
        return way

    def choose(self, s, model, shape):
        """The best of several stands and postures: (score, base place, base axes, joints at the start)."""
        rng, best, way = np.random.default_rng([425, self.person, s == 'left']), None, self.expected(s)
        mid = len(way) // 2
        order = (range(mid, len(way)), range(mid - 1, -1, -1))
        xs, ys, zs, away = STAND
        most, count = np.full(7, 0.2), 0
        look, fair = self.h.mine['careful'], self.armway['fair']      # card #469: a poor stand is not taken before the search has gone on, every other time near the best one so far
        for k in range(int((200 if look else 40) * self.armway['tries'])):
            enough = best is not None and (not look or best[0] > fair)
            if count >= self.armway['tries'] and enough or count >= 4 * self.armway['tries']:
                break
            near_best = look and best is not None and k % 2
            p = np.array([UP[s] * rng.uniform(*xs), rng.uniform(*ys), rng.uniform(*zs)])
            if near_best:
                p = np.clip(best[1] + rng.normal(size=3) * 0.08, *np.sort([[UP[s] * xs[0], ys[0], zs[0]], [UP[s] * xs[1], ys[1], zs[1]]], axis=0))
            if not self.may_stand(p):
                continue
            yaw = np.arctan2(*(way[mid][0] - p)[[1, 0]]) + rng.uniform(-away, away)
            if near_best:
                yaw = best[6] + rng.normal() * 0.2
            R = np.array([[np.cos(yaw), -np.sin(yaw), 0], [np.sin(yaw), np.cos(yaw), 0], [0, 0, 1]])
            goals = [((q - p) @ R, R.T @ Q) for q, Q in way]
            around = self.seen_from((p, R), shape)
            q = rng.uniform(model.lo, model.hi) if not near_best else best[7] + rng.normal(size=7) * 0.1
            for _ in range(40):
                q, e, t, near = model.turn(q, *goals[mid], around, np.full(7, 0.3), 0.6)
                if e < 0.004 and t < 0.02:
                    break
            if e > 0.02 or t > 0.1 or near < 0.03:
                continue
            count += 1
            half, first, miss, bend, room, margin, posture = q.copy(), q, 0.0, 0.0, near, 9.0, {}
            for part in order:
                q = half.copy()
                for i in part:
                    for _ in range(12):
                        q, e, t, near = model.turn(q, *goals[i], around, most, 0.6)
                        if e < 0.004 and t < 0.03:
                            break
                    miss, bend, room = max(miss, e), max(bend, t), min(room, near)
                    margin = min(margin, float(np.minimum(q - model.lo, model.hi - q).min()))
                    posture[i] = q.copy()
                    if miss > 0.06 or bend > 0.4:
                        break
                else:
                    first = q
                    continue
                break
            else:
                score = min(room, 0.12) / 0.12 + self.armway['worth'] * min(margin, self.armway['spare']) / self.armway['spare'] - 20 * max(0, miss - 0.01) - 4 * max(0, bend - 0.05)
                if best is None or score > best[0]:
                    best = (score, p, R, first, dict(room=round(room, 3), margin=round(margin, 2), miss=round(miss, 3), bend=round(bend, 3), stand=p.round(2).tolist(), tried=count), [posture[i] for i in range(len(way))], yaw, half)
                if score > self.armway['enough']:
                    break
        if best is None:
            raise RuntimeError('no stand from which the way is in reach')
        return best

    def drive(self):
        self.give_way()
        self.ticks += 1
        if self.ticks % 5 == 0:
            shape = self.person_shape()
            self.seen = {s: self.seen_from((self.robot[s]['p'], self.robot[s]['R']), shape) for s in SIDES}
        for s in SIDES:
            r = self.robot[s]
            far = [norm(p - self.p[s]) + 0.1 * norm(rotvec(R @ self.R[s].T)) for p, R in self.planned[s]]
            like = r['posture'][int(np.argmin(far))]          # the spare joint stays near the posture that was found good for this place
            was = r['now']
            r['now'], r['miss'], r['bend'], near = self.model.turn(r['now'], (self.p[s] - r['p']) @ r['R'], r['R'].T @ self.R[s], self.seen[s], SPEED * hands.STEP, like=like)
            if self.h.mine['careful']:
                r['late'] = r.get('late', 0.0) + hands.STEP if r['miss'] > 0.06 else 0.0
                r['off'] = r['late'] > 1.0 or r.get('off', False) and r['miss'] > 0.03
                if r['off'] and near > 0.04:                 # it is stuck, 25 cm from its place once (card #469): it goes to the posture that was planned for here
                    r['now'] = was + np.clip(like - was, -SPEED * hands.STEP, SPEED * hands.STEP)
            self.d.ctrl[r['u']] = r['now']
            self.near, self.miss = min(self.near, near), max(self.miss, r['miss'])

    def take_hold(self):
        """Before the start: the arms jump to where the tools are."""
        self.shy, self.at = {s: np.zeros(3) for s in SIDES}, {s: 0.0 for s in SIDES}
        m, d = self.m, self.d
        mujoco.mj_forward(m, d)
        self.meshes = {}
        self.chair, shape = self.chair_points(), self.person_shape()
        self.model, self.robot = Model(self.g.r, self.armway), {}
        for s in SIDES:
            best = self.choose(s, self.model, shape)
            root = m.body(N % s + 'a/base').id
            assert m.body_parentid[root] == 0
            m.body_pos[root], m.body_quat[root] = best[1], quat(best[2])
            name = [N % s + 'a/' + j for j in JOINTS]
            r = self.robot[s] = dict(p=best[1], R=best[2], now=best[3], q=np.array([m.joint(k).qposadr[0] for k in name]), u=np.array([m.actuator(k).id for k in name]), like=best[4], posture=best[5],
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


class Arms(Holder, ThreeHands):
    LIGHT = LightArm

    def add_carriers(self, spec):
        sawyers.add_arms(spec, self.gown)

    def make_tools(self):
        return ArmTools(self, {k[2:]: v for k, v in self.ways.items() if k[:2] == 's_'}, **self.gownway)

    def bind_gown(self):
        super().bind_gown()
        for s in SIDES:
            self.is_tool[self.t.robot[s]['geoms']] = True

    def row(self):
        r = super().row()
        r['more'] += ' | Sawyers off %.3f room %.3f stands %s' % (self.t.miss, self.t.near, {s[0]: self.t.robot[s]['like'] for s in SIDES})
        return r
