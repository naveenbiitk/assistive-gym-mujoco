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
    deep: float = 0.050            # m: how far the front end goes behind the lips' inner edge
    pitch: float = 12.0            # degrees that the spoon may lean to follow the face; more spills
    lift: float = 0.0              # m higher (+) or lower (-) than the middle of the opening
    enough: float = 0.016          # m between the lips before it goes in
    speed_in: float = 0.06         # m/s
    speed_out: float = 0.05
    lower: float = 0.0             # m that it sinks once it is in, onto the tongue
    raise_out: float = 0.0         # degrees that the spoon's handle is raised while it leaves
    wait: float = 0.3              # s after the lips have closed before it leaves
    patience: float = 6.0          # s that it waits in the mouth for the lips at most
    speed: float = 0.12            # m/s on the way to the face and back
    gentle: float = 0.5            # m/s2: the most it speeds up or slows down, so that nothing rolls off


def unit(v):
    return v / max(np.linalg.norm(v), 1e-12)


def about(axis, angle, v):
    return v * np.cos(angle) + np.cross(axis, v) * np.sin(angle) + axis * (axis @ v) * (1 - np.cos(angle))


class Bite:
    """``goal(now)``: where the spoon's frame has to be, its turn (columns: the spoon's x, y up, z to the handle), its speed."""

    def __init__(self, way, see, spoon, tool):
        self.front, self.middle = tool.FRONT, 0.0015 + (tool.RIM + 0.007) / 2     # m: its front end; half the height of spoon and food
        self.w, self.see, self.spoon = way, see, spoon              # spoon(): (position, rotation matrix)
        self.state, self.since, self.log, self.line = 'comes', 0.0, [], None

    def go(self, state, now):
        self.state, self.since = state, now
        self.log.append((round(now, 2), state))

    def axes(self, out):
        """The spoon's axes for a face that looks along ``out``: handle towards the front, level sideways, leaning a little."""
        w = self.w
        flat = unit(np.array([out[0], out[1], 0.0]))
        lean = np.clip(np.arcsin(np.clip(out[2], -1, 1)), -np.radians(w.pitch), np.radians(w.pitch))
        h = flat * np.cos(lean) + np.array([0, 0, np.sin(lean)])
        x = unit(np.cross([0, 0, 1.0], h))
        return np.column_stack([x, np.cross(h, x), h])

    def goal(self, now):
        w = self.w
        s = self.see()                                              # mouth, out, up, opening (m), middle of the opening, closed
        R = self.axes(s['out'])
        u, h = R[:, 1], R[:, 2]
        at = s['middle'] + ((s['mouth'] - s['middle']) @ h) * h      # as far out as the lips' inner edge, in the middle of the opening
        place = lambda deep, lift: at + (self.front - deep) * h + (lift - self.middle) * u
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
            if along < 0.003 or now - self.since > 4.0:
                self.go('rests', now)
            return goal, R, w.speed_in
        if self.state == 'rests':
            sink = min(w.lower, 0.02 * (now - self.since))
            goal = place(w.deep, w.lift - sink)
            if (s['closed'] and now - s['closed_at'] > w.wait) or now - self.since > w.patience:
                self.go('out', now)
                self.line = (pos.copy(), R.copy())
            else:
                return goal, R, 0.03
        start, R0 = self.line
        way_out = min(w.speed_out * (now - self.since), 0.16)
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


def told(sim, mouth, eater):
    """The true mouth, as ``Bite`` wants it."""
    closed_at = [None]

    def see():
        d = sim.data
        R, p = d.xmat[eater.head].reshape(3, 3), d.xpos[eater.head]
        q = max(0.0, d.qpos[eater.jaw_q])
        up_lip, low = mouth.mouth, mouth.axis + about(np.array([1.0, 0, 0]), q, mouth.mouth - mouth.axis)
        closed = eater.state == 'closed'
        if closed and closed_at[0] is None and q <= 1.02 * eater.target + 0.35:
            closed_at[0] = d.time
        return dict(mouth=p + R @ up_lip, out=-R[:, 1], up=R[:, 2], opening=float(np.linalg.norm(low - up_lip)), middle=p + R @ ((up_lip + low) / 2),
                    steady=eater.state == 'open' and eater.target >= eater.angle - 1e-6, closed=closed_at[0] is not None, closed_at=closed_at[0] or 0.0)
    return see
