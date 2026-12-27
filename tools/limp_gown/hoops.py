"""What the limp-arm gown's script takes over from card #425's as it was on 25 December (commit 5f0beac2), when card #405 was built on it.

Cards #425 (its end), #457 and #492 went on in tools/cotton_gown/dress.py for a person with two good arms. Here the older movements stay as they were, so that cards #405 and #442 give their
numbers again (hub card #469).
"""
import numpy as np

from assistive_mujoco.envs.human_creation import body_name
from tools.cotton_gown.dress import about_z, capped, rotvec, turned, unit
from tools.cotton_gown.pattern import AROUND, HALF
from tools.cotton_gown.scene import OUT, OVER, SIDES, UNDER, UP, frame_of
from tools.gown.lock import CATCH, HOLD, TIP
from tools.gown.scene import Arm, up_the_arm

V = dict(pose='level', wrong=0.02, start=0.22, side=0.08, near=0.015, before_feet=0.35, yaw=0.8, into=0.07, speed=0.09, rise=0.03, aside=0.5, inwards=0.4, inner=0.02, end=-0.015, entry=0.045, gap=0.003, back_turn=0.2, before=0.07, turn=0.11, soft=8.0, hard=13.0, together=0.05, vmax=0.25, wmax=1.0,
         tab=0.0, longer=0.0, back=0.075, high=0.13, vlock=0.10, tie=30.0, limit=60.0, patience=6.0, clear=0.012, give=0.4, side_out=0.30, door=0.6, vout=0.12, after=10.0, magnet=HOLD, fabric='cotton', wide=0.0, lock=1.0, hoop=1.0, stir=0.015, stir_hz=1.2)
# as in tools/cotton_gown/dress.py; longer: m added to the tab that ``TABS`` gives

TABS = ((0.105, 0.12), (9.0, 0.145))                         # m: shoulders up to this radius get tabs of this length


