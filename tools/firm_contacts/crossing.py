"""Did the sleeve ever pass through the arm? Every triangle, after every physics step, against the arm as it is at that moment (hub card #531).

The arm has a middle line: from the trunk through shoulder, elbow, wrist and the hand's own ball to 15 mm below the skin of its tip, by the bodies and the hand of this very person in the simulation.
Cloth that gets on or off over the finger tips goes round the end of that line. Cloth that gets on or off anywhere else has to pass the line, whatever it does later: that is a **crossing**.

Why the middle and not the skin: the contact is soft. Pressed cloth sinks in by 0.3 mm at 1 kPa and by up to 2 cm where one point of its edge carries all the force. As long as it hasn't reached the
middle it is pushed back out on the side where it came in, and nothing has changed. From the middle on it is pushed out on the other side. How deep it went is kept beside it (``deep``: 0 on the skin,
1 at the middle), so nothing is hidden.

Between two steps nothing is missed: a triangle counts as soon as it is nearer to the line than cloth and arm moved in this step (at 0.00125 s mostly far less than 1 mm). A patch of cloth that is
drawn sideways through the arm never has the line in it at the moment of a step, only on one side before and on the other after.

The last 15 mm at the tip: cloth drawn tightly over the tip may sink in there; with the end of the line on the skin that would be a crossing.

Watched from where the scene puts the sleeve (``Sleeve.place``) to the end of the run. ``begins()`` says when the start is over; crossings before it are counted apart as well.

It is on in the paper's setup, ASSISTIVE_CLOTH_SKIN='arm, shared', and nowhere else. There a success with a crossing is no success (``judged``, called by tools/compare/run.py).
"""
import os

import mujoco
import numpy as np

SEEN = ('up_line', 'crossed', 'crossed_start', 'crossed_end', 'crossed_at', 'deep')     # what a row says more
TIP = 0.015                                                                # m: the line ends so far below the skin of the hand's tip
PARTS = ('hand', 'hand', 'forearm', 'upper arm', 'shoulder', 'trunk')
ARM = ('human/left_hand', 'human/left_forearm', 'human/left_upperarm', 'human/left_pecs', 'human/chest')


def wanted():
    return os.environ.get('ASSISTIVE_CLOTH_SKIN') == 'arm, shared'


class Arm:
    """The middle line of this model's left arm, from the tip of the hand to the trunk, and how thick it is there."""

    def __init__(self, m):
        self.b = [mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_BODY, x) for x in ARM]
        r = []
        for b in self.b[:3]:                                               # hand, forearm, upper arm: the geom that the cloth touches
            g = [g for g in range(m.ngeom) if m.geom_bodyid[g] == b and m.geom_contype[g] & 4]
            assert len(g) == 1, '%s has %d shapes that touch the cloth' % (m.body(b).name, len(g))
            r.append(float(m.geom_size[g[0], 0]))
            if b == self.b[0]:
                self.ball = g[0]
        self.radius = np.array(r)

    def line(self, d, below=0.0):
        """tip, middle of the hand's ball, wrist, elbow, shoulder, between the shoulders, chest. ``below``: the first point so far below the skin."""
        x, ball = d.xpos[self.b], d.geom_xpos[self.ball]
        out = ball - x[0]
        return np.vstack([ball + out / np.linalg.norm(out) * (self.radius[0] - below), ball, x])


def to_segment(P, a, b):
    """Distance of every point to the piece a-b, and the place on it, 0 to 1."""
    ab = b - a
    t = np.clip((P - a) @ ab / (ab @ ab), 0, 1)
    return np.linalg.norm(P - a - t[..., None] * ab, axis=-1), t


