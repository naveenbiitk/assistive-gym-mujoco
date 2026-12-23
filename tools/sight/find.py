"""Finding the mouth in a depth picture (card 364).

The robot knows the average head and the 25 main ways in which heads differ (from the same face model the people are
made from; every person also has 75 smaller ways and a smooth change that the robot does not know). It lays that head
into the measured points: place, turn, shape and how far the jaw is open. From then on it follows the head from
picture to picture. Because the whole visible head counts, the mouth is still found when a cup hides it.
"""
import numpy as np
from scipy.spatial import cKDTree
from scipy.spatial.transform import Rotation

from tools.sight.faces import data, normals, scalp

WAYS = 25                    # ways in which heads differ that the robot knows


def cross_rows(a, b):
    return np.column_stack([a[:, 1] * b[:, 2] - a[:, 2] * b[:, 1], a[:, 2] * b[:, 0] - a[:, 0] * b[:, 2],
                            a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0]])


class HeadModel:
    """The head as the robot knows it: average, ``WAYS`` ways to differ, the jaw, larger or smaller as a whole."""

    def __init__(self, ways=WAYS):
        z = data()
        centre = np.array([0, 0.0, 0.08])
        n = normals(z['mean'], z['triangles'])
        skin = np.unique(z['triangles'])
        skin = skin[((z['mean'][skin] - centre) * n[skin]).sum(1) > 0]
        self.skin = skin[z['mean'][skin, 2] > -0.02 - 0.3 * np.maximum(z['mean'][skin, 1] + 0.06, 0)]      # no neck
        self.triangles, self.lips = z['triangles'], z['inner_lips']
        self.basis = np.concatenate([z['identity'][:ways], z['moves']['jawOpen'][None], (z['mean'] - centre)[None]])   # (ways + 2, n, 3)
        self.mean, self.ways = z['mean'], ways
        self.prior_mean, self.prior_sd = np.r_[np.zeros(ways), 0.25, 0.0], np.r_[np.ones(ways), 0.1, 0.08]

    def shape(self, b):
        v = self.mean + np.tensordot(b, self.basis, 1)
        return v, normals(v, self.triangles)


