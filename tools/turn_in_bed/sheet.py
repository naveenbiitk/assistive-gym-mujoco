"""A turning sheet that lies under the person, pulled at its edge (card #379).

Nurses turn people with a sheet that stays under them from shoulders to buttocks, often with handles or a stiff rod in its edge. It is modelled as strips side by side, each about
10 cm wide. A strip has no weight and hardly stretches. It is held under the person, where their weight presses it into the bed, comes out at the side, lies against whatever
it is pulled around (back, side, arm) and runs straight to the rod. So its tension presses on the skin where it bends round the body, and draws at the place where it is held. If it
is pulled harder than the weight can hold, it slides out from under the person. Neighbouring strips are one cloth: a strip that is stretched more than its neighbours is helped by
them (``SHARE``). Not modelled: friction along the skin outside the pressed part, folds, and the cloth's pull along the person. ``check.py`` compares its pull with a sum that can be done by hand, and with what carers need.
"""
import math

import numpy as np

from foam import MMHG, _push, njit

STRIP = 0.10                                                           # m, about the width of a strip
STRETCH = 1500.0                                                       # N/m per strip: woven cotton gives way by a few percent (its threads straighten) before it gets stiff
DRAG = 15.0                                                            # Ns/m per strip
SHARE = 2.0                                                            # how strongly neighbours share: stiffness against shearing over stiffness against stretching, a guess for cotton
EVERY = 5                                                              # steps: how often it is worked out what a strip lies against
MOST = 40                                                              # the most places at which a strip bends


@njit(cache=True)
def _long(x, e, path, n):
    """Length of a strip from the place where it is held to the rod's point ``e``."""
    s = 0.0
    for k in range(n):
        a = x[path[k]]
        b = x[path[k + 1]] if k + 1 < n else e
        s += math.sqrt((b[0] - a[0]) ** 2 + (b[1] - a[1]) ** 2 + (b[2] - a[2]) ** 2)
    return s


@njit(cache=True)
def _find(x, area, press, use, y, width, side, E, path, count, load, most):
    """What every strip lies against, like a thread pulled tight from the place where it is held, round the body, to the rod. Seen from the head's end, the rod to the right."""
    near = np.zeros(len(x), np.int64)
    for i in range(len(y)):
        n, held, total = 0, 0, 0.0
        for j in range(len(x)):
            if use[j] and abs(x[j, 1] - y[i]) < 0.6 * width:
                near[n] = j
                n += 1
                if press[j] > 0:
                    held += 1
                    total += press[j] * area[j]
        count[i], load[i] = 0, total
        if held == 0:
            continue
        who, at = np.zeros(held, np.int64), np.zeros(held)
        k = 0
        for q in range(n):
            j = near[q]
            if press[j] > 0:
                who[k], at[k] = j, side * x[j, 0]
                k += 1
        order, c, start = np.argsort(at), 0.0, who[0]
        for q in order:                                                # held where 70 % of the weight lies behind it
            c += press[who[q]] * area[who[q]]
            start = who[q]
            if c >= 0.7 * total:
                break
        path[i, 0], m = start, 1
        px, pz = side * x[start, 0], x[start, 2]
        ex, ez = side * E[i, 0], E[i, 2]
        way = 0.0                                                      # the direction it has now: at first flat along the bed, outwards
        while m < most:
            vx, vz = ex - px, ez - pz
            L = max(math.sqrt(vx * vx + vz * vz), 1e-9)
            best, bend = -1, 1e9
            for q in range(n):
                j = near[q]
                rx, rz = side * x[j, 0] - px, x[j, 2] - pz
                if (vx * rz - vz * rx) / L < -0.002 and rx * rx + rz * rz > 1.6e-5:      # on the wrong side of the straight line to the rod
                    a = (math.atan2(rz, rx) - way + math.pi) % (2 * math.pi) - math.pi
                    if -0.5 < a < bend:
                        used = False
                        for k in range(m):
                            used = used or path[i, k] == j
                        if not used:
                            best, bend = j, a
            if best < 0:
                break
            rx, rz = side * x[best, 0] - px, x[best, 2] - pz
            way = math.atan2(rz, rx)
            px, pz = side * x[best, 0], x[best, 2]
            path[i, m] = best
            m += 1
        count[i] = m


@njit(cache=True)
def _pull(x, area, body, width, E, VE, cvel, com, xipos, xfrc, rod, path, count, load, mu, free, slid, T, wrap, mix, total):
    total[:] = 0.0
    wrap[:] = 0.0
    u, w = np.zeros(3), np.zeros(3)
    over = np.zeros(len(count))
    for i in range(len(count)):
        over[i] = max(-0.05, _long(x, E[i], path[i], count[i]) - free[i]) if count[i] else -0.05
    over = mix @ over
    for i in range(len(count)):
        T[i], n = 0.0, count[i]
        if n == 0 or over[i] <= 0:
            continue
        a = path[i, n - 1]
        b = body[a]
        d = E[i] - x[a]
        d = d / max(math.sqrt((d * d).sum()), 1e-9)
        r = x[a] - com[b]
        v = (VE[i] - cvel[b, 3:]) - np.cross(cvel[b, :3], r)
        t = max(0.0, STRETCH * over[i] + DRAG * (d * v).sum())
        most = 2 * mu * load[i]                                        # held on both sides: by the skin and by the mattress
        if t > most:
            free[i] += (t - most) / STRETCH
            slid[i] += (t - most) / STRETCH
            t = most
        T[i] = t
        w[:] = 0.0
        before = 0.0
        for k in range(n):
            q = x[path[i, k + 1]] if k + 1 < n else E[i]
            for c in range(3):
                u[c] = q[c] - x[path[i, k], c]
            L = max(math.sqrt((u * u).sum()), 1e-9)
            u /= L
            f = t * (u - w)
            j = path[i, k]
            _push(xfrc, xipos, body[j], x[j], f[0], f[1], f[2])
            if k:                                                      # pressure where it bends round the skin
                wrap[j] = max(wrap[j], math.sqrt((f * f).sum()) / (width * max(0.5 * (before + min(L, 0.05)), 0.02)))
            before = min(L, 0.05)
            w[:] = u
        _push(xfrc, xipos, rod, E[i], -t * u[0], -t * u[1], -t * u[2])
        for c in range(3):
            total[c] += t * u[c]


