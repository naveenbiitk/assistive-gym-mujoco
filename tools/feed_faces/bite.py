"""One bite: where the spoon goes, the same for ideal hands and for a robot (card 374).

The spoon waits in front of the lips until the mouth is open, goes straight in, rests until the lips have closed on it,
and leaves straight. ``see()`` tells it where the mouth is, how the face looks and how far the mouth is open: the
true values (told), or what a camera finds.
"""
from dataclasses import dataclass

import numpy as np
from scipy.spatial.transform import Rotation


@dataclass(frozen=True)
class Way:
    stand: float = 0.03            # m: how far in front of the lips the spoon's front end waits
    deep: float = 0.045            # m: how far the front end goes behind the lips' inner edge
    pitch: float = 0.0             # degrees that the spoon may lean to follow the face; more spills
    tuck: float = 15.0             # degrees that it leans to follow the face once the lips have closed on it, or before if it tips the food inwards
    tip: float = 0.0               # degrees that it tips sideways with the lips once they have closed
    roll: float = 0.0              # degrees that it may tip sideways to follow the lips; more spills
    calm: float = 0.4              # s over which it averages where the face is: people tremble
    lift: float = -0.003            # m higher (+) or lower (-) than the middle of the opening
    enough: float = 0.016          # m between the lips before it goes in
    push: float = 3.0              # N: the most the hand pushes while the spoon is in the mouth
    twist: float = 0.06            # N m: and the most it turns it with
    follow: float = 0.4            # share of the holder's bending that the robot's hand takes over in every step, while the spoon rests
    floats: float = 1.0            # 1: once the lips close, the hand lets them lift and lower the spoon
    speed_in: float = 0.06         # m/s
    speed_out: float = 0.04
    lower: float = 0.0             # m that it sinks once it is in, onto the tongue
    raise_out: float = 0.0         # degrees that the spoon's handle is raised while it leaves
    stop: float = 0.006            # m that the holder may be stretched while the spoon leaves; then it slows down
    creep: float = 0.25            # to this share of its speed: it pulls more and more, but slowly
    wait: float = 0.8              # s after the lips have closed before it leaves
    believe: float = 2.5           # s in the mouth after which it takes it that the lips have closed, although it has not seen the jaw close
    patience: float = 6.0          # s that it waits in the mouth for the lips at most
    speed: float = 0.12            # m/s on the way to the face and back
    gentle: float = 0.5            # m/s2: the most it speeds up or slows down, so that nothing rolls off
    quick: float = 0.5             # m/s2: the same on the way in
    go_on: float = 1.0             # 1: goes on in when the lips already close, until it is held back


def unit(v):
    return v / max(np.linalg.norm(v), 1e-12)


def about(axis, angle, v):
    return v * np.cos(angle) + np.cross(axis, v) * np.sin(angle) + axis * (axis @ v) * (1 - np.cos(angle))


class Bite:
    """``goal(now)``: where the spoon's frame has to be, its turn (columns: the spoon's x, y up, z to the handle), its speed."""

    yields = False                 # True: the hand also follows the spoon up and down on the way out (card 399)

    def __init__(self, way, see, spoon, tool):
        self.front, self.middle = tool.FRONT, 0.0015 + (tool.RIM + 0.007) / 2     # m: its front end; half the height of spoon and food
        self.w, self.see, self.spoon = way, see, spoon              # spoon(): (position, rotation matrix)
        self.state, self.since, self.log, self.line = 'comes', 0.0, [], None
        self.closing = self.shut = False
        self.held_back, self.last = 0.0, 0.0                        # m that the holder is stretched
        self.yaw = 0.0                                              # degrees from the side, when the straight way is not free
        self.mean, self.before, self.lag = None, 0.0, 0.0            # lag: m that the spoon is behind its path

    def go(self, state, now):
        self.state, self.since = state, now
        self.log.append((round(now, 2), state))

    def seen(self, now):
        s = self.see()
        a = 1.0 if self.mean is None else 1 - np.exp(-(now - self.before) / self.w.calm)
        self.before = now
        self.mean = {k: s[k] if self.mean is None else self.mean[k] + a * (s[k] - self.mean[k]) for k in ('mouth', 'out', 'up', 'middle')}
        return {**s, **self.mean}

    def axes(self, out, up):
        """The spoon's axes for a face that looks along ``out``: handle towards the front, level sideways, leaning a little."""
        w = self.w
        flat = about(np.array([0, 0, 1.0]), np.radians(self.yaw), unit(np.array([out[0], out[1], 0.0])))
        most = np.radians(w.tuck if self.state == 'rests' and (self.shut or out[2] > 0) else w.pitch)
        lean = np.clip(np.arcsin(np.clip(out[2], -1, 1)), -most, most)
        h = flat * np.cos(lean) + np.array([0, 0, np.sin(lean)])
        x = unit(np.cross([0, 0, 1.0], h))
        most = np.radians(w.tip if self.state == 'rests' and self.shut else w.roll)
        tip = np.clip(np.arcsin(np.clip(unit(up) @ x, -1, 1)), -most, most)
        x = about(h, -tip, x)
        return np.column_stack([x, np.cross(h, x), h])

    def places(self, s):
        """The spoon's turn for the face ``s``, and where its frame is for a front end so deep behind the lips and so much higher."""
        R = self.axes(s['out'], s['up'])
        u, h = R[:, 1], R[:, 2]
        at = s['middle'] + ((s['mouth'] - s['middle']) @ h) * h      # as far out as the lips' inner edge, in the middle of the opening
        return R, lambda deep, lift: at + (self.front - deep) * h + (lift - self.middle) * u

    def goal(self, now):
        try:
            return self._goal(now)
        finally:
            self.last = now

    def _goal(self, now):
        w = self.w
        s = self.seen(now)                                          # mouth, out, up, opening (m), middle of the opening, closed
        if self.state == 'rests' and not s['closing'] and now - self.since > w.believe:       # weak lips can close while the jaw stays
            s = {**s, 'closing': True, 'closed': True, 'closed_at': self.since + w.believe}
        self.closing, self.shut = s['closing'], s['closed']
        R, place = self.places(s)
        h = R[:, 2]
        pos, _ = self.spoon()
        if self.state == 'comes':
            goal = place(-w.stand, w.lift)
            if np.linalg.norm(goal - pos) < 0.006:
                self.go('waits', now)
            return goal, R, w.speed
        if self.state == 'waits':
            if s['opening'] > w.enough and s['steady']:
                self.go('in', now)
            return place(-w.stand, w.lift), R, 0.05
        if self.state == 'in':
            goal = place(w.deep, w.lift)
            along = (pos - goal) @ h
            stuck = s['closing'] and (not w.go_on or self.lag > 0.008)
            if along < 0.003 or now - self.since > 4.0 or stuck:
                self.go('rests', now)
            return goal, R, w.speed_in
        if self.state == 'rests':
            if self.line is None:
                self.line = min(w.deep, w.deep - (pos - place(w.deep, w.lift)) @ h)        # stays where it got to
            goal = place(self.line, w.lift - min(w.lower, 0.02 * (now - self.since)))
            if (s['closed'] and now - s['closed_at'] > w.wait) or now - self.since > w.patience:
                self.go('out', now)
                self.line, self.far = (pos.copy(), R.copy()), 0.0
            else:
                return goal, R, 0.03
        start, R0 = self.line
        self.far += w.speed_out * (now - self.last) * (1.0 if self.held_back < w.stop else w.creep)       # something holds the spoon back
        way_out = min(self.far, 0.16)
        tilt = np.radians(w.raise_out) * min(1.0, way_out / 0.05)
        x = R0[:, 0]
        R = np.column_stack([x, about(x, -tilt, R0[:, 1]), about(x, -tilt, R0[:, 2])])
        if self.state == 'out' and way_out >= 0.16:
            self.go('done', now)
        return start + way_out * R0[:, 2], R, w.speed