def between(P, Q, a, b):
    """Distance of every piece P-Q to the piece a-b (the nearest pair is inside both, or an end of one of them)."""
    u, v, w = Q - P, b - a, P - a
    A, B, C, D, E = (u * u).sum(-1), u @ v, v @ v, (u * w).sum(-1), w @ v
    det = A * C - B * B
    ok = det > 1e-18
    s, t = ((B * E - C * D) / np.where(ok, det, 1), (A * E - B * D) / np.where(ok, det, 1))
    inner = ok & (s >= 0) & (s <= 1) & (t >= 0) & (t <= 1)
    far = np.where(inner, np.linalg.norm(w + s[:, None] * u - t[:, None] * v, axis=-1), np.inf)
    out = np.minimum(far, np.minimum(to_segment(P, a, b)[0], to_segment(Q, a, b)[0]))
    for e in (a, b):
        k = np.clip(((e - P) * u).sum(-1) / np.maximum(A, 1e-18), 0, 1)
        out = np.minimum(out, np.linalg.norm(P + k[:, None] * u - e, axis=-1))
    return out


def distance(X, a, b):
    """Distance of every triangle X (n, 3, 3) to the piece a-b; 0 where the piece goes through it."""
    p, u, v = X[:, 0], X[:, 1] - X[:, 0], X[:, 2] - X[:, 0]
    out = np.min([between(X[:, i], X[:, (i + 1) % 3], a, b) for i in range(3)], axis=0)
    n = np.cross(u, v)
    nn = np.maximum((n * n).sum(-1), 1e-24)

    def inside(q):                                                         # q lies over the triangle's face
        w = q - p
        s, t = (np.cross(w, v) * n).sum(-1) / nn, (np.cross(u, w) * n).sum(-1) / nn
        return (s >= 0) & (t >= 0) & (s + t <= 1)
    ha, hb = ((a - p) * n).sum(-1), ((b - p) * n).sum(-1)                  # heights over its plane, times |n|
    for e, h in ((a, ha), (b, hb)):
        out = np.where(inside(np.broadcast_to(e, p.shape)), np.minimum(out, np.abs(h) / np.sqrt(nn)), out)
    cut = ha * hb < 0
    t = np.where(cut, ha / np.where(cut, ha - hb, 1), 0)
    return np.where(cut & inside(a + t[:, None] * (b - a)), 0.0, out)


class Watch:
    """The crossings of one run. ``look`` takes the cloth's points and the line once per step."""

    def __init__(self, T, radius):
        self.T, self.radius = np.asarray(T), np.asarray(radius, float)
        self.x = self.line = None
        self.events, self.open, self.step, self.deep, self.deep_at, self.started = [], None, 0, 0.0, '', 0

    def look(self, x, line):
        x, line = np.array(x), np.array(line)
        if self.x is not None and np.array_equal(x, self.x) and np.array_equal(line, self.line):
            return                                                         # the same moment again: the end of a control step is looked at as well, see ``install``
        a, b = line[:-1], line[1:]
        moved = 0.0 if self.x is None else float(np.linalg.norm(x - self.x, axis=1).max() + np.linalg.norm(line - self.line, axis=1).max())
        self.x, self.line, near = x, line, moved + 1e-6
        ab = b - a
        t = np.clip(((x[:, None] - a) * ab).sum(-1) / (ab * ab).sum(-1), 0, 1)
        far = np.linalg.norm(x[:, None] - a - t[..., None] * ab, axis=-1)      # points x pieces
        for part, r, q in zip(PARTS[1:4], self.radius, (np.linalg.norm(x - line[1], axis=1), far[:, 2], far[:, 3])):      # the ball by its middle point, forearm and upper arm by their middle lines
            deep = 1 - float(q.min()) / r
            if deep > self.deep:
                self.deep, self.deep_at = deep, part
        X = x[self.T]
        longest = np.sqrt(max(float(((X[:, i] - X[:, i - 1]) ** 2).sum(-1).max()) for i in range(3)))      # a triangle that touches the line has a corner nearer to it than its longest side
        hit = []
        for k in np.flatnonzero(far.min(axis=0) <= longest + near):
            i = np.flatnonzero(far[self.T, k].min(axis=1) <= longest + near)
            i = i[distance(X[i], a[k], b[k]) <= near]
            if len(i):
                on = far[self.T[i], k].argmin(axis=1)
                along = np.concatenate([[0], np.cumsum(np.linalg.norm(ab, axis=1))])
                hit += [(int(e), k, float(along[k] + t[self.T[e, c], k] * np.linalg.norm(ab[k]))) for e, c in zip(i, on)]
        if hit:
            self.deep, self.deep_at = 1.0, PARTS[hit[0][1]] if self.deep < 1 else self.deep_at
            if self.open is None:                                          # a new one; it goes on until no triangle touches the line any more
                self.open = dict(first=self.step, last=self.step, part=PARTS[hit[0][1]], cm=min(h[2] for h in hit) * 100, triangles=set())
                self.events.append(self.open)
            self.open['last'] = self.step
            self.open['triangles'].update(h[0] for h in hit)
        elif self.open is not None:
            self.open = None
        self.step += 1

    def begins(self):
        """The start is over, the method's run begins."""
        self.started = self.step

    def row(self, dt=1.0):
        """crossed: how often. crossed_start: how many of them began before the method did. crossed_at: the first ones: seconds after the method began, for how long, where, cm from the finger tips, triangles.
        crossed_end: the line is still in a triangle when the run ends."""
        E = self.events
        return dict(crossed=len(E), crossed_start=sum(e['first'] < self.started for e in E), crossed_end=int(self.open is not None), deep='%.2f %s' % (self.deep, self.deep_at) if self.deep_at else '0',
                    crossed_at='; '.join('%.2f s for %.3f s, %s, %.1f cm, %d triangles' % ((e['first'] - self.started) * dt, (e['last'] - e['first'] + 1) * dt, e['part'], e['cm'], len(e['triangles'])) for e in E[:4]))