class Dresser:
    def arm(self, s):
        a = Arm(self.env, s)
        for k in ('shoulder', 'elbow', 'wrist', 'tip'):
            setattr(a, k, getattr(a, k) + self.wrong)
        return a

    def neck_at(self):
        return self.d.xpos[self.m.body(body_name('neck')).id] + self.wrong

    def path(self, s):
        """Places of the hoop's middle along the arm (the fourth is the elbow), how far each is, and the arm."""
        v, a = self.v, self.arm(s)
        aside = min(v['side'], max(0.0, 0.98 * HALF * self.wide - abs(a.tip[0]))) * frame_of(s, a.along)[:, 0]      # no further apart than the gown's front is wide
        P = np.array([a.tip + v['start'] * a.along + aside, a.tip + v['near'] * a.along + aside, a.tip + v['near'] * a.along, a.elbow, a.shoulder + (self.shoulder_r + v['gap']) * unit(a.elbow - a.shoulder)]) + np.outer([0, 0, 0, 0.5, 1], [0, 0, v['rise']])
        return P, np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]), a

    def goal_on_arm(self, s, at):
        P, far, a = self.path(s)
        x = float(np.interp(at, [far[3] - self.v['before'], far[3] + self.v['turn']], [0, 1]))
        look = unit((1 - x) * unit(a.elbow - a.wrist) + x * unit(a.shoulder - a.elbow))
        p = np.array([np.interp(at, far, P[:, k]) for k in range(3)])
        R = frame_of(s, look)
        p = p - float(np.interp(at, [far[2] + self.v['near'] + self.v['into'], far[3], far[-1]], [self.v['entry'], self.v['inner'], self.v['end']])) * R[:, 0]
        c = float(np.interp(at, [far[2], far[2] + self.v['near'] + self.v['into'], far[3], far[-1]], [self.v['yaw'], 0, 0, -self.v['back_turn']]))
        swing = float(np.interp(at, [far[2], far[2] + self.v['near'] + self.v['into'], far[3], 0.7 * far[3] + 0.3 * far[-1], far[-1]], [0, -self.v['aside'], 0, 0, self.v['inwards'] - self.v['back_turn']]))
        return p, R @ about_z(c), swing, far

    def tip_of(self, s, p, R, a):
        """Where the tip is when the tool stands there."""
        return p + UP[s] * self.g.r * R[:, 2] + (self.g.long + self.v['tab']) * (np.cos(a) * R[:, 1] - np.sin(a) * R[:, 0])

    def tip(self, s):
        p, u = self.g.clamp_line(s)
        return p + (self.g.long + self.v['tab']) * u

    def magnets(self):
        """As in tools/gown/lock.py."""
        if self.phase == 'lock' and not self.caught:
            self.tips_apart = min(self.tips_apart, float(np.linalg.norm(self.tip('left') - self.tip('right'))) - 2 * TIP)
            if self.tips_apart < CATCH and self.v['lock']:
                chain, self.around = 2 * self.v['tab'] + 2 * TIP + CATCH, float(self.d.ten_length[self.g.neck])
                self.m.tendon_range[self.g.neck], self.m.tendon_rgba[self.g.neck, 3], self.m.tendon_group[self.g.neck] = [0, max(chain, self.around)], 1, 0
                self.caught = True
        elif self.caught and not self.gave:
            pull = self.g.strap_on_neck() / 2
            self.magnet_n = max(self.magnet_n, pull)
            if pull > self.v['magnet']:
                self.m.tendon_range[self.g.neck] = [0, 9.0]
                self.gave = True

    def take_hold(self):
        for s in SIDES:
            self.g.put_hand(s, self.p[s], self.R[s], jump=True)

    def move(self):
        """Every physics step: each tool goes towards its goal, no faster than it may."""
        dt = self.env.sim.timestep
        for s in SIDES:
            p, R, a = self.goal[s]
            self.p[s] = self.p[s] + capped(p - self.p[s], self.v['vmax'] * dt)
            self.R[s] = turned(self.R[s], capped(rotvec(R @ self.R[s].T), self.v['wmax'] * dt))
            self.swing[s] += float(np.clip(a - self.swing[s], -self.v['wmax'] * dt, self.v['wmax'] * dt))
            self.d.ctrl[self.g.motor[s]] = self.swing[s]
        self.drive()

    def drive(self):
        for s in SIDES:
            self.g.put_hand(s, self.p[s], self.R[s])

    def pace(self):
        v = self.v
        return float(np.clip((v['hard'] - self.now) / (v['hard'] - v['soft']), -0.3, 1))

    def behind(self, s):
        p, R, a = self.goal[s]
        q, Q = self.g.pose(s)
        return float(np.linalg.norm(p - q)) + 0.1 * float(np.linalg.norm(rotvec(R @ Q.T))) + 0.1 * abs(a - self.d.qpos[self.g.swing[s]])

    def way_out(self, s, p, R, a):
        """How the tool leaves, for a hoop that is open only towards the person's middle: the clamp swings back over the shoulder, the hoop swings out from under the arm about its own top like a
        door, and then the arm goes out through its opening."""
        ends = [2 * np.pi * k / AROUND for k in (-OVER, AROUND // 2 + UNDER)]
        A, B = ((self.g.r + OUT) * np.array([np.sin(e), np.cos(e)]) for e in ends)      # the hoop's two ends: outwards, up
        out = np.array([B[1] - A[1], A[0] - B[0]]) / np.linalg.norm(A - B)              # the way that the arm goes through the opening, as seen from the hoop
        out = out if out[0] < 0 else -out
        c = UP[s] * self.v['door']
        top, R1 = p + UP[s] * self.g.r * R[:, 2] + [0, 0, 0.01], R @ np.array([[np.cos(c), 0, -np.sin(c)], [0, 1, 0], [np.sin(c), 0, np.cos(c)]])
        p1 = top - UP[s] * self.g.r * R1[:, 2]
        arm = self.arm(s)
        q, d = R1.T @ (arm.elbow - p1), R1.T @ (arm.shoulder - arm.elbow)
        now = (q - q[1] / d[1] * d)[[0, 2]] * [1, UP[s]]
        axes = lambda v: R1 @ np.array([v[0], 0, UP[s] * v[1]])                                          # noqa: E731
        first = axes(now - 0.5 * (A + B) + 0.6 * self.g.r * out)
        first[2] = max(first[2], 0.0)                        # never down on the person
        return [(p + [0, 0, 0.01], R, 0.0), (p1, R1, 0.0), (p1 + first, R1, 0.0), (p1 + first - axes(self.v['side_out'] * out), R1, 0.0)]

    def leave(self):
        v, self.phase = self.v, 'let go'
        for s in SIDES:
            self.g.let_go(s)
        for k in range(3):
            for s in SIDES:
                self.g.open_rods(s, (k + 1) / 3)
            self.step()
        way, fast = {s: self.way_out(s, *self.goal[s]) for s in SIDES}, v['vmax']
        v['vmax'] = v['vout']
        for k in range(len(way['left'])):
            for s in SIDES:
                self.goal[s] = way[s][k]
            for _ in range(50):
                self.step()
                if max(self.behind(s) for s in SIDES) < 0.03:
                    break
        v['vmax'] = fast
        self.row.update(out_l=up_the_arm(self.env, 'left'), out_r=up_the_arm(self.env, 'right'))
