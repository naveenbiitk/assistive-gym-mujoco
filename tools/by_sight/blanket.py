"""The blanket with the unchanged script, which gets chin, blanket's edge and body from the cameras on the two robots' own heads (card 394).

The robots stand mirrored, so the camera of the one at the person's right looks past its own hand to the pillow and sees the chin, and the camera of the other one looks at the
blanket's front edge from behind. Each sees what the other's gripper hides from it. From them come: where the head's lower outline is, how far the blanket's edge is from it, how
high the body is on the way and where its middle is. The robots still know their own joints and wheels, the bed, and the pull in their grippers.
"""
import numpy as np

from tools.by_sight.bed import TOO_FAR, edge, head
from tools.by_sight.camera import Eye
from tools.compare.others import TASKS

USUAL, LAG, HALF = 0.46, 0.03, 0.04                                      # m: the chin of an average person in this bed; how far the edge hangs behind the hands until it is seen; half the width of the chin line
TOP = 0.017                                                             # m: the body's top is this much higher than the highest points it is sure of (practice people)
LAST = 5                                                                # the person lies still: the middle of so many pictures
BED, FAR_SIDE = -0.15, 0.08                                              # m: the bed's middle line; how far the middle of what is seen lies too near to the camera (practice people)
EVERY = 2                                                               # one picture in so many steps of 0.1 s
PILLOW, MIDDLE = (-0.15, 0.5, 0.92), (-0.15, -0.15, 0.95)                # what the head looks at, m: the pillow; before the start also the middle of the bed
SCRIPT = TASKS['blanket']['methods']
WAYS = {'script, exact': None, 'script': None, 'camera': {}}
FIELDS = ('pose', 'cover_min', 'head_max', 'head_after', 'cloth_rest_n', 'grip_n', 'good20', 'chin_first', 'chin_mm', 'gap_mm', 'gap_far', 'gap_stop', 'high_mm', 'middle_mm', 'chin_seen', 'edge_seen')


class SeenArea:
    """The body as the robot sees it, for the script; everything else is the real one, for the measuring."""

    def __init__(self, cover):
        c = self.cover = cover
        m, d = c.sim.model, c.sim.data
        self.real = c.area
        body = [m.body(r.n('camera_depth_frame')).id for r in c.robots]
        self.eye, self.other = (Eye(m, d, np.random.default_rng([394, k, c.person.seed]), d.xpos[b] + [0, 0, 0.03], MIDDLE, body=b) for k, b in enumerate(body))
        P = self.person(MIDDLE)
        Q = self.person(PILLOW)
        self.heads = []
        self.body, self.lag, self.time, self.now, self.log = np.vstack([P, Q]), LAG, -1.0, None, []
        self.first = self.head_y
        low = self.body[self.body[:, 1] < self.first - 0.1]
        seen = float(np.percentile(low[:, 0], 0.5) + np.percentile(low[:, 0], 99.5)) / 2
        self.middle = (BED + seen + FAR_SIDE) / 2                         # the far side is hidden behind the body, so the bed's middle has a say

    def __getattr__(self, k):
        return getattr(self.real, k)

    def person(self, target):
        d = self.cover.sim.data
        self.eye.aim(d, target)
        P, _ = self.eye.look(d)
        return P[(P[:, 2] > 0.7) & (np.abs(P[:, 0] + 0.15) < 0.6) & (P[:, 1] < 0.95)]      # above the mattress

    def chin_line(self):
        """(x, y) of the chin line's middle. Before the head is seen, where it is on an average person on this pillow."""
        return np.median(self.heads[-LAST:], axis=0) if self.heads else np.array([BED, USUAL])

    @property
    def head_y(self):
        return float(self.chin_line()[1])

    def highest(self, before):
        z = self.body[self.body[:, 1] < before, 2]
        return float(np.percentile(z, 99.5)) + TOP

    def gap(self):
        """In place of ``Cover.gap``: the smallest distance from the blanket's edge to the chin that the camera sees."""
        t = self.cover.sim.data.time
        if self.now is not None and t < self.time + 0.1 * EVERY - 1e-6:
            return self.now
        self.time = t
        P, y0 = self.person(PILLOW), self.eye.at[0][1]
        h = head(P, y0) if y0 > TOO_FAR else None
        if h:
            self.heads.append(h[:2])
        x, y = self.chin_line()
        x = np.linspace(x - HALF, x + HALF, 5)
        hands = float(np.mean([b.tip()[1] for b in self.cover.bases]))
        d = self.cover.sim.data
        self.other.aim(d, PILLOW)
        X, Y = self.strips = edge(self.other.look(d, person=False)[1], x[0], x[-1], hands)
        seen = len(X) >= 3
        if seen:
            e = np.interp(x, X, Y)
            self.lag = hands - float(np.median(e))
        else:                                                            # the edge is hidden: as far behind the hands as when it was last seen
            e = np.full(len(x), hands - self.lag)
        self.now = float((y - e).min())
        self.log.append((1000 * (self.now - type(self.cover).gap(self.cover)), 1000 * (self.head_y - self.real.head_y), h is not None, seen))
        return self.now


def episode(job, watch=None, more=''):
    """``more``: put behind the way's text, e.g. another body (card 423)."""
    from tools.blanket_cover import run
    from tools.blanket_cover.scene import Cover, Way, person as drawn
    _, _, name, seed = job
    way = SCRIPT[name] if WAYS[name] is None else SCRIPT['script, exact']
    p, cover, area = drawn(seed), None, None
    row = dict(robot='', cond=p.pose, method=name, person=seed, gender=p.gender, pose=p.pose, error='', good=0)
    try:
        cover = Cover(seed, Way(**run.way_of(way + more)))
        if WAYS[name] is not None:
            area = cover.area = SeenArea(cover)
            real = area.real
            cover.gap = area.gap
            y = min(real.head_y, 0.95)
            row.update(chin_first=round(1000 * (area.first - real.head_y), 1), high_mm=round(1000 * (area.highest(y) - real.highest(y)), 1), middle_mm=round(1000 * (area.middle - real.middle), 1))
        r = cover.run(watch)
        row.update({k: round(float(v), 4) for k, v in r.items()}, up=round(float(r['cover_min']), 4), peak_n=round(float(r['cloth_n']), 2), steps=round(r['seconds_task'] * 10))
        full = {**dict.fromkeys(run.FIELDS, ''), **row}
        row.update(good=int(run.good(full, force=10.0)), good20=int(run.good(full)), robot_n=round(float(r['robot_person_n']), 2))
    except Exception as x:                                                                               # noqa: BLE001
        row['error'] = '%s: %s' % (type(x).__name__, str(x)[:110])
        if cover is not None:
            row['peak_n'] = round(float(cover.peak['cloth']), 2)
    if area is not None:
        area.eye.close()
        area.other.close()
        if area.log:
            L = np.array(area.log, float)
            stop = L[:, 0][-1]
            row.update(gap_mm=round(float(np.median(np.abs(L[:, 0]))), 1), gap_far=round(float(np.quantile(np.abs(L[:, 0]), 0.9)), 1), gap_stop=round(float(stop), 1), chin_mm=round(float(L[-1, 1]), 1),
                       chin_seen=round(float(L[:, 2].mean()), 2), edge_seen=round(float(L[:, 3].mean()), 2))
    return row
