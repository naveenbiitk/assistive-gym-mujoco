"""The Jaco of card 360 gives a drink by sight (card 364): it looks, plans round what it has seen, and keeps looking."""
import mujoco
import numpy as np
from scipy.spatial import ConvexHull, cKDTree

from tools.drinking.cups import RIM_HEIGHT, RIM_RADIUS
from tools.drinking.robot import Arm
from tools.sight.eyes import Eyes
from tools.sight.way import PatientSips


AVERAGE_MOUTH = (0.0, -0.08, 1.19)            # m, mean of the practice people


class PatientArm(Arm):
    """Told everything, as in card 360, but with a person who may move: the reference for the seeing arm."""

    def __init__(self, env, **kw):
        super().__init__(env, ways=PatientSips, **kw)
        self.planned_for = None

    def replan_if_moved(self):
        if self.way.stage == 'bring' and self.plan is not None and len(self.way.seen) >= 3:
            mouth = np.mean(self.way.seen[-3:], axis=0)[:3]
            if self.planned_for is None:
                self.planned_for = mouth
            elif np.linalg.norm(mouth - self.planned_for) > 0.015:
                self.plan, self.planned_for = self.look_ahead(), mouth

    def __call__(self):
        self.replan_if_moved()
        before = self.way.stage
        action = super().__call__()
        if before == 'follow' and self.way.stage == 'touch' and self.plan is not None:
            # the head is somewhere else now: which posture near this one keeps the arm clear at the end?
            new = self.look_ahead()
            if new is not None and np.abs(new[3] - self.env.robot_joint_angles()).max() < 0.8:
                self.plan = new
        return action

    def report(self):
        out = super().report()
        return dict(out, pauses=self.way.pauses, stage=self.way.stage)


class AverageArm(PatientArm):
    """Never looks at the face: it gives the drink where an average person's mouth would be, looking straight ahead."""
    NORMAL, UP = np.array([0, -1.0, 0]), np.array([0, 0, 1.0])

    def __init__(self, env, **kw):
        super().__init__(env, source=lambda: (np.array(AVERAGE_MOUTH), self.NORMAL, self.UP), **kw)