class Smooth:
    """Turns the places that ``Bite`` asks for into a path with limited speed, speeding up and turning."""

    def __init__(self, pos, R, gentle, turn=0.6):
        self.p, self.v, self.R, self.gentle, self.turn = np.array(pos, float), np.zeros(3), Rotation.from_matrix(R), gentle, turn

    def step(self, goal, R, speed, dt):
        to = goal - self.p
        far = np.linalg.norm(to)
        want = unit(to) * min(speed, np.sqrt(1.4 * self.gentle * far), far / dt)      # slow enough to stop in time
        self.v += (lambda a: a * min(1.0, self.gentle * dt / max(np.linalg.norm(a), 1e-12)))(want - self.v)
        self.p = self.p + self.v * dt
        r = (Rotation.from_matrix(R) * self.R.inv()).as_rotvec()
        self.R = Rotation.from_rotvec(r * min(1.0, self.turn * dt / max(np.linalg.norm(r), 1e-12))) * self.R
        return self.p, self.v, self.R.as_matrix()


def steer(bite, path, now, dt, pos, pushed=0.0):
    """The next point of the path (place, speed, turn) and the force that the hand may use. ``pushed``: m that the lips push the
    spoon up in a holder that gives way; the hand follows."""
    goal, R, speed = bite.goal(now)
    inside = bite.state in ('in', 'rests', 'out')
    path.gentle = bite.w.quick if bite.state == 'in' else bite.w.gentle
    if bite.w.floats and (bite.state == 'out' or bite.state == 'rests' and bite.closing):
        up = path.R.as_matrix()[:, 1]
        path.p, path.v = path.p + ((pos - path.p) @ up + pushed * (bite.state == 'rests' or bite.yields)) * up, path.v - (path.v @ up) * up
        goal = goal + ((path.p - goal) @ up) * up
    p, v, R = path.step(goal, R, speed, dt)
    bite.lag = float(np.linalg.norm(p - pos))
    return p, v, R, *((bite.w.push, bite.w.twist) if inside else (5.0, 0.2))


def told(sim, mouth, eater, off=np.zeros(3)):
    """The true mouth, as ``Bite`` wants it; its place is wrong by ``off`` (m, in the head's axes)."""
    closed_at, least = [None], [0.0, None, 0.0]

    def see():
        d = sim.data
        R, p = d.xmat[eater.head].reshape(3, 3), d.xpos[eater.head]
        q = max(0.0, d.qpos[eater.jaw_q])
        up_lip, low = mouth.mouth, mouth.axis + about(np.array([1.0, 0, 0]), q, mouth.mouth - mouth.axis)
        closing = eater.state == 'closed'
        if closing and (least[1] is None or q < least[1] - 0.01):               # the jaw has not come up any further for 0.3 s
            least[1], least[2] = q, d.time
        if closing and closed_at[0] is None and d.time - max(eater.since, least[2]) > 0.3:
            closed_at[0] = d.time
        return dict(mouth=p + R @ (up_lip + off), out=-R[:, 1], up=R[:, 2], opening=float(np.linalg.norm(low - up_lip)), middle=p + R @ ((up_lip + low) / 2 + off),
                    steady=eater.state == 'open' and eater.target >= eater.angle - 1e-6, closing=closing, closed=closed_at[0] is not None, closed_at=closed_at[0] or 0.0)
    return see
