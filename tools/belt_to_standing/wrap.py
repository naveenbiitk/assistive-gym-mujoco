"""The wrap gripper of dot-tasks PR 94 (``gripper.py`` there, same author) and the search for its way round the person: eight straight links in a chain, like two long fingers that
start behind the back and bend round the waist. The belt hangs on all of them by magnets.

New here: the belt comes in five lengths, not one made for each person; the links are drawn out to that length beforehand. The person leans forward, and the belt ends up square to the
back instead of level. The chair is one of boxes and bars. The coupling for the robot's hand has to pass too.

The gripper's own frame: the middle joint at 0, x to the left finger's tip (the person's left), y backwards, z up. A place of the gripper is seven numbers: the directions of the four links
(0: sideways, pi/2: forwards; the right finger is the left one's mirror image), its tilt (what is in front goes down), and the middle joint's y and z."""
import os

import mujoco
import numpy as np
from scipy.interpolate import PchipInterpolator

from assistive_mujoco.envs.human_creation import PREFIX

NX, NY = 25, 3                                                         # points of the belt along and across
STATIONS = (0, 3, 6, 10, 14, 18, 21, 24)                               # where a prong holds it, at both edges
HANDLES = (7, 9, 14, 16)                                               # each is sewn on between this row of points and the next: right side, right back, left back, left side. The side ones sit
#   further back than on a belt that is made to measure (6 and 17): these belts are 12 to 22 cm longer than the waist, and what is too long is all in front. With the handles in front of the hips
#   the lift tips people back on the seat: in card 367's scene 7 of 14 instead of 14 of 14 stood up.
if os.environ.get('CHAIN_SIDE_HANDLES') == 'front':                    # for comparison: where they were on the belt made to measure
    STATIONS, HANDLES = (0, 3, 7, 10, 14, 17, 21, 24), (6, 9, 14, 17)
WIDTH, STRAP, MASS, SKIN = 0.10, 0.05, 0.40, 0.003                     # wide at the back and the sides, a narrow strap in front; kg; half its thickness, m
SIZES = (0.80, 0.90, 1.00, 1.10, 1.20)                                 # the belts there are, m; the strap is pulled in by what is too long
SPARE = 0.10                                                           # the belt is at least this much longer than the waist while it goes on, m

COLS = ((12, 9), (9, 6), (6, 3), (3, 0))                               # belt points spanned by each link of the right finger
CLIP = (10.4, 6.4 if HANDLES[0] == 7 else 7.4, 3.5, 0.5)               # where on the link its prong goes down to the belt's lower edge, clear of the handles
BAR, PRONG, BOOM = 0.008, 0.004, 0.012                                 # radii, m
ABOVE, BEHIND, BOOM_UP, REACH = 0.012, 0.012, 0.028, 0.66              # links run this far above the belt's edge and behind it; the boom above them; from the middle joint to the coupling
BELL = 0.045                                                           # radius of the coupling, m
BENDS = (*np.linspace(0, 2.95, 27).round(3), None)                     # None: closed
HOOKS, TILTS = (0.0, 0.33, 0.67, 1.0), (0.0, 0.13, 0.26, 0.39)
TIGHT, ROOM = 0.11, 0.04                                               # the tightest bend, m; further away than this counts no more

ALONG = np.arange(NX) - NX // 2
WIDE = np.interp(np.abs(ALONG), [6, 8], [WIDTH, STRAP])
ACROSS = WIDE[:, None] * np.linspace(-0.5, 0.5, NY)


def size_for(waist):
    """The shortest belt that is long enough."""
    need = waist + 2 * np.pi * SKIN + SPARE
    return next((L for L in SIZES if L >= need), SIZES[-1])


def angles(L, bend, hook):
    """The direction of each link of one finger; ``hook`` 0: an even arc, towards 1: straight behind the back and only the ends bent."""
    half = L / 2
    flat = max(hook * (half - bend * TIGHT), 0.0)
    mid = half * np.array([1, 3, 5, 7]) / 8
    return np.maximum(mid - flat, 0) / max(half - flat, 1e-9) * bend


def closing(L, hook, gap=0.024):
    """The bend at which the two ends are ``gap`` apart in front."""
    lo, hi = 2.6, 3.6
    for _ in range(40):
        b = (lo + hi) / 2
        lo, hi = (b, hi) if L / 4 * np.cos(angles(L, b, hook)).sum() > gap else (lo, b)
    return lo