class SeeingArm(PatientArm):
    """Told nothing about the person. ``places``: its cameras; ``blind_after``: s after which it no longer looks."""
    FIRST = 6                 # pictures before it plans
    EVERY = 2                 # afterwards it looks at every second control step, five times a second
    SKIN = 0.008              # m: how far the skin may be from the nearest measured point

    def __init__(self, env, places=('chair',), calibrate=True, watch_cup=True, blind_after=None, perfect=False, **kw):
        self.eyes = Eyes(env, env.sim_seed, places=places, calibrate=calibrate, watch_cup=watch_cup, perfect=perfect)
        self.blind_after, self.ready, self.cloud = blind_after, False, None
        self.errors, self.lost, self.waited = [], 0, -1.0
        self.merit = -1.0
        super().__init__(env, source=self.eyes.face, **kw)
        self.prepare_links()

    # the parts of card 360's arm that were told something
    def look_at_cup(self):
        self.held = self.eyes.held if self.eyes.held is not None else self.eyes.in_hand(self.env.sim.data)

    def look_ahead(self):
        return super().look_ahead() if self.ready else None

    def __call__(self):
        eyes, now = self.eyes, self.env.iteration * self.env.control_dt
        if not self.ready or ((self.blind_after is None or now < self.blind_after) and self.env.iteration % self.EVERY == 0):
            eyes.look(learn=self.cup_is_far())
            self.lost += not eyes.found
        self.note()
        if not self.ready:
            if eyes.finder.R is not None and eyes.finder.merit < eyes.finder.SURE:
                eyes.finder.forget()                             # not sure that this is the face: look again from the start
            elif eyes.finder.seen >= self.FIRST:
                self.remember()
                for _ in range(3):
                    self.way.watch()
                self.ready = True
                self.plan, self.planned_for = self.look_ahead(), self.way.told()[0]
                self.waited, self.merit = now, eyes.finder.merit
            return np.zeros(self.env.action_robot_len, dtype=np.float32)
        return super().__call__()

    def cup_is_far(self):
        if self.eyes.finder.R is None:
            return True
        pos, R = self.cup()
        return np.linalg.norm(pos + RIM_HEIGHT * R[:, 1] - self.eyes.finder.mouth()) > 0.15

    # ------------------------------------------------------------------ what must not be touched
    def prepare_links(self):
        """Every moving link as the planes of its convex hull."""
        m = self.env.sim.model
        self.around = np.array(sorted(self.env.furniture_geoms), dtype=int)
        self.reach_sum = m.geom_rbound[self.own][:, None] + m.geom_rbound[self.around][None]
        self.hulls = []
        for g in self.own:
            if m.geom_type[g] != mujoco.mjtGeom.mjGEOM_MESH:
                raise ValueError('only mesh links are handled')
            k = m.geom_dataid[g]
            v = m.mesh_vert[m.mesh_vertadr[k]:m.mesh_vertadr[k] + m.mesh_vertnum[k]]
            self.hulls.append(np.unique(ConvexHull(v).equations.round(5), axis=0))

    def remember(self):
        """The person as points: what the camera saw, the whole known head where it was found, and the other side of the
        body, which the camera hardly sees, as the mirror image of the side it sees (the wheelchair's middle is x = 0)."""
        f = self.eyes.finder
        head = f.v[f.model.skin] @ f.R.T + f.t
        body = self.eyes.points[cKDTree(head).query(self.eyes.points)[0] > 0.04]
        p = np.vstack([self.eyes.points, head, body * [-1, 1, 1]])
        cell = np.unique((p / 0.015).round().astype(int), axis=0, return_index=True)[1]
        self.cloud = p[cell]
        # single stray points are no person
        near = cKDTree(p).query_ball_point(self.cloud, 0.02, return_length=True)
        self.cloud = self.cloud[near > 5]
        self.cloud_tree = cKDTree(self.cloud)

    def clearance(self, d):
        """As in card 360, but the person is what was seen: the smallest distance of a link's hull from a point."""
        m, least = self.env.sim.model, super().clearance(d)
        for g, planes in zip(self.own, self.hulls):
            near = self.cloud_tree.query_ball_point(d.geom_xpos[g], m.geom_rbound[g] + self.CLEAR + self.SKIN)
            if near:
                x = (self.cloud[near] - d.geom_xpos[g]) @ d.geom_xmat[g].reshape(3, 3)
                least = min(least, float((x @ planes[:, :3].T + planes[:, 3]).max(1).min()) - self.SKIN)
        return least

    # ------------------------------------------------------------------ for the record only, never used by the robot
    def note(self):
        env, eyes = self.env, self.eyes
        if eyes.finder.R is None:
            return
        d, s = env.sim.data, env.tool_tip_site
        lip = lambda pos, R: pos + RIM_HEIGHT * R[:, 1] - RIM_RADIUS * R[:, 2]
        true = lip(d.site_xpos[s], d.site_xmat[s].reshape(3, 3))
        cup = lip(*eyes.cup(d)) - true
        mouth = eyes.finder.mouth() - env.target_pos
        self.errors.append((env.iteration, np.linalg.norm(mouth), np.linalg.norm(mouth - cup), eyes.finder.trust, np.linalg.norm(true - env.target_pos)))

    def report(self):
        env, d = self.env, self.env.sim.data
        held, first = self.eyes.in_hand(d), self.held_first
        gone = float(np.linalg.norm(held[0] - first[0]))
        e = np.array(self.errors) if self.errors else np.full((1, 5), np.nan)
        close = e[e[:, 4] < 0.04]
        mm = lambda x: round(1000 * float(np.median(x)), 1) if len(x) else -1.0
        return dict(slip_mm=round(1000 * gone, 1), slip_deg='', dropped=int(gone > 0.03),
                    planned_clear=None if self.plan is None else round(float(self.plan[1]), 3), yaw=self.way.yaw,
                    pauses=self.way.pauses, stage=self.way.stage, mouth_mm_start=mm(e[5:10, 1]), mouth_mm=mm(close[:, 1]),
                    mouth_to_cup_mm=mm(close[:, 2]), mouth_to_cup_mm_90=round(1000 * float(np.percentile(close[:, 2], 90)), 1) if len(close) else -1.0,
                    merit=round(float(self.merit), 2), trust_least=round(float(e[:, 3].min()), 2), blind=self.lost, waited=round(self.waited, 1))

    def close(self):
        self.eyes.close()