class Sheet:
    """``rod``: the MuJoCo body of the stiff rod in the edge, its long side (its y) along the person; ``half``: half its length; the sheet lies from ``y0`` to ``y1``."""

    def __init__(self, m, skin, rod, half, y0, y1, mu=0.45, side=-1.0):
        self.m, self.skin, self.rod, self.mu, self.side = m, skin, rod, mu, side
        n = max(2, int(round((y1 - y0) / STRIP)))
        self.y = y0 + (np.arange(n) + 0.5) * (y1 - y0) / n             # where the strips lie on the bed
        self.width = (y1 - y0) / n
        self.at = np.c_[np.zeros(n), np.linspace(-half, half, n), np.zeros(n)]       # where they end on the rod
        self.n = n
        self.free = np.zeros(n)                                        # m, between the place where it is held and the rod
        self.T, self.slid, self.load = np.zeros(n), np.zeros(n), np.zeros(n)
        self.path, self.count = np.zeros((n, MOST), np.int64), np.zeros(n, np.int64)
        self.use = ~np.isin(skin.part, ('head', 'neck'))
        self.wrap, self.total = np.zeros(skin.n), np.zeros(3)
        D = np.diff(np.eye(n), axis=0)
        self.mix = np.ascontiguousarray(np.linalg.inv(np.eye(n) + SHARE * D.T @ D))
        self.k, self.tied = 0, False

    def over(self, d, press, body, crest):
        """From now on the sheet runs over the wedge's upper edge (``crest``: two ends of it in the frame of ``body``) before it comes to the rod, and slides on it without friction. So a pull at
        the rod draws the wedge towards the person and down. The person's weight holds the sheet's other end."""
        self.mid, self.tied = body, True
        self.crest = np.linspace(crest[0], crest[1], self.n)
        self.find(press, self.ends(d))

    def points(self, d, body, at):
        return d.xpos[body] + at @ d.xmat[body].reshape(3, 3).T

    def ends(self, d):
        """Where the strips' free part ends: at the rod, or at the edge they run over."""
        return self.points(d, self.mid, self.crest) if self.tied else self.points(d, self.rod, self.at)

    def spare(self, d):
        """m: how much longer the strips are than they need to be."""
        E = self.ends(d)
        r = np.linalg.norm(self.points(d, self.rod, self.at) - E, axis=1) if self.tied else 0.0
        return self.free - self.long(E) - r

    def find(self, press, E):
        _find(self.skin.x, self.skin.area, press, self.use, self.y, self.width, self.side, E, self.path, self.count, self.load, 1 if self.tied else MOST)

    def long(self, E):
        return np.array([_long(self.skin.x, E[i], self.path[i], self.count[i]) for i in range(self.n)])

    def lay(self, d, press, slack):
        """The rod is where it is; every strip gets ``slack`` metres more than it needs to reach it."""
        E = self.ends(d)
        self.find(press, E)
        self.free = self.long(E) + slack

    def act(self, d, press):
        """Adds the forces of all strips on the person and on the rod. Returns the whole pull on the person."""
        E = self.ends(d)
        if self.k % EVERY == 0:                                        # the sheet itself does not get longer or shorter by looking again
            old = self.long(E)
            self.find(press, E)
            new = self.long(E)
            self.free += np.where((old > 0) & (self.count > 0), new - old, 0)
        self.k += 1
        r = self.mid if self.tied else self.rod
        cv, more = d.cvel[r], 0.0
        if self.tied:
            G = self.points(d, self.rod, self.at) - E
            more = np.linalg.norm(G, axis=1)
            self.free -= more
        VE = cv[3:] + np.cross(cv[:3], E - d.subtree_com[self.m.body_rootid[r]])
        _pull(self.skin.x, self.skin.area, self.skin.body, self.width, E, VE, d.cvel, d.subtree_com[self.skin.root], d.xipos, d.xfrc_applied, r, self.path, self.count, self.load,
              self.mu, self.free, self.slid, self.T, self.wrap, self.mix, self.total)
        if self.tied:                                                  # the part from the edge to the rod
            self.free += more
            F = self.T[:, None] * G / np.maximum(more, 1e-6)[:, None]
            for b, x, f in ((r, E, F), (self.rod, E + G, -F)):
                d.xfrc_applied[b, :3] += f.sum(axis=0)
                d.xfrc_applied[b, 3:] += np.cross(x - d.xipos[b], f).sum(axis=0)
        return self.total

    def hardest(self):
        """mmHg, where the sheet bends round the skin."""
        return float(self.wrap.max()) / MMHG
