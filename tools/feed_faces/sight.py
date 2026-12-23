"""The same bite, but nobody tells the robot where the mouth is or whether it is open (card 374).

Camera, noise, mounting error and head finder are those of card 364 (``tools/sight``, not changed): one depth camera, no
colour, on a holder at the left armrest. That finder knows a head whose jaw keeps still. Added here:

* the head is followed by its upper part only, because the chin moves while the person eats;
* in every picture the known chin is turned about the jaw's hinge until it lies on the measured one. That angle says how far
  the mouth is open, when it has finished opening, and when it closes on the spoon.

The robot looks at the person before it takes the spoon to the start, plans round the points that it has measured, and then
looks five times a second. It never gets the true mouth, jaw or body.
"""
import mujoco
import numpy as np
from scipy.sparse import coo_array
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree

from tools.feed_faces.bite import about
from tools.feed_faces.make_mouths import hinge
from tools.feed_faces.mouth import data as mouth_data
from tools.sight.camera import FOCAL, HEIGHT, WIDTH, Known
from tools.sight.eyes import Eyes
from tools.sight.find import HeadFinder, HeadModel

FULL = np.radians(25.3)                       # the face model's own jaw movement at 1


class KnownNoSkin(Known):
    """The person here is drawn as skins, which have to go too when the robot pictures the scene without the person."""

    def picture(self, camera, data, place, axes):
        flag = mujoco.mjtVisFlag.mjVIS_SKIN
        camera.option.flags[flag] = 0
        try:
            return super().picture(camera, data, place, axes)
        finally:
            camera.option.flags[flag] = 1


class ClosedMouth(HeadModel):
    """The robot looks while the person waits: the mouth is about closed."""

    def __init__(self):
        super().__init__()
        self.prior_mean, self.prior_sd = self.prior_mean.copy(), self.prior_sd.copy()
        self.prior_mean[self.ways], self.prior_sd[self.ways] = 0.0, 0.03
        size = np.linalg.norm(self.basis[self.ways], axis=1)
        z = mouth_data()                                            # the hinge of the average jaw
        low = z['mean'][z['low_teeth']]
        _, self.axis = hinge(low, low + z['moves']['jawOpen'][z['low_teeth']])
        arm = np.linalg.norm((self.mean - self.axis)[:, 1:], axis=1)
        self.with_jaw = np.clip(size / np.maximum(2 * np.sin(FULL / 2) * arm, 1e-6), 0, 1)
        self.with_jaw[size < 0.02 * size.max()] = 0.0

    def opened(self, v, n, q, share):
        """Points ``v`` that go with the jaw by ``share``, and their normals, with the jaw open by ``q`` rad."""
        a = q * share
        turn = lambda y, z: (np.cos(a) * y - np.sin(a) * z, np.sin(a) * y + np.cos(a) * z)
        y, z = turn(v[:, 1] - self.axis[1], v[:, 2] - self.axis[2])
        return np.column_stack([v[:, 0], self.axis[1] + y, self.axis[2] + z]), np.column_stack([n[:, 0], *turn(n[:, 1], n[:, 2])])


class UpperHead(HeadFinder):
    """Once it knows the person's shape it follows the head by the part that does not move with the jaw."""

    def wear(self):
        super().wear()
        if self.worn:
            still = np.clip(1 - 4 * self.model.with_jaw, 0, 1)
            self.weight = self.weight * still
            self.bare = self.bare[self.model.with_jaw[self.bare] < 0.1]