class HeadFinder:
    """Follows one head. ``see(points)``: points of the person in the robot's frame (m)."""
    SIGMA = 0.004            # m: how far a measured point lies from the known head, all causes together
    GOOD, SURE = 1.0, 0.85   # merit below which it searches again with more turns; below which it does not trust itself
    LOST = 0.6               # less trust than this: the head has been lost
    HIDDEN = 0.12            # less of its skin than this in sight: it does not trust what is left
    STILL = 0.8              # the trust it takes to believe that a hardly visible head has not moved
    LITTLE = 0.3             # with less than this in sight it does not believe that the mouth has jumped by 2 cm
    LIPS = 3.0               # extra weight of the skin around the mouth
    SHARE = 0.04             # neighbouring points err together: this share of them counts as independent

    def __init__(self, model=None, start_box=None):
        self.model = model or HeadModel()
        self.forget()

    def forget(self):
        self.R, self.score, self.trust, self.merit, self.cost = None, -1.0, -1.0, -1.0, 1.0
        self.b = self.model.prior_mean.copy()
        self.info = np.diag(1 / self.model.prior_sd ** 2)
        self.seen = 0
        near = np.linalg.norm(self.model.mean - self.model.mean[self.model.lips].mean(0), axis=1)
        self.weight_face = 1 + self.LIPS * np.exp(-(near / 0.035) ** 2)
        self.hair = scalp(self.model.mean)
        self.weight = self.weight_face * (1 - 0.95 * self.hair)      # there may be hair: that part of the head says little
        self.bare = self.model.skin[self.hair[self.model.skin] < 0.3]
        self.out_sum, self.out_n = np.zeros(len(near)), np.zeros(len(near))
        self.worn, self.sure, self.doubts, self.last = False, False, 0, None
        self.open = self.most_open = 0.0
        self.build()

    def build(self):
        self.v, self.n = self.model.shape(self.b)
        self.tree = cKDTree(self.v[self.model.skin])

    # ------------------------------------------------------------------ this person's own surface
    def measure(self, p):
        """Note how far the measured skin and hair lie outside the known head, vertex by vertex."""
        x = (p - self.t) @ self.R
        dist, i = self.tree.query(x, distance_upper_bound=0.05)
        ok = np.isfinite(dist)
        x, i = x[ok], self.model.skin[i[ok]]
        out = ((x - self.v[i]) * self.n[i]).sum(1)
        aside = np.sqrt(np.maximum(dist[ok] ** 2 - out ** 2, 0))
        use = (aside < 0.012) & np.where(self.hair[i] > 0.3, (out > -0.008) & (out < 0.048), np.abs(out) < 0.012)
        np.add.at(self.out_sum, i[use], out[use])
        np.add.at(self.out_n, i[use], 1)

    def wear(self):
        """From now on follow this person's own surface where it has been seen, not the average one: with half of the
        face hidden, small differences would otherwise pull the head aside."""
        skin = self.model.skin
        have = skin[self.out_n[skin] >= 2]
        if len(have) < 100:
            return
        mean = self.out_sum[have] / self.out_n[have]
        d, near = cKDTree(self.v[have]).query(self.v[skin], k=6)
        w = np.exp(-(d / 0.006) ** 2) * np.sqrt(self.out_n[have][near])
        total = w.sum(1)
        out = np.where(total > 0.3, (w * mean[near]).sum(1) / np.maximum(total, 1e-9), 0.0)
        hidden_hair = (total <= 0.3) & (self.hair[skin] > 0.3)
        hair = have[self.hair[have] > 0.3]
        if len(hair) > 20:
            out[hidden_hair] = np.median(self.out_sum[hair] / self.out_n[hair])
        lips = self.v[self.model.lips].mean(0)
        self.v = self.v.copy()
        self.v[skin] += out[:, None] * self.n[skin]
        self.n = normals(self.v, self.model.triangles)
        self.tree = cKDTree(self.v[skin])
        self.weight = self.weight_face * np.where(self.hair > 0.3, 0.5, 1.0)
        self.weight[skin[hidden_hair]] = 0.0
        self.lips_at, self.worn = lips, True

    def mouth(self):
        lips = self.lips_at if self.worn else self.v[self.model.lips].mean(0)
        return self.R @ lips + self.t

    def face(self):
        """(mouth, direction out of the face, up in the face)."""
        return self.mouth(), -self.R[:, 1], self.R[:, 2]

    # ------------------------------------------------------------------
    def step(self, p, R, t, cut, shape):
        """One Gauss-Newton step on points ``p``; returns the new pose, shape and how well the points lie."""
        x = (p - t) @ R
        dist, i = self.tree.query(x, distance_upper_bound=3 * cut)
        ok = np.isfinite(dist)
        if ok.sum() < 40:
            return R, t, self.b, np.inf, 0, None
        x, i = x[ok], self.model.skin[i[ok]]
        n = self.n[i]
        r = ((x - self.v[i]) * n).sum(1)
        w = np.clip(1 - (dist[ok] / (3 * cut)) ** 2, 0, None) ** 2 * (np.abs(r) < cut) * self.weight[i]
        J = np.column_stack([cross_rows(x, n), n])
        if shape:
            J = np.column_stack([J, np.einsum('kij,ij->ik', self.model.basis[:, i], n)])
        scale = self.SHARE / self.SIGMA ** 2
        H, g = scale * (J * w[:, None]).T @ J, scale * (J * w[:, None]).T @ r
        full = H.copy()
        H[np.arange(6), np.arange(6)] += np.r_[np.full(3, 1 / 0.5 ** 2), np.full(3, 1 / 0.2 ** 2)]
        if shape:
            H[6:, 6:] += self.info
            g[6:] += self.info @ (self.centre - self.b)
        d = np.linalg.solve(H, g)
        turn = Rotation.from_rotvec(np.clip(d[:3], -0.3, 0.3)).as_matrix()
        R2, t2 = R @ turn, t + R @ np.clip(d[3:6], -0.05, 0.05)
        b = self.b + d[6:] if shape else self.b
        cost = float((w * r ** 2).sum() / max(w.sum(), 1e-9)) ** 0.5
        return R2, t2, b, cost, float(w.sum()) / len(p), full

    def agrees(self, R, t, view):
        """How well the whole known head fits the picture, not only the measured points: the share of its visible skin
        that lies on the measured surface, minus the skin that sticks out where the camera saw through."""
        if isinstance(view, list):
            each = [(self.agrees(R, t, v), self.trust, self.open) for v in view]
            self.trust, self.open = float(np.mean([x[1] for x in each])), float(np.max([x[2] for x in each]))
            return float(np.mean([x[0] for x in each]))
        picture, place, axes, focal = view
        v, n = self.v[self.bare] @ R.T + t, self.n[self.bare] @ R.T
        c = (v - place) @ axes
        towards = ((place - v) * n).sum(1) > 0.25 * np.linalg.norm(place - v, axis=1)
        z = -c[:, 2]
        h, w = picture.shape
        col, row = (c[:, 0] / z * focal + w / 2).astype(int), (-c[:, 1] / z * focal + h / 2).astype(int)
        ok = towards & (z > 0.1) & (col >= 0) & (col < w) & (row >= 0) & (row < h)
        if ok.sum() < 50:
            return -1.0
        seen = picture[row[ok], col[ok]]
        gap = np.where(seen > 0, seen, np.nan) - z[ok]
        fits, sticks_out = np.sum(np.abs(gap) < 0.008), np.sum(gap > 0.012)
        self.trust = float((fits - sticks_out) / max(fits + sticks_out, 60))   # of the skin that nothing hides
        self.open = float((fits + sticks_out) / ok.sum())                      # how much of the skin nothing hides
        return float((fits - 1.5 * sticks_out) / ok.sum())

    def judge(self, view):
        """One number for how well the head fits: skin on the surface, nothing sticking out, small distances."""
        self.score = self.agrees(self.R, self.t, view)
        self.merit = self.score + self.trust - 200 * min(self.cost, 0.01)
        return self.merit

    def first(self, p, view):
        """Find the head without knowing anything: it is the top of the person. Many turns are tried roughly, the
        best few completely, and the one that agrees best with the picture is kept."""
        top = np.percentile(p[:, 2], 99.7)
        cap = p[p[:, 2] > top - 0.05]
        near = p[(p[:, 2] > top - 0.24) & (np.linalg.norm(p[:, :2] - np.median(cap[:, :2], axis=0), axis=1) < 0.16)]
        if len(near) < 80:
            return False
        few = near[np.linspace(0, len(near) - 1, min(len(near), 250)).astype(int)]
        towards = np.mean([v[1] for v in view], axis=0) - near.mean(0)
        towards = towards / np.linalg.norm(towards)
        best = self.search(near, few, towards, view, (-60, -40, -20, 0, 20, 40, 60), (-25, 0, 25), (-20, 0, 20), 6)
        if best is None or best[0] < self.GOOD:
            more = self.search(near, few, towards, view, range(-60, 61, 15), (-35, -12, 12, 35), (-35, -12, 12, 35), 14, (0.0, -0.13))
            best = max((x for x in (best, more) if x is not None), key=lambda x: x[0], default=None)
        if best is None:
            self.R, self.b = None, self.model.prior_mean.copy()
            self.build()
            return False
        self.merit, self.R, self.t, self.b = best
        self.build()
        return True

    def rough_place(self, R, near, towards):
        """Top on top, and the visible side of the known head's upper 14 cm on the measured one."""
        v, n = self.v[self.model.skin] @ R.T, self.n[self.model.skin] @ R.T
        top, measured = v[:, 2].max(), np.percentile(near[:, 2], 99.5)
        mine = v[(v[:, 2] > top - 0.14) & (n @ towards > 0.3)]
        theirs = near[near[:, 2] > measured - 0.14]
        return np.r_[theirs[:, :2].mean(0) - mine[:, :2].mean(0), measured - top]

    def possible(self, R):
        """A seated person looks roughly to the front and holds the head roughly upright."""
        return R[1, 1] > 0.35 and R[2, 2] > 0.35

    def search(self, near, few, towards, view, yaws, nods, leans, most, sizes=(0.0,)):
        tries = []
        for size in sizes:
            self.b = self.model.prior_mean.copy()
            self.b[-1] = size
            self.build()
            tries += self.rough(near, few, towards, view, yaws, nods, leans)
        tries.sort(key=lambda x: -x[0])
        kept, best = [], None
        for _, R, t, b in tries:
            if all(np.linalg.norm(Rotation.from_matrix(R.T @ Q).as_rotvec()) > 0.2 or b[-1] != c[-1] for Q, c in kept):
                kept.append((R, b))
                self.R, self.t, self.b = R, t, b.copy()
                self.build()
                self.fit(near, (0.015,) * 5 + (0.01,) * 8)
                merit = self.judge(view)
                if self.possible(self.R) and (best is None or merit > best[0]):
                    best = merit, self.R, self.t, self.b
            if len(kept) == most * len(sizes):
                break
        return best

    def rough(self, near, few, towards, view, yaws, nods, leans):
        """All turns, only roughly, with the head as it is now."""
        tries = []
        for yaw in yaws:
            for nod in nods:
                for lean in leans:
                    R = Rotation.from_euler('ZXY', [yaw, nod, lean], degrees=True).as_matrix()
                    first = R
                    for hair in (0.0, 0.025):                 # how far hair may lift the top
                        R, t = first, self.rough_place(first, near, towards) - [0, 0, hair]
                        for k in range(8):
                            R, t, _, cost, share, _ = self.step(few, R, t, 0.03 if k < 4 else 0.015, False)
                            if not np.isfinite(cost):
                                break
                        if np.isfinite(cost) and self.possible(R):
                            tries.append((self.agrees(R, t, view), R, t, self.b))
        return tries

    def fit(self, p, cuts, shape=True):
        """Lay the head into the points; returns the last step's equations or None."""
        self.centre, full = self.model.prior_mean if not self.seen else self.b.copy(), None
        for cut in cuts:
            if len(p) < 40:
                return None
            self.R, self.t, self.b, self.cost, self.share, full = self.step(p, self.R, self.t, cut, shape)
            if full is None:
                return None
            if shape:
                self.build()
        return full

    def see(self, points, view, learn=True, most=1500):
        """Use one picture: the person's points and ``view``, for every camera (picture, its place, its axes, focal
        length in pixels). ``learn``: also the head's shape and the jaw, not only place and turn; only while nothing is in front of the
        mouth. Returns True when the head was found in it."""
        p = points
        if self.R is None and (len(p) < 200 or not self.first(p, view)):
            return False
        p = p[np.linalg.norm(p - (self.t + self.R @ np.array([0, -0.02, 0.08])), axis=1) < 0.2]
        if len(p) > most:
            p = p[np.random.default_rng(self.seen).choice(len(p), most, replace=False)]
        if self.seen >= 3 and self.open < 0.7 * self.most_open:
            learn = False                                    # the arm has come in between
        if not learn and not self.worn and self.seen >= 3:
            self.wear()
        learn = not self.worn
        full = self.fit(p, (0.02, 0.012, 0.008, 0.008, 0.008) if self.seen else (0.015,) * 3 + (0.008,) * 8, learn)
        if full is None:
            self.trust = -1.0
            return self.doubt()
        if learn:
            self.learn(full)
        self.seen += 1
        self.judge(view)
        if learn and self.trust > 0.8 and self.seen > 2:
            self.measure(p)
        self.most_open = max(self.most_open, self.open)
        if self.seen > 1 and (self.trust < self.LOST or self.open < self.HIDDEN or (self.open < self.LITTLE and self.jump() > 0.02)):
            if not self.still_there(view):
                return self.doubt()
        self.sure, self.doubts, self.last = True, 0, (self.R, self.t)
        return True

    def still_there(self, view):
        """Little is in sight. Does that little lie where the head was last? Then it takes it that nothing has moved."""
        if self.last is None:
            return False
        here = self.R, self.t
        self.R, self.t = self.last
        self.judge(view)
        if self.trust > self.STILL and self.open > self.HIDDEN / 2:
            return True
        self.R, self.t = here
        return False

    def jump(self):
        """m: how far the mouth is from where it was in the last picture that it was sure of."""
        if self.last is None:
            return 0.0
        now, here = self.mouth(), (self.R, self.t)
        self.R, self.t = self.last
        before = self.mouth()
        self.R, self.t = here
        return float(np.linalg.norm(now - before))

    def doubt(self):
        """The head does not fit the picture any more: keep the last good place, and search anew after a while."""
        self.sure = False
        self.doubts += 1
        if self.last is not None:
            self.R, self.t = self.last
        return False

    def learn(self, full):
        """Remember what this picture says about the shape once place and turn are free."""
        A, B, C = full[:6, :6] + 1e-6 * np.eye(6), full[:6, 6:], full[6:, 6:]
        gain = C - B.T @ np.linalg.solve(A, B)
        self.info = self.info + gain