def turned(p, tilt):
    c, n = np.cos(tilt), np.sin(tilt)
    return p @ np.array([[1, 0, 0], [0, c, n], [0, -n, c]])            # about x: what is in front goes down


def chain(L, a):
    """Belt points (25, 2) and the way they look for the links' directions ``a``."""
    step = L / (NX - 1)
    p, n = np.zeros((13, 2)), np.zeros((13, 2))
    for k in range(1, 13):
        w = a[(k - 1) // 3]
        p[k] = p[k - 1] + step * np.array([np.cos(w), -np.sin(w)])
    for k in range(13):
        w = (a[max(k - 1, 0) // 3] + a[min(k, 11) // 3]) / 2 if k else 0.0
        n[k] = np.sin(w), np.cos(w)
    return np.r_[p[:0:-1] * [-1, 1], p], np.r_[n[:0:-1] * [-1, 1], n]


def solid(L, q, x=0.0):
    """Points and radii of everything that has to pass: belt, handles, links, prongs, boom, coupling."""
    (*a, tilt, y, z), half = q, WIDTH / 2
    line, look = chain(L, a)
    P, R = [np.array([[*q, w] for q, c in zip(line, ACROSS) for w in c])], [np.full(3 * len(line), -0.002)]
    for k in HANDLES:
        c, n = (line[k] + line[k + 1]) / 2, (look[k] + look[k + 1]) / 2
        g = np.array([[*(c + 0.045 * n), h] for h in np.linspace(-0.036, 0.036, 4)])
        P.append(np.vstack([g, g[[0, -1]] - np.r_[0.022 * n, 0]]))
        R.append(np.full(6, 0.0065))
    for side in (0, 1):
        for (i, j), c in zip(COLS, CLIP):
            i, j, c = (i, j, c) if side == 0 else (24 - i, 24 - j, 24 - c)
            a, b = line[i], line[j]
            n = np.array([-(b - a)[1], (b - a)[0]]) * (-1 if side == 0 else 1)
            n = n / np.linalg.norm(n)
            t = np.linspace(0, 1, 6)[:, None]
            P.append(np.c_[a + (b - a) * t + BEHIND * n, np.full(6, half + ABOVE)])
            R.append(np.full(6, BAR))
            f = a + (b - a) * (c - i) / (j - i) + BEHIND * n
            P.append(np.array([[*f, h] for h in np.linspace(-half, half, 5)]))
            R.append(np.full(5, PRONG))
    P.append(np.array([[-u, BEHIND, half + ABOVE + BOOM_UP] for u in np.linspace(0, REACH, 14)]))
    R.append(np.r_[np.full(13, BOOM), BELL])
    return turned(np.vstack(P), tilt) + [x, y, z], np.concatenate(R)


class Room:
    """How far points are from the person and from the chair."""

    def __init__(self, m, d, chair=('back', 'post0', 'post1', 'seat')):
        import shape                                                   # ../stand_up; person.py puts it on the path
        self.caps, self.bars, self.boxes = [], [], []
        for g in range(m.ngeom):
            n, t = m.geom(g).name, m.geom_type[g]
            c, R, size = d.geom_xpos[g].copy(), d.geom_xmat[g].reshape(3, 3).copy(), m.geom_size[g]
            if n in chair:
                (self.boxes if t == mujoco.mjtGeom.mjGEOM_BOX else self.bars).append((c, R, size.copy()) if t == mujoco.mjtGeom.mjGEOM_BOX else (c, R[:, 2], size[0], size[1]))
            elif n.startswith(PREFIX) and m.geom_contype[g] and 'sole' not in n:
                self.caps += [(c + R @ a, R @ u, r, h) for a, u, r, h in shape.tubes(m, g, 1 if 'foot' in n else 2)]

    def __call__(self, p):
        """(points): least distance to the person and to the chair, each at most 0.2 m."""
        out = []
        for bars in (self.caps, self.bars):
            a = np.full(p.shape[:-1], 0.2)
            for c, u, r, h in bars:
                v = p - c
                k = np.clip(v @ u, -h, h)
                a = np.minimum(a, np.linalg.norm(v - k[..., None] * u, axis=-1) - r)
            out.append(a)
        for c, R, size in self.boxes:
            q = np.abs((p - c) @ R) - size
            out[1] = np.minimum(out[1], np.linalg.norm(np.maximum(q, 0), axis=-1) + np.minimum(q.max(axis=-1), 0))
        return out


def way(L, room, back, lean, sway=0.004, far=0.9, tries=3, more=25, watch=False):
    """[(directions of the four links, tilt, back, height)] and the least room along it, m: a rough search, then smoothed and pushed away from what is near. Four places to a step; the last step
    closes the belt. ``back``: y and z of the waist's place in the middle of the back; ``lean``: how far the back leans; ``sway``: what the person may move, m."""
    need = 0.008 + sway
    ys, zs = back[0] + np.arange(0.012, 0.115, 0.018), back[1] + np.arange(-0.03, 0.16, 0.03)
    shut = {h: closing(L, h) for h in HOOKS}
    S = np.array([(h, t, y, z) for h in HOOKS for t in TILTS for y in ys for z in zs])
    C = np.zeros((len(BENDS), len(S)))

    def least(PP, RR):
        a, b = room(PP)
        return (np.minimum(a, b) - RR).min(axis=-1)
    for i, th in enumerate(BENDS):
        PP, RR = zip(*(solid(L, [*angles(L, shut[q[0]] if th is None else th, q[0]), *q[1:]]) for q in S))
        PP, RR = np.array(PP), np.array(RR)
        C[i] = least(PP, RR)
        if th == 0:                                                    # it comes in from the side: all the way has to be free
            n = len(TILTS) * len(ys) * len(zs)
            for dx in np.arange(-far, 0, 0.06):
                C[i] = np.minimum(C[i], np.tile(least(PP[:n] + [dx, 0, 0], RR[:n]), len(HOOKS)))
    pay = np.maximum(ROOM - C, 0) ** 2 * 1e4 + np.where(C < need, 1e3 * (need - C) + 20, 0)
    pay[-1] += 100 * np.abs(S[:, 3] - back[1]) + 40 * np.abs(S[:, 1] - lean)      # it ends at the waist and square to the back
    apart = np.abs(S[:, None, 2:] - S[None, :, 2:]).max(axis=2)
    turn, tip = np.abs(S[:, None, 0] - S[None, :, 0]), np.abs(S[:, None, 1] - S[None, :, 1])
    step = np.where((apart > 0.031) | (turn > 0.35) | (tip > 0.14), 1e6, apart * 20 + 3 * turn + 5 * tip)
    rough = []
    for _ in range(tries):
        best, came = pay[0].copy(), []
        for i in range(1, len(BENDS)):
            T = best[:, None] + step
            came.append(T.argmin(axis=0))
            best = T.min(axis=0) + pay[i]
        k = [int(best.argmin())]
        for b in came[::-1]:
            k.append(int(b[k[-1]]))
        k = k[::-1]
        P = np.array([(*angles(L, shut[S[j][0]] if th is None else th, S[j][0]), *S[j][1:]) for th, j in zip(BENDS, k)])
        c = check(L, room, P)
        rough.append((float(c.min()), P))
        if c.min() >= need:
            break
        for q in np.flatnonzero(c < need):
            for i in {q // 4, -(-q // 4)}:
                pay[i, k[i]] += 10 + 1e3 * (need - c[q])
    best_way, best_room = None, -1.0
    rough.sort(key=lambda x: -x[0])
    for n, sag in [(0, SAG)] + [(n, z) for z in (SAG, 0.045) for n in range(len(rough)) if (n, z) != (0, SAG)]:      # where there is little room it depends on where the search starts
        P, r = refine(L, room, rough[n][1], back, lean, need, more, watch, sag)
        if r > best_room:
            best_way, best_room = P, r
        if best_room >= need:
            break
    return best_way, best_room


def check(L, room, P, fine=4):
    f = PchipInterpolator(np.linspace(0, 1, len(P)), P)
    PP, RR = zip(*(solid(L, q) for q in f(np.linspace(0, 1, fine * (len(P) - 1) + 1))))
    a, b = room(np.array(PP))
    return (np.minimum(a, b) - np.array(RR)).min(axis=1)


SCALE = np.array([1, 1, 1, 1, 1, 0.25, 0.25])                          # rad and m made alike
EPS, SMOOTH, DAMP = 0.004, 0.3, 6.0
SHUT = 1e5
SAG = 0.02                                                             # it sinks about this much while the strap is pulled tight, m


def refine(L, room, P, back, lean, need, steps, watch, sag):
    """Newton steps on: too little room, squared, plus how much the way jerks."""
    n, q = len(P), 7
    want = need + 0.010
    D = np.zeros((n - 2, n))
    for i in range(n - 2):
        D[i, i:i + 3] = 1, -2, 1
    V = np.zeros((n - 1, n))
    for i in range(n - 1):
        V[i, i:i + 2] = -1, 1
    H0 = np.kron(SMOOTH * D.T @ D + 0.1 * SMOOTH * V.T @ V, np.eye(q)) + 1e-3 * np.eye(n * q)
    Y0 = P / SCALE
    # half way between two waypoints it has to be free too
    W = PchipInterpolator(np.linspace(0, 1, n), np.eye(n))(np.linspace(0, 1, 4 * n - 3))      # near enough
    X, best, best_room = Y0.copy(), W @ Y0 * SCALE, -1.0
    dim = np.r_[np.zeros(q), np.eye(q).ravel()].reshape(q + 1, q) * EPS

    def rooms(M):
        PP, RR = zip(*(solid(L, x * SCALE) for x in M))
        a, b = room(np.array(PP))
        return np.minimum(a, b) - np.array(RR)
    quarter = L / 4
    end = slice((n - 1) * q, (n - 1) * q + 4)
    pulls = (q * n - 3, lean, 20.0), (q * n - 1, (back[1] + sag) / SCALE[6], 100.0)       # it ends square to the back and at the waist, if it can
    free = np.setdiff1d(np.arange(n * q), np.arange(5))                # it starts straight and level

    def cost(X, C):
        x = X.ravel()
        return 0.5 * x @ H0 @ x + 2e3 * (np.maximum(want - np.sort(C, axis=1)[:, :12], 0) ** 2).sum() + 0.5 * sum(w * (x[k] - to) ** 2 for k, to, w in pulls) + 0.5 * SHUT * (quarter * np.cos(X[-1, :4]).sum() - 0.024) ** 2
    C, damp = rooms(W @ X), DAMP
    now = cost(X, C)
    for it in range(steps):
        Z, x = W @ X, X.ravel()
        near = np.flatnonzero(C.min(axis=1) < want)
        g, H = H0 @ x, H0.copy()
        for k, to, w in pulls:
            g[k] += w * (x[k] - to)
            H[k, k] += w
        r, J = quarter * np.cos(X[-1, :4]).sum() - 0.024, -quarter * np.sin(X[-1, :4])       # and closed
        g[end] += SHUT * r * J
        H[end, end] += SHUT * np.outer(J, J)
        if len(near):
            N = rooms((Z[near][:, None] + dim[None, 1:]).reshape(-1, q)).reshape(len(near), q, -1)
            for i, k in enumerate(near):
                pts = np.flatnonzero(C[k] < want)
                pts = pts[np.argsort(C[k][pts])[:12]]
                J, r, us = (N[i][:, pts] - C[k][pts]).T / EPS, want - C[k][pts], np.flatnonzero(np.abs(W[k]) > 1e-9)
                A, b = 4e3 * J.T @ J, 4e3 * J.T @ r
                for u in us:
                    g[u * q:u * q + q] -= W[k, u] * b
                    for v in us:
                        H[u * q:u * q + q, v * q:v * q + q] += W[k, u] * W[k, v] * A
        for _ in range(6):
            d = np.zeros(n * q)
            d[free] = -np.linalg.solve(H[np.ix_(free, free)] + damp * np.eye(len(free)), g[free])
            d = d * min(1.0, 0.25 / max(np.abs(d).max(), 1e-9))
            Y = X + d.reshape(n, q)
            Y[:, :4] = np.minimum(np.maximum.accumulate(np.maximum(Y[:, :4], 0), axis=1), 3.05)
            Y[:, 4] = np.clip(Y[:, 4], -0.3, 0.8)
            C2 = rooms(W @ Y)
            c2 = cost(Y, C2)
            if c2 < now:
                break
            damp *= 4
        else:
            break
        small, X, C, now, damp = now - c2 < 1e-3 * now, Y, C2, c2, max(damp / 3, 0.3)
        if watch:
            print(it, round(1000 * C.min(), 1), int(C.min(axis=1).argmin()), round(now, 3), damp)
        apart = abs(quarter * np.cos(X[-1, :4]).sum() - 0.024)
        if C.min() - 2 * apart > best_room:
            best, best_room = W @ X * SCALE, float(C.min() - 2 * apart)
        if best_room > need + 0.004 or small:
            break
    a = best[-1, :4]
    best[-1, :4] = a * (1 + (quarter * np.cos(a).sum() - 0.024) / (quarter * (np.sin(a) * a).sum()))
    return best, float(check(L, room, best, 2).min())
