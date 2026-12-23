"""The routine from the belt on its stand to the person on their feet. The robot moves things to places it knows, looks (``Eyes``) and feels; between the links of the chain it checks what came out."""
import math

import mujoco
import numpy as np
from scipy.interpolate import PchipInterpolator

import person as PP
import wrap
from place import DT, FACE, Place, mat, quat, times, turn, unit

ERRORS = dict(x=0.010, y=0.010, z=0.010, lean=math.radians(2), girth=0.03, height=0.01, belt_x=0.004, belt_y=0.004, belt_turn=math.radians(0.5), handles=0.006)      # the largest, m or a share
LATE = 0.1                                                             # s, how late the camera's picture of the person is
TIGHT = 30.0                                                           # N in the strap when the buckle's motor stops
LET = {8: 6.0, 6: 6.0, 4: 10.0, 2: 12.0}                               # N in the strap when the next two prongs let go, by how many still hold
SOFT = 0.8                                                             # N m, the hinges while the strap is pulled tight


def smooth(u):
    u = min(max(u, 0.0), 1.0)
    return u * u * (3 - 2 * u)


class Plan:
    """What the robot works out before it starts: which belt, and the gripper's way round a person of the size it was told, leaning forward as asked."""

    def __init__(self, who, err=1.0, keep=None):
        k = who.get('knows', {})
        self.off = {n: err * ERRORS[n] * k.get(n, 0.0) for n in ERRORS if n != 'handles'}
        self.handles = err * ERRORS['handles'] * np.array(k.get('handles', np.zeros((2, 3))))
        self.seen = dict(who, thickness=who['thickness'] * (1 + self.off['girth']), height=who['height'] * (1 + self.off['height']))
        m, d, w = PP.simple(self.seen, PP.FORWARD)
        W, root = PP.Waist(m, d), m.body(PP.PREFIX + 'chest').id
        self.O, self.lean = d.xpos[root].copy(), PP.FORWARD
        self.waist_at = W.at
        self.girth = W.girth
        self.L = wrap.size_for(W.girth)
        self.far = self.L / 2 + 0.30
        b = self.O + d.xmat[root].reshape(3, 3) @ [0, W.back, W.at]
        try:
            z = np.load(keep) if keep else None
        except OSError:
            z = None
        if z is not None:
            self.P, self.room = z['P'], float(z['room'])
        else:
            self.P, self.room = wrap.way(self.L, wrap.Room(m, d), b[1:], self.lean, far=self.far)
            if keep:
                np.savez(keep, P=self.P, room=self.room)
        P = self.P
        far = np.abs(np.diff(P, axis=0) * [0.4, 0.3, 0.2, 0.1, 0.5, 1, 1]).sum(axis=1) + 0.002      # about how far things move in each step, m: the same speed all the way
        self.clock = np.r_[0, np.cumsum(far)] / far.sum()
        self.knots = PchipInterpolator(self.clock, P)

    def at(self, u, x=0.0):
        """The gripper on its way round the waist: place, turn, hinges."""
        *a, tilt, y, z = self.knots(u)
        c = np.r_[a[0], np.diff(a)]
        return np.array([x, y, z]), turn(tilt), np.r_[c, c]

    def shut(self):
        """The hinges' angles that press the two ends together: bent a little further than where they meet."""
        a = self.P[-1][:4]
        k = 1 + 0.02 / (self.L / 4 * (np.sin(a) * a).sum())
        c = np.r_[a[0] * k, np.diff(a * k)]
        return np.r_[c, c]


class Eyes:
    """The camera's picture of the person's back: where it is and how far it leans, LATE seconds late and a little wrong."""

    def __init__(self, s, plan):
        self.s, self.off, self.log, self.gain, self.follow = s, plan.off, [], 0.0, 0.0
        self.O, self.lean = plan.O, plan.lean
        s.watchers.append(self.look)

    def look(self, s):
        if s.k % 5 == 0:
            self.log.append((*s.d.xpos[s.root], s.lean()))
        self.gain += np.clip(self.follow - self.gain, -DT, DT)         # it starts and stops following softly

    def person(self):
        k = max(len(self.log) - 1 - int(LATE / (5 * DT)), 0)
        x, y, z, a = self.log[k]
        return np.array([x + self.off['x'], y + self.off['y'], z + self.off['z']]), a + self.off['lean']

    def moved(self, p, q):
        """The planned place, taken along with the person: as far as ``gain`` says."""
        if self.gain <= 0:
            return p, q
        O, a = self.person()
        da = a - self.lean
        to = O + mat(turn(da)) @ (p - self.O)
        return p + self.gain * (to - p), times(turn(self.gain * da), q)


