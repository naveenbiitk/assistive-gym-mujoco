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


LIFTS = (0.62, 0.72)                                                   # the most the two arms lift, share of the weight: first try, second try (card 367: 0.50); no hand ever more than its rated load
GIVES_WAY = ('behind the back', 'round the waist', 'buckle', 'let go', 'leave')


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

    def over_there(self, stand):
        """Between the stand and the person's side, behind the chair."""
        return np.array([-self.far + 0.08, stand[1] - 0.31, max(self.at(0)[0][2], stand[2]) + 0.10])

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
        self.why, self.log, self.done, self.after = '', {}, [], None
        self.pace, self.felt, self.give, self.rng = 1.0, np.zeros(3), np.zeros(3), np.random.default_rng(s.who.get('person', 0) + 11)

    # ------------------------------------------------------------- moving the gripper
    def go(self, name, seconds, to=None, until=None, curl=True):
        """The gripper goes along ``to``: share of the time -> place, turn, hinges."""
        s = self.s
        s.stage = name
        n = max(int(round(seconds / 0.01)), 1)
        self.stage_t = s.d.time
        k, waited = 0.0, 0.0
        while k < n:
            k, waited = k + self.pace, waited + 1 - self.pace
            if waited > 300:                                           # it does not wait for ever: 3 s
                self.pace = 1.0
            if to is not None:
                self.aim = to(smooth(min(k / n, 1.0)))
            p, q, c = self.aim
            s.want = list(self.eyes.moved(p, q))
            if self.checks and name in GIVES_WAY:
                self.yield_()
            else:
                self.pace = 1.0
                self.give = self.give * (1.0 if name == 'tighten' else 0.98)
            s.want[0] = s.want[0] + self.give
            if curl:
                s.curl = np.asarray(c, float)
            s.step(0.01, watch=self.watch)
            if until is not None and until():
                return True
        return until is None

    def yield_(self):
        """The gripper touches the person: a force sensor in its coupling feels it (error 1 N), and it moves away from the touch until that is gone."""
        self.felt += 0.2 * (self.s.touch + self.rng.normal(size=3) - self.felt)      # over about 0.05 s
        f = np.linalg.norm(self.felt)
        self.pace = float(np.clip(1 - (f - 2.0) / self.more.get('waits', 4.0), 0, 1))      # and it goes on more slowly, or waits
        if f > 2.0:
            self.give = self.give + self.felt / f * min(0.04 * (f - 2.0), 0.10) * 0.01
            self.give *= min(1.0, self.more.get('far', 0.05) / np.linalg.norm(self.give))
        self.log['gave_way'] = max(self.log.get('gave_way', 0.0), float(np.linalg.norm(self.give)))

    def gentle(self, on):
        """Near the person the arm holds the gripper less stiffly, so that a touch grows slowly enough to give way."""
        if self.s.robot is not None:
            self.s.robot.soften(self.more.get('soft', 0.5) if on and self.checks else 1.0)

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
            on = s.d.eq_active[s.hold].reshape(-1, 2)
            if on.any(axis=1).all() and on.sum() >= 14 or not self.checks:      # every prong has it
                break
            if self.tries < 5:
                s.let_go()
                self.go('pick up', 0.8, self.line(self.over(0.03, dx, dz)))
        self.log.update(magnets=s.held(), picks=self.tries)
        up, high = self.line(self.over(0.20)), self.over(0.20)[0][2] - self.aim[0][2]

        def lift(u):
            s.load = s.held() / len(s.hold) * min(u * high / 0.02, 1.0)      # the belt's weight comes on to the hand: its force sensor shows it
            return up(u)
        self.go('pick up', 2.0, lift)
        return s.held() >= 12 or self.fail('the belt was not picked up')

    def bring(self):
        """To the side of the person, upright; the person is asked to lean forward."""
        s, pl = self.s, self.plan
        s.wish.lean = PP.FORWARD
        a = pl.at(0, -pl.far)
        high = (pl.over_there(s.p0), turn(np.pi / 4), a[2])
        self.go('bring', 2.5, self.line(high))
        self.go('bring', 2.5, self.line(a))
        return True

    def round(self):
        """In behind the back, round the waist, the two halves of the buckle together."""
        s, pl, eyes = self.s, self.plan, self.eyes
        eyes.follow = 0.5                                              # half of it, so that it stays as far from the chair as from the person
        self.gentle(True)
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
        self.gentle(True)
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
        off = np.array([0, 0.0 if self.more.get('way') == 'joined' else self.more.get('back', 0.010), 0])      # without the belt it can keep a little further from the back
        away = lambda k, x: (x[0] + k * off, *x[1:])                                                     # noqa: E731
        self.go('let go', 0.4)
        self.go('leave', 1.5, self.line(away(1, full), (a[0], a[1], c)))
        eyes.follow = 0.5
        self.go('leave', self.more.get('round', 10.0) * 0.7, lambda u: away(1, pl.at(1 - u)))
        eyes.follow = 0.0
        self.gentle(False)
        self.go('leave', 3.0, lambda u: away(1 - u, pl.at(0, -pl.far * u)))
        s.wish.lean = PP.UPRIGHT
        a = self.aim
        high = (pl.over_there(s.p0), turn(np.pi / 4), a[2])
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
        s.wish.lean, s.stage = PP.UPRIGHT, 'cross the arms'
        arms = PP.Arms(s.who, s.m, s.will.m)
        for u in np.linspace(0, 1, 151):
            arms.cross(smooth(u))
            s.step(0.01, watch=self.watch)
        s.stage = 'take the handles'
        if s.robot is None:
            s.step(1.0, watch=self.watch)
            return True
        return s.robot.take_handles(self) or self.fail('the hooks did not reach the handles')

    def tug(self, force=150.0, name='test pull'):
        """Pulls on both handles, up and a little forward, before anybody is lifted: how far does the belt give way, m? The robot sees that from its own joints."""
        s = self.s
        s.stage = name
        at = lambda: s.robot.tips()[0] if s.robot is not None else np.array([s.point(0), s.point(3)])     # noqa: E731
        way = np.array([0, 0, 1.0])                                    # straight up: forward would draw the person to the front of the seat
        p = None
        for f, seconds in ((0.1, 0.3), (1.0, 0.8), (1.0, 0.5)):
            f0 = np.linalg.norm(s.pull[0])
            for u in np.linspace(0, 1, int(seconds / 0.01)):
                s.pull[[0, 3]] = way * (f0 + (f * force / 2 - f0) * smooth(u))
                s.step(0.01, watch=self.watch)
            if p is None:
                p = at()
        gave = at() - p
        for u in np.linspace(1, 0.05, 30):
            s.pull[[0, 3]] = way * force / 2 * u
            s.step(0.01, watch=self.watch)
        return float(gave[:, 2].max())

    def test(self):
        """Does it hold? The strap has loosened since the person sat up: the buckle's motor feels that and winds in again. Then a pull on both handles; the belt gives way too much: tighter, once more."""
        s, g = self.s, self.more.get
        s.stage = 'tighten again'
        self.log['loose'], self.log['tighter'] = s.tension, 0
        want = g('snug', 50.0)
        for n in range(4):
            if not s.shut:
                return self.fail('the buckle is open')
            force = s.tension
            while force < want and s.short < 0.40:
                s.tighten(0.0003)
                s.step(0.01, watch=self.watch)
                force += 0.1 * (s.tension - force)
            s.step(0.2, watch=self.watch)
            self.log['gave'] = self.tug()
            if self.log['gave'] < g('gives', 0.04):
                break
            s.stage, want, self.log['tighter'] = 'tighten again', want + 20.0, n + 1
        self.log['tight'] = s.tension
        return True

    def stand(self, **more):
        """Card 367's way: a light pull forward, then a lift that grows only while the person does not come up. Ends when they have stood for 4 s, sit again, or fall."""
        from body import Wish
        from lift import WAYS
        s, w = self.s, self.s.will
        s.stage = name = more.pop('name', 'stand up')
        s.wish = P = Wish(w, s.who, s.d.time + s.who.get('wait', 0.3))
        s.t0 = float(s.d.time)
        hands = WAYS[more.pop('help', 'ours')](s, **more)
        mem = dict(since=None, low=9.0, high=0.0, up_at=None, drop=0.0, bump=0.0, z=w.d.xpos[w.hips][2], work=0.0, belt=-9.0, pull=0.0, hook=0.0, quiet=0.0, steady=9.0)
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
                if s.robot is not None:
                    mem['steady'] = min(mem['steady'], s.robot.steady())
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
                              lift=float(hands.most_lift) if hasattr(hands, 'most_lift') else None, steady=mem['steady'] if s.robot is not None else None)
        return stands

    # ------------------------------------------------------------- all of it
    def links(self):
        yield 'pick up', self.pick
        yield 'put on', lambda: self.bring() and self.round()
        yield 'fasten', lambda: self.fasten() and self.leave()
        yield 'handles', self.take_handles
        if self.checks:
            yield 'test', self.test
        yield 'stand', self.get_up

    def run(self):
        """One link after the other; stops at the first that breaks."""
        s, self.link = self.s, ''
        for name, link in self.links():
            if name in self.done:
                continue
            self.link = name
            ok = link()
            if name == 'fasten' and ok:
                look, P = s.looks(), s.peak
                self.log.update(look=look, press=max([v['together'] for k, v in P.items() if k in ('bring', 'behind the back', 'round the waist', 'buckle')] + [0.0]), touch=max(v['grip'] + v['arm'] for v in P.values()), chair=max(v['chair'] for v in P.values()), loose=s.tension)
                from run import HIGH, LOW, ROBOT_N
                why = ('presses over 10 N while it goes on' if self.log['press'] > ROBOT_N or self.log['touch'] > ROBOT_N else 'not all round' if look['around'] < 0.95 else 'twisted' if look['upright'] < 0.5 else
                       'not at the waist' if not -LOW <= look['at'] <= HIGH else '')
                if why:
                    self.bad = why                                     # it goes on, but the try does not count as good
                self.log['on'] = int(not why)
            if not ok:
                return False
            self.done.append(name)
            if self.after:
                self.after(name, self)
        self.link = ''
        return True

    def get_up(self):
        s = self.s
        s.t_up = float(s.d.time)
        ways = dict(ours='ours', nochecks='ours', joined='before')
        w = s.will
        soles = [s.m.geom(w.m.geom(g).name).id for g in w.sole.ravel()]
        self.tries = 0
        for n in range(1 + (int(self.more.get('again', 1)) if self.checks else 0)):
            self.tries += 1
            feet = s.d.geom_xpos[soles].copy()
            ok = self.stand(name='stand up %d' % (n + 1), help=ways[self.more.get('way', 'ours')], again=n, **{'top': LIFTS[min(n, 1)], **self.more.get('lift', {}), **(self.more.get('lift2', {}) if n else {})})
            slip = np.linalg.norm((s.d.geom_xpos[soles] - feet)[:, :2], axis=1).reshape(2, 4)
            L = self.log['stand up %d' % (n + 1)]
            L['slip'], self.last = float(np.median(slip, axis=1).max()), L
            if ok or L['end'] != 'sits again':
                break
            if self.checks and n < self.more.get('again', 1):
                s.stage = 'rest'
                s.wish = PP.Sit(w, PP.UPRIGHT)
                s.pull[[0, 3]] = [0, 0, 5.0]
                s.step(2.0, watch=self.watch)
        ribs = s.belt()[2]
        why = ('falls' if L['end'] == 'falls' else 'sits again' if L['end'] == 'sits again' else 'does not get up' if not ok else 'the belt slides up to the ribs' if L['belt'] > ribs - 0.02 else 'the feet slide' if L['slip'] > 0.05 else
               'drops on the way' if L['drop'] > 0.25 else 'the robot presses on the person' if max(v['arm'] + v['grip'] for k, v in s.peak.items() if k.startswith(('stand up', 'test', 'take'))) > 10 else '')
        return not why or self.fail(why)

    def row(self):
        """What came out, for the table."""
        L, r = self.log, dict(link=self.link, why=self.why)
        if self.why == '' and getattr(self, 'bad', ''):
            r.update(link='put on', why=self.bad)
        r['good'] = int(not r['why'])
        mm = lambda x: round(1000 * x)                                                                   # noqa: E731
        for k, name, f in (('magnets', 'magnets', int), ('picks', 'picks', int), ('presses', 'presses', int), ('on', 'on', int), ('press', 'press_n', lambda x: round(x, 1)), ('touch', 'robot_n', lambda x: round(x, 1)), ('chair', 'chair_n', lambda x: round(x, 1)), ('snug', 'snug_n', round),
                           ('loose', 'loose_n', round), ('tight', 'tight_n', round), ('tighter', 'tighter', int), ('gave', 'gave_mm', mm), ('gave_way', 'gave_way_mm', mm), ('hook_tries', 'hook_tries', int)):
            if k in L:
                r[name] = f(L[k])
        if 'look' in L:
            r.update(at_mm=mm(L['look']['at']), around=round(L['look']['around'], 2), upright=round(L['look']['upright'], 2))
        if hasattr(self, 'last'):
            s, U = self.s, self.last
            r.update(stands=int(U['end'] == 'stands'), fell=int(U['end'] == 'falls'), tries=self.tries, first_end=L['stand up 1']['end'], first_high=round(L['stand up 1']['high'], 2), time_up='' if U['time'] is None else round(U['time'], 2), pull=round(U['pull'], 3),
                     hook_n=round(U['hook']), robot_work='' if U['work'] is None else round(U['work'], 3), belt_mm=mm(U['belt']), ribs_mm=mm(s.belt()[2]), slip_mm=mm(U['slip']), drop=round(U['drop'], 2), bump=round(max(L['stand up %d' % (i + 1)]['bump'] for i in range(self.tries)), 2),
                     chest_n=round(max(v['chest'] for k, v in s.peak.items() if k.startswith('stand up'))), steady_mm='' if U.get('steady') is None else mm(U['steady']))
        return r
