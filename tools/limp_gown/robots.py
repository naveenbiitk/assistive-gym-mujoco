"""Three robot arms take the place of the three ideal hands (hub card #405).

A KUKA iiwa 14 carries the slim hand and holds the limp arm, as in card #369 (tools/limp_arm/robots.py). Two Sawyers carry the hoops, as in card #425 (tools/cotton_gown/arms.py). The script
is the same as in dress.py. What is real now: the arms' reach, joint ranges, speeds, the weight of the tools and the motors' torques; and no link may touch the person, the chair or another arm.
"""
import mujoco
import numpy as np

from assistive_mujoco.envs.human_creation import PREFIX
from tools.cotton_gown import arms as sawyers
from tools.cotton_gown.arms import SPEED, ArmDresser
from tools.cotton_gown.dress import rotvec
from tools.cotton_gown.scene import SIDES
from tools.limp_arm import hands, slim
from tools.limp_arm.robots import ARMS, SLIM_ON_FLANGE, Robot
from tools.limp_arm.scene import TOOL_BIT, norm
from tools.limp_gown.dress import Light, ThreeHands, Tools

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
        r, at = self.a, self.root(self.at, self.R, self.jaws.want)
        self.d.qpos[r.cadr] = self.d.ctrl[r.cact] = r.stand(self.wrist(at, self.R))
        self.d.qpos[r.adr] = r.settle(self.m, self.d, at, self.R)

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
        self.armway = dict(sawyers.WAY, spare=0.6, worth=1.5, enough=2.35, tries=100, **(armway or {}))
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
        """As card #425's, with the place where the good side's tool waits."""
        way = super().expected(s)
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

    def drive(self):
        self.give_way()
        self.ticks += 1
        if self.ticks % 5 == 0:
            shape = self.person_shape()
            self.seen = {s: self.seen_from((self.robot[s]['p'], self.robot[s]['R']), shape) for s in SIDES}
        for s in SIDES:
            r = self.robot[s]
            far = [norm(p - self.p[s]) + 0.1 * norm(rotvec(R @ self.R[s].T)) for p, R in self.planned[s]]
            self.model.like = r['posture'][int(np.argmin(far))]      # the spare joint stays near the posture that was found good for this place
            r['now'], r['miss'], r['bend'], near = self.model.turn(r['now'], (self.p[s] - r['p']) @ r['R'], r['R'].T @ self.R[s], self.seen[s], SPEED * hands.STEP)
            self.d.ctrl[r['u']] = r['now']
            self.near, self.miss = min(self.near, near), max(self.miss, r['miss'])
        self.model.like = None

    def take_hold(self):
        self.shy, self.at = {s: np.zeros(3) for s in SIDES}, {s: 0.0 for s in SIDES}
        self.env.sim.forward = lambda: mujoco.mj_forward(self.m, self.d)
        super().take_hold()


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