class Routine:
    def __init__(self, s, plan, eyes=None, watch=None, checks=True, **more):
        self.s, self.plan, self.watch, self.checks, self.more = s, plan, watch, checks, more
        self.eyes = eyes or Eyes(s, plan)
        self.why, self.log = '', {}

    # ------------------------------------------------------------- moving the gripper
    def go(self, name, seconds, to=None, until=None, curl=True):
        """The gripper goes along ``to``: share of the time -> place, turn, hinges."""
        s = self.s
        s.stage = name
        n = max(int(round(seconds / 0.01)), 1)
        self.stage_t = s.d.time
        for k in range(n):
            if to is not None:
                self.aim = to(smooth((k + 1) / n))
            p, q, c = self.aim
            s.want = list(self.eyes.moved(p, q))
            if curl:
                s.curl = np.asarray(c, float)
            s.step(0.01, watch=self.watch)
            if until is not None and until():
                return True
        return until is None

    def line(self, b, a=None):
        """From here to there in a straight line, turning evenly."""
        a = a or self.aim
        def to(u):
            q = np.zeros(4)
            v, back, e = np.zeros(3), np.zeros(4), np.zeros(4)
            mujoco.mju_negQuat(back, a[1])
            mujoco.mju_mulQuat(e, b[1], back)
            mujoco.mju_quat2Vel(v, e, 1.0)
            mujoco.mju_mulQuat(q, turn(u * np.linalg.norm(v), v / max(np.linalg.norm(v), 1e-9)), a[1])
            return a[0] + (b[0] - a[0]) * u, q, a[2] + (b[2] - a[2]) * u
        return to

    def fail(self, why):
        self.why = self.why or why
        return False

    # ------------------------------------------------------------- the links of the chain
    def over(self, up, dx=0.0, dz=0.0):
        """The gripper ``up`` m above the belt on the stand, where the robot thinks it lies."""
        s, lay = self.s, self.lay
        return s.p0 + s.R0 @ [lay[0] + dx, FACE - 0.009 + up, lay[1] + dz], times(quat(s.R0), turn(-lay[2], (0, 1, 0))), np.zeros(8)

    def pick(self):
        """Down on the belt until the magnets have it. With checks: not all of them? Up again, a little to the side, once more."""
        s, o = self.s, self.plan.off
        seen = [o['belt_x'], o['belt_y'], o['belt_turn']]      # where the camera sees the belt: a little wrong
        self.lay = np.array(s.who.get('lies', (0, 0, 0))) + seen
        self.aim = self.over(0.15)
        self.tries = 0
        for dx, dz in ((0, 0), (0, 0.004), (0, -0.004), (0.004, 0), (-0.004, 0)):
            self.tries += 1
            s.catching = True
            self.go('pick up', 1.5, self.line(self.over(0.02, dx, dz)))
            self.go('pick up', 1.2, self.line(self.over(-0.004, dx, dz)))
            s.catching = False
            if s.held() == len(s.hold) or not self.checks:
                break
            if self.tries < 5:
                s.let_go()
                self.go('pick up', 0.8, self.line(self.over(0.03, dx, dz)))
        self.log.update(magnets=s.held(), picks=self.tries)
        self.go('pick up', 1.5, self.line(self.over(0.20)))
        return s.held() >= 12 or self.fail('the belt was not picked up')

    def bring(self):
        """To the side of the person, upright; the person is asked to lean forward."""
        s, pl = self.s, self.plan
        s.wish.lean = PP.FORWARD
        a = pl.at(0, -pl.far)
        high = (np.array([a[0][0], s.p0[1] - 0.15, max(a[0][2], s.p0[2] + 0.2)]), a[1], a[2])
        self.go('bring', 2.5, self.line(high))
        self.go('bring', 2.5, self.line(a))
        return True

    def round(self):
        """In behind the back, round the waist, the two halves of the buckle together."""
        s, pl, eyes = self.s, self.plan, self.eyes
        eyes.follow = 0.5                                              # half of it, so that it stays as far from the chair as from the person
        self.go('behind the back', self.more.get('in', 5.0), lambda u: pl.at(0, -pl.far * (1 - u)))
        last = pl.clock[-5]
        self.go('round the waist', self.more.get('round', 10.0), lambda u: pl.at(u * last))
        eyes.follow = 1.0
        more = pl.shut() - pl.at(1)[2]
        L, tips = pl.L, []
        for u in np.linspace(last, 1, 5):
            P = pl.knots(u)
            tips.append(wrap.turned(np.c_[wrap.chain(L, P[:4])[0], np.zeros(wrap.NX)], P[4])[[0, -1]] + [0, *P[5:]])
        far = np.linalg.norm(np.diff(tips, axis=0), axis=2).sum(axis=0).max() + 0.01
        self.got = 0.0

        def closer(u):
            self.got = u
            p, q, c = pl.at(last + (1 - last) * u)
            return p, q, c + more * u
        s.closing = True
        self.go('buckle', max(2.0, 1.5 * far / 0.04), closer, until=lambda: s.shut)
        self.go('buckle', 0.5, until=lambda: s.shut)
        self.log['presses'] = 1
        while not s.shut and self.checks and self.log['presses'] < 4:  # not shut: open a little and press again, a bit harder
            self.log['presses'] += 1
            p, q, c = self.aim
            hard = c + more * 0.5
            self.go('buckle', 0.8, self.line((p, q, c - 4 * more)))
            self.go('buckle', 1.5, self.line((p, q, hard)), until=lambda: s.shut)
            self.go('buckle', 0.5, until=lambda: s.shut)
        s.closing = False
        return s.shut or self.fail('the buckle did not close')

    def fasten(self):
        """Down to the waist, pull the strap tight, let go."""
        s, pl = self.s, self.plan
        s.m.actuator_forcerange[:] = -SOFT, SOFT                       # the buckle holds the fingers together now, so they may be soft
        c, last, got = self.aim[2].copy(), pl.clock[-5], self.got
        if got < 0.98:                                                 # it often closes before the gripper is where it wants to be, at the waist: go on down there
            self.go('tighten', 1.5, lambda u: (*pl.at(last + (1 - last) * (got + (1 - got) * u))[:2], c))
        if s.robot is not None:
            s.robot.soften(0.5)
        self.pull_tight(self.more.get('tight', TIGHT))
        s.let_go()
        if s.robot is not None:
            s.robot.soften(1.0)
        s.m.actuator_forcerange[:] = -3.0, 3.0
        return True

    def pull_tight(self, until, most=0.35, speed=0.03):
        """The motor in the buckle winds the strap in until it is ``until`` newtons tight. The prongs give way on their springs. Each time the strap pulls hard enough the next two let go,
        from the front to the back, so that the rest still carries the belt; also those whose spring is at its end."""
        s, d, force, last = self.s, self.s.d, 0.0, -1.0
        while s.short < most and (force < until or s.held()):
            for _ in range(10):
                s.tighten(speed * 0.01)
                self.go('tighten', 0.01)
            force += 0.4 * (s.tension - force)
            n = len(s.grips)
            on = [i for i in range(n) if d.eq_active[s.grips[i][0]] or d.eq_active[s.grips[i][1]]]
            off = [i for i in on if d.qpos[s.slides[i]] > 0.03]
            if on and force > LET.get(len(on), 28.0) and d.time - last > 0.25:
                off += [on[0], on[-1]]
                last = d.time
            for i in off:
                s.let_go(i)
        self.go('tighten', 0.3)
        self.log.update(short=round(s.short, 3), snug=round(s.tension, 1))

    def leave(self):
        """Open, back round the waist, out the way it came, and back on the stand. The person may sit up again."""
        s, pl, eyes = self.s, self.plan, self.eyes
        c, full = np.asarray(s.curl).copy(), pl.at(1)
        a = self.aim
        self.go('let go', 0.4)
        self.go('leave', 1.5, self.line(full, (a[0], a[1], c)))
        eyes.follow = 0.5
        self.go('leave', self.more.get('round', 10.0) * 0.7, lambda u: pl.at(1 - u))
        eyes.follow = 0.0
        self.go('leave', 3.0, lambda u: pl.at(0, -pl.far * u))
        s.wish.lean = PP.UPRIGHT
        a = self.aim
        high = (np.array([a[0][0], s.p0[1] - 0.15, max(a[0][2], s.p0[2] + 0.2)]), a[1], a[2])
        self.go('put away', 2.5, self.line(high))
        self.go('put away', 2.5, self.line(self.over(0.10)))
        self.go('put away', 1.5, self.line(self.over(0.004)))
        s.latch()
        self.go('put away', 0.3)
        return True

    def belt_on(self):
        return self.pick() and self.bring() and self.round() and self.fasten() and self.leave()

    # ------------------------------------------------------------- from the belt to standing
    def take_handles(self):
        """Both hands to the side handles."""
        s = self.s
        s.stage = 'take the handles'
        s.wish.lean = PP.UPRIGHT
        if s.robot is None:
            s.step(1.0, watch=self.watch)
            return True
        return s.robot.take_handles(self) or self.fail('the hooks did not reach the handles')

    def tug(self, force=150.0, name='test pull'):
        """Pulls on both handles, up and a little forward, before anybody is lifted: how far does the belt give way? The robot sees that from its own joints."""
        s = self.s
        s.stage = name
        at = lambda: s.robot.tips()[0] if s.robot is not None else np.array([s.point(0), s.point(3)])     # noqa: E731
        way = np.array([0, -math.sin(0.3), math.cos(0.3)])
        p = None
        for f, seconds in ((0.1, 0.3), (1.0, 1.0), (1.0, 0.7)):
            f0 = np.linalg.norm(s.pull[0])
            for u in np.linspace(0, 1, int(seconds / 0.01)):
                s.pull[[0, 3]] = way * (f0 + (f * force / 2 - f0) * smooth(u))
                s.step(0.01, watch=self.watch)
            if p is None:
                p = at()
        gave = at() - p
        for u in np.linspace(1, 0.05, 40):
            s.pull[[0, 3]] = way * force / 2 * u
            s.step(0.01, watch=self.watch)
        return float(gave[:, 2].max()), float(gave[:, 2].min())

    def stand(self, **more):
        """Card 367's way: a light pull forward, then a lift that grows only while the person does not come up. Ends when they have stood for 4 s, sit again, or fall."""
        from body import Wish
        from lift import WAYS
        s, w = self.s, self.s.will
        s.stage = name = more.pop('name', 'stand up')
        s.wish = P = Wish(w, s.who, s.d.time + s.who.get('wait', 0.3))
        s.t0 = float(s.d.time)
        hands = WAYS[more.pop('help', 'ours')](s, **more)
        mem = dict(since=None, low=9.0, high=0.0, up_at=None, drop=0.0, bump=0.0, z=w.d.xpos[w.hips][2], work=0.0, belt=-9.0, pull=0.0, hook=0.0, quiet=0.0)
        up0 = float(w.d.subtree_com[w.root][2])

        def look(s):
            if s.k % 5 == 0:
                share, z = P.share(), w.d.xpos[w.hips][2]
                vz, mem['z'] = (z - mem['z']) / (5 * DT), z
                mem['work'] += float((s.pull[[0, 3]] * hands.v).sum()) * 5 * DT
                mem['low'], mem['high'], mem['drop'] = min(mem['low'], share), max(mem['high'], share), max(mem['drop'], max(mem['high'], share) - share)
                mem['belt'] = max(mem['belt'], s.belt()[0])
                f = np.linalg.norm(s.robot.pulling() if s.robot is not None else s.pull[[0, 3]], axis=1)
                mem['pull'], mem['hook'] = max(mem['pull'], f.sum()), max(mem['hook'], f.max())
                if mem['high'] > 0.2 and share < 0.1:
                    mem['bump'] = max(mem['bump'], -vz)
                ok = share > 0.9 and abs(s.lean()) < 0.35
                mem['since'] = (mem['since'] if mem['since'] is not None else s.d.time) if ok else None
                if ok and mem['up_at'] is None:
                    mem['up_at'] = s.d.time - s.t0
                mem['quiet'] = mem['quiet'] + 5 * DT if P.told is not None and abs(share) < 0.06 and np.linalg.norm(s.pull, axis=1).sum() < 0.05 * w.weight else 0.0
            if self.watch is not None:
                self.watch(s)
        while s.d.time - s.t0 < 14.0 and mem['low'] > -0.25 and mem['quiet'] < 0.8 and not (mem['since'] is not None and s.d.time - mem['since'] > 4.0):
            s.step(0.1, hands, look)
        stands = mem['since'] is not None and s.d.time - mem['since'] > 2.0
        fell = mem['low'] <= -0.25
        gain = w.weight * (float(w.d.subtree_com[w.root][2]) - up0)
        end = 'stands' if stands else 'falls' if fell else 'sits again' if abs(P.share()) < 0.12 else 'half way'
        self.hands = hands
        self.log[name] = dict(end=end, time=mem['up_at'], work=mem['work'] / gain if stands else None, belt=mem['belt'], pull=mem['pull'] / w.weight, hook=mem['hook'], drop=mem['drop'], bump=mem['bump'], high=mem['high'],
                              lift=float(hands.lift) if hasattr(hands, 'lift') else None)
        return stands