NOW = {}                                                                   # the run that this process is in: sim, watch, arm


def place(sleeve):
    m = sleeve.sim.model
    f = sleeve.flex_id
    e, n, a = m.flex_elemdataadr[f], m.flex_elemnum[f], m.flex_vertadr[f]
    if NOW.get('model') is not m:
        NOW.update(model=m, arm=Arm(m), cloth=slice(int(a), int(a + m.flex_vertnum[f])), T=m.flex_elem[e:e + 3 * n].reshape(-1, 3).copy())
    NOW.update(sim=sleeve.sim, watch=Watch(NOW['T'], NOW['arm'].radius))


def begins():
    if 'watch' in NOW:
        NOW['watch'].begins()


def install():
    from assistive_mujoco.core.sim import Simulator
    from assistive_mujoco.envs.agents.sleeve import Sleeve
    from tools.compare import sleeve
    from tools.sleeve_off import run as off
    if getattr(Simulator, 'crossings', None):
        return
    step, whole, put = Simulator.physics_step, Simulator.step, Sleeve.place

    def look(self):
        if NOW.get('sim') is self:
            d = self.data
            NOW['watch'].look(d.flexvert_xpos[NOW['cloth']], NOW['arm'].line(d, TIP))

    def step_and_look(self):
        step(self)
        look(self)

    def whole_and_look(self, *a, **k):
        """After a physics step the places are still those from before it moved; ``Simulator.step`` works out the new ones at its end. Without this look the state in which a run ends, the one that is judged, was never looked at."""
        whole(self, *a, **k)
        look(self)

    def put_and_watch(self, *a, **k):
        put(self, *a, **k)
        place(self)
    Simulator.physics_step, Simulator.step, Sleeve.place, Simulator.crossings = step_and_look, whole_and_look, put_and_watch, True

    def then_begins(f):
        def g(*a, **k):
            r = f(*a, **k)
            begins()
            return r
        return g
    sleeve.start, off.ready = then_begins(sleeve.start), then_begins(off.ready)


def clear():
    """Before a run: a run that stops before the sleeve is placed has no watch, not the last one's."""
    for k in ('sim', 'watch'):
        NOW.pop(k, None)


def judged(row):
    """The row of a run with what was seen: a success with a crossing is no success, nor one without a valid start."""
    if row.get('start') or row.get('error'):
        row = dict(row, good=0, good15=0)
    if 'watch' not in NOW:
        return dict(row, good=0, good15=0, crossed='not watched') if not row.get('error') and not row.get('start') else row
    seen = NOW['watch'].row(float(NOW['model'].opt.timestep))
    return dict(row, **seen, **{k: 0 for k in ('good', 'good15') if seen['crossed'] and row.get(k)})