class Look:
    """What the robot sees, in the form in which ``Bite`` wants it."""
    BEFORE, EVERY = 12, 0.2                    # pictures before it takes the spoon to the start; s between pictures afterwards
    ANGLES = np.radians(np.arange(-3, 41, 1.5))
    OPEN_ENOUGH, BACK = np.radians(5), np.radians(4)
    SURE = 1.0                                 # how well the head has to fit before anything moves (card 364: 0.85, but there it kept looking)
    JUMP = 0.002                               # m: how much better an angle has to fit that is 10 degrees or more from the last one
    LONG = 1.5                                 # s that the mouth has been open: then it has finished opening, however much the reading trembles

    def __init__(self, env, seed):
        self.env = env
        self.eyes = Eyes(env, seed, watch_cup=False)
        self.eyes.known = KnownNoSkin(env)
        self.model = ClosedMouth()
        self.eyes.finder = UpperHead(self.model)
        self.q, self.angles, self.last, self.closed_at, self.most, self.least, self.least_at = 0.0, [], None, None, 0.0, None, 0.0
        self.closing, self.open_since = False, 0.0
        self.failed, self.blind, self.errors = False, 0, []

    # ------------------------------------------------------------------ before the bite
    def before(self):
        """Looks at the person who waits. Returns the face as ``told_before`` does, or None."""
        f = self.eyes.finder
        for _ in range(5):                                         # it may try again
            self.waiting = []                                      # the person's points while the mouth is closed
            for k in range(self.BEFORE + self.eyes.SETTLED):
                self.eyes.look(learn=True)
                if k >= self.eyes.SETTLED + 2:
                    self.waiting.append(self.eyes.points)
            self.merit = -1.0 if f.R is None else float(f.merit)
            if self.merit >= self.SURE:
                break
            f.forget()
        else:
            self.failed = True
            return None
        self.remember()
        f.wear()
        self.closed_angle = 0.0
        self.on_chin = self.chin()
        self.closed_angle = self.jaw() or 0.0
        mouth, out, up = f.face()
        return dict(mouth=mouth, out=out, up=up, middle=mouth - 0.015 * up)

    def remember(self):
        """The person as points, for planning: what was measured, the known head, and the other side of the body as the mirror image."""
        f = self.eyes.finder
        head = f.v[f.model.skin] @ f.R.T + f.t
        body = self.eyes.points[cKDTree(head).query(self.eyes.points)[0] > 0.04]
        p = np.vstack([self.eyes.points, head, body * [-1, 1, 1]])
        self.cloud = p[np.unique((p / 0.015).round().astype(int), axis=0, return_index=True)[1]]
        self.cloud = self.cloud[cKDTree(p).query_ball_point(self.cloud, 0.02, return_length=True) > 5]
        self.tree = cKDTree(self.cloud)

    # ------------------------------------------------------------------ the jaw
    def chin(self):
        """This person's own chin and cheeks below the lower lip as they were measured while the mouth was closed, in the head's
        axes: (place, normal, share that goes with the jaw). The known head only says which points belong to it."""
        f, m = self.eyes.finder, self.model
        x = (np.vstack(self.waiting) - f.t) @ f.R
        far, i = f.tree.query(x, distance_upper_bound=0.025)
        x, i, far = x[np.isfinite(far)], m.skin[i[np.isfinite(far)]], far[np.isfinite(far)]
        out = ((x - f.v[i]) * f.n[i]).sum(1)
        aside = np.sqrt(np.maximum(far ** 2 - out ** 2, 0))          # neck and shoulder lie beside or below it, not on it
        towards = (self.eyes.views[0][1] - f.t) @ f.R - x
        facing = (towards * f.n[i]).sum(1) > 0.25 * np.linalg.norm(towards, axis=1)          # what looks away cannot have been seen
        low = (m.with_jaw[i] > 0.7) & (x[:, 2] < f.lips_at[2] - 0.006) & (aside < 0.006) & (np.abs(out) < 0.010) & facing
        x, i = x[low], i[low]
        cell, back, n = np.unique((x / 0.003).round().astype(int), axis=0, return_inverse=True, return_counts=True)
        mean = lambda y: np.stack([np.bincount(back.ravel(), c) for c in y.T], 1) / n[:, None]
        some = n >= 3
        normal, x = mean(f.n[i]), mean(x)
        near = coo_array(cKDTree(x[some]).sparse_distance_matrix(cKDTree(x[some]), 0.0065))          # and it is one piece, next to the lower lip
        piece = connected_components(near)[1]
        size, away = np.bincount(piece), np.linalg.norm(x[some] - f.lips_at, axis=1)
        nearest = [away[piece == k].min() if n >= min(20, size.max()) else np.inf for k, n in enumerate(size)]
        some[np.flatnonzero(some)[piece != int(np.argmin(nearest))]] = False
        return x[some], (normal / np.linalg.norm(normal, axis=1)[:, None])[some], mean(m.with_jaw[i][:, None])[some, 0]

    def jaw(self):
        """rad: the angle at which the known chin lies on the measured one."""
        f, m = self.eyes.finder, self.model
        picture, place, axes, focal = self.eyes.views[0]
        v0, n0, share = self.on_chin
        costs = np.full(len(self.ANGLES), np.nan)
        for i, q in enumerate(self.ANGLES):
            v, n = m.opened(v0, n0, q, share)
            v, n = v @ f.R.T + f.t, n @ f.R.T
            c, away = (v - place) @ axes, np.linalg.norm(place - v, axis=1)
            z, facing = -c[:, 2], ((place - v) * n).sum(1) / away
            col, row = (c[:, 0] / z * focal + WIDTH / 2).astype(int), (-c[:, 1] / z * focal + HEIGHT / 2).astype(int)
            ok = (facing > 0.25) & (col >= 0) & (col < WIDTH) & (row >= 0) & (row < HEIGHT)
            seen = picture[row[ok], col[ok]]
            gap = (np.where(seen > 0, seen, np.nan) - z[ok]) * facing[ok]          # distance along the skin's normal
            gap = gap[np.isfinite(gap) & (gap > -0.01)]            # something in front of the chin says nothing
            if len(gap) >= max(20, 0.12 * len(v0)):
                costs[i] = np.minimum(np.abs(gap), 0.012).mean()
        self.costs, self.chin_seen = costs, int(np.isfinite(costs).sum())
        if self.chin_seen < 5:
            return None
        if self.angles:                                            # of two angles that fit it takes the one nearer to the last
            costs = costs + self.JUMP * np.minimum(1, ((self.ANGLES - self.closed_angle - self.angles[-1][1]) / np.radians(10)) ** 2)
        i = int(np.nanargmin(costs))
        q = self.ANGLES[i]
        if 0 < i < len(costs) - 1 and np.isfinite(costs[[i - 1, i + 1]]).all():
            a, b, c = costs[i - 1], costs[i], costs[i + 1]
            q += 0.5 * (a - c) / max(a - 2 * b + c, 1e-9) * (self.ANGLES[1] - self.ANGLES[0])
        return float(q)

    # ------------------------------------------------------------------ during the bite
    def picture(self, now):
        eyes = self.eyes
        eyes.look(learn=False)
        self.blind += not eyes.found
        q = self.jaw() if eyes.found else None
        if q is not None:
            q = max(0.0, q - self.closed_angle)
            self.angles.append((now, q))
            self.q = float(np.median([a for _, a in self.angles[-2:]]))
            before = self.env.arm.bite.state in ('comes', 'waits')               # nothing to close on yet
            lately = float(np.median([a for _, a in self.angles[-3:]]))
            self.most = lately if before else max(self.most, lately)
            if not before and not self.closing and self.most > self.OPEN_ENOUGH and lately < min(0.65 * self.most, self.most - self.BACK):
                self.closing, self.least, self.least_at = True, self.q, now
            if self.closing:
                if self.q < self.least - np.radians(1.5):
                    self.least, self.least_at = self.q, now
                if self.closed_at is None and now - self.least_at >= 0.39:
                    self.closed_at = now

    def see(self):
        now = self.env.sim.data.time
        if self.last is None or now - self.last > self.EVERY - 1e-6:
            self.last = now
            self.picture(now)
            self.note()
        f, m = self.eyes.finder, self.model
        lips = f.lips_at
        low = m.axis + about(np.array([1.0, 0, 0]), self.q, lips - m.axis)
        mouth, out, up = f.face()
        recent = [a for t, a in self.angles if t > now - 0.7]
        if self.q < self.OPEN_ENOUGH:
            self.open_since = now
        steady = len(recent) >= 3 and max(recent) - min(recent) < np.radians(4) and self.q > self.OPEN_ENOUGH or now - self.open_since > self.LONG
        return dict(mouth=mouth, out=out, up=up, opening=float(np.linalg.norm(low - lips)), middle=mouth + f.R @ (low - lips) / 2, steady=steady and not self.closing,
                    closing=self.closing, closed=self.closed_at is not None, closed_at=self.closed_at or 0.0)

    # ------------------------------------------------------------------ for the record only, never used by the robot
    def note(self):
        env, f = self.env, self.eyes.finder
        d = env.sim.data
        R, p = d.xmat[env.head_id].reshape(3, 3), d.xpos[env.head_id]
        off = R.T @ (f.mouth() - p) - env.face.mouth
        self.errors.append((d.time, *off, self.q, max(0.0, float(d.qpos[env.eater.jaw_q])), f.trust, f.open))

    def report(self):
        e = np.array(self.errors) if self.errors else np.full((1, 8), np.nan)
        mm = lambda x: round(1000 * float(np.median(x)), 1)
        return dict(sees_mm=mm(np.linalg.norm(e[:, 1:4], axis=1)), sees_mm_90=round(1000 * float(np.percentile(np.linalg.norm(e[:, 1:4], axis=1), 90)), 1),
                    side_mm=mm(e[:, 1]), front_mm=mm(e[:, 2]), up_mm=mm(e[:, 3]), jaw_deg=round(float(np.degrees(np.median(np.abs(e[:, 4] - e[:, 5])))), 1), blind=self.blind, merit=round(self.merit, 2))

    def close(self):
        self.eyes.close()

