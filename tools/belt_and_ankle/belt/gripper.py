"""The wrap gripper: eight straight links in a chain, like two long fingers that start behind the back and bend round the waist. The belt is clipped to all of them.
A boom goes from the middle joint to the side, where the robot holds it. Here are its shape and the search for its way round the person."""
import math
import os

import numpy as np
from scipy.interpolate import PchipInterpolator

from plan import ROOM, SOFT, TIGHT, Room

COLS = ((12, 9), (9, 6), (6, 3), (3, 0))                               # belt points spanned by each link of the right finger (the left one is its mirror image)
CLIP = (10.4, 7.4, 3.5, 0.5)                                           # where on the link its clip goes down to the belt's lower edge, clear of the handles
BAR, PRONG, BOOM = 0.008, 0.004, 0.012                                 # radii, m
ABOVE, BEHIND, BOOM_UP, REACH = 0.012, 0.012, 0.028, float(os.environ.get('BELT_BOOM', 0.62))              # links run this far above the belt's edge and behind it; the boom above them; its length
BENDS = (*np.linspace(0, 2.95, 27).round(3), None)                     # None: closed
HOOKS, TILTS = (0.0, 0.33, 0.67, 1.0), (0.0, 0.13, 0.26)


def angles(s, bend, hook):
    """The direction of each link of one finger (0: straight to the side, pi/2: forwards)."""
    half = s.belt['length'] / 2
    flat = max(hook * (half - bend * TIGHT), 0.0)
    mid = half * np.array([1, 3, 5, 7]) / 8
    return np.maximum(mid - flat, 0) / max(half - flat, 1e-9) * bend


def closing(s, hook, gap=0.024):
    """The bend at which the two ends are ``gap`` apart in front."""
    lo, hi = 2.6, 3.6
    for _ in range(40):
        b = (lo + hi) / 2
        lo, hi = (b, hi) if s.belt['length'] / 4 * np.cos(angles(s, b, hook)).sum() > gap else (lo, b)
    return lo


def turned(p, tilt):
    c, n = np.cos(tilt), np.sin(tilt)
    return p @ np.array([[1, 0, 0], [0, c, n], [0, -n, c]])            # about x: what is in front goes down


def chain(s, a):
    """Belt points (25, 2) and the way they look for the links' directions ``a``, in the gripper's own frame: the middle joint at 0, x to the left finger, y to the back."""
    from scene import NX
    step = s.belt['length'] / (NX - 1)
    p, n = np.zeros((13, 2)), np.zeros((13, 2))
    for k in range(1, 13):
        w = a[(k - 1) // 3]
        p[k] = p[k - 1] + step * np.array([np.cos(w), -np.sin(w)])
    for k in range(13):
        w = (a[max(k - 1, 0) // 3] + a[min(k, 11) // 3]) / 2 if k else 0.0
        n[k] = np.sin(w), np.cos(w)
    return np.r_[p[:0:-1] * [-1, 1], p], np.r_[n[:0:-1] * [-1, 1], n]


BARS, ALONG = np.linspace(-0.036, 0.036, 4), np.linspace(0, 1, 6)[:, None]
BOOM_LINE = np.array([[-u, BEHIND] for u in np.linspace(0, REACH, 14)])
OF_THE_CLIPS = [(i, j, c, 0) if side == 0 else (24 - i, 24 - j, 24 - c, 1) for side in (0, 1) for (i, j), c in zip(COLS, CLIP)]


def solid(s, q, x=0.0):
    """Points and radii of everything that has to pass: belt, handles, links, clips, boom."""
    (*a, tilt, y, z), half = q, s.belt['width'] / 2
    line, look = chain(s, a)
    if getattr(s, 'fixed_for', None) != (s.belt['length'], s.belt['width']):      # what is the same for every place: heights and radii
        s.fixed_for, n = (s.belt['length'], s.belt['width']), len(line)
        s.wide = np.array([w for c in s.across for w in c])
        s.clip_heights = np.linspace(-half, half, 5)
        s.radii = np.concatenate([np.full(3 * n, -0.002)] + [np.full(6, 0.0065)] * len(s.handle_rows) + [np.r_[np.full(6, BAR), np.full(5, PRONG)]] * len(OF_THE_CLIPS) + [np.full(14, BOOM)])
    P = np.empty((len(s.radii), 3))
    k = 3 * len(line)
    P[:k, :2], P[:k, 2] = np.repeat(line, 3, axis=0), s.wide
    for h in s.handle_rows:
        c, n = (line[h] + line[h + 1]) / 2, (look[h] + look[h + 1]) / 2
        P[k:k + 4, :2], P[k:k + 4, 2] = c + 0.045 * n, BARS
        P[k + 4], P[k + 5] = P[k], P[k + 3]
        P[k + 4:k + 6, :2] -= 0.022 * n
        k += 6
    for i, j, c, side in OF_THE_CLIPS:
        a, b = line[i], line[j]
        d = b - a
        n = np.array([-d[1], d[0]]) * (-1 if side == 0 else 1)
        n = n / math.sqrt(n[0] * n[0] + n[1] * n[1])
        P[k:k + 6, :2], P[k:k + 6, 2] = a + d * ALONG + BEHIND * n, half + ABOVE
        P[k + 6:k + 11, :2], P[k + 6:k + 11, 2] = a + d * (c - i) / (j - i) + BEHIND * n, s.clip_heights
        k += 11
    P[k:, :2], P[k:, 2] = BOOM_LINE, half + ABOVE + BOOM_UP
    return turned(P, tilt) + [x, y, z], s.radii


def way(s, tries=3, more=25, watch=False):
    """[(directions of the four links, tilt, back, height)] and the least room along it, m: a rough search, then smoothed and pushed away from what is near. Four places to a step; the last step closes the belt."""
    room, need = Room(s), 0.008 + s.who['sway']
    ys, zs = s.back_y + np.arange(0.012, 0.115, 0.018), s.waist_z + np.arange(-0.03, 0.16, 0.03)
    shut = {h: closing(s, h) for h in HOOKS}
    S = np.array([(h, t, y, z) for h in HOOKS for t in TILTS for y in ys for z in zs])
    C = np.zeros((len(BENDS), len(S)))

    def least(PP, RR):
        a, b = room(PP)
        return (np.minimum(a, b) - RR).min(axis=-1)
    for i, th in enumerate(BENDS):
        PP, RR = zip(*(solid(s, [*angles(s, shut[q[0]] if th is None else th, q[0]), *q[1:]]) for q in S))
        PP, RR = np.array(PP), np.array(RR)
        C[i] = least(PP, RR)
        if th == 0:
            n = len(TILTS) * len(ys) * len(zs)
            for dx in np.arange(-0.9, 0, 0.06):
                C[i] = np.minimum(C[i], np.tile(least(PP[:n] + [dx, 0, 0], RR[:n]), len(HOOKS)))
    pay = np.maximum(ROOM - C, 0) ** 2 * 1e4 + np.where(C < need, 1e3 * (need - C) + 20, 0)
    pay[-1] += 100 * np.abs(S[:, 3] - s.waist_z) + 40 * S[:, 1]        # it ends at the waist and level
    far = np.abs(S[:, None, 2:] - S[None, :, 2:]).max(axis=2)
    turn, tip = np.abs(S[:, None, 0] - S[None, :, 0]), np.abs(S[:, None, 1] - S[None, :, 1])
    step = np.where((far > 0.031) | (turn > 0.35) | (tip > 0.14), 1e6, far * 20 + 3 * turn + 5 * tip)
    rough = []
    for _ in range(tries):
        best, back = pay[0].copy(), []
        for i in range(1, len(BENDS)):
            T = best[:, None] + step
            back.append(T.argmin(axis=0))
            best = T.min(axis=0) + pay[i]
        k = [int(best.argmin())]
        for b in back[::-1]:
            k.append(int(b[k[-1]]))
        k = k[::-1]
        P = np.array([(*angles(s, shut[S[j][0]] if th is None else th, S[j][0]), *S[j][1:]) for th, j in zip(BENDS, k)])
        c = check(s, room, P)
        rough.append((float(c.min()), P))
        if c.min() >= need:
            break
        for q in np.flatnonzero(c < need):
            for i in {q // 4, -(-q // 4)}:
                pay[i, k[i]] += 10 + 1e3 * (need - c[q])
    best_way, best_room = None, -1.0
    rough.sort(key=lambda x: -x[0])
    for n, sag in [(0, SAG)] + [(n, z) for z in (SAG, 0.045) for n in range(len(rough)) if (n, z) != (0, SAG)]:      # where there is little room it depends on where the search starts
        P, r = refine(s, room, rough[n][1], need, more, watch, sag)
        if r > best_room:
            best_way, best_room = P, r
        if best_room >= need:
            break
    return best_way, best_room


def check(s, room, P, fine=4):
    f = PchipInterpolator(np.linspace(0, 1, len(P)), P)
    PP, RR = zip(*(solid(s, q) for q in f(np.linspace(0, 1, fine * (len(P) - 1) + 1))))
    a, b = room(np.array(PP))
    return (np.minimum(a, b) - np.array(RR)).min(axis=1)


SCALE = np.array([1, 1, 1, 1, 1, 0.25, 0.25])                          # rad and m made alike
EPS, SMOOTH, DAMP = 0.004, 0.3, 6.0
SHUT = 1e5
SAG = 0.02                                                             # it sinks about this much while the strap is pulled tight, m


def refine(s, room, P, need, steps, watch, sag):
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
        PP, RR = zip(*(solid(s, x * SCALE) for x in M))
        a, b = room(np.array(PP))
        return np.minimum(a, b) - np.array(RR)
    quarter = s.belt['length'] / 4
    end = slice((n - 1) * q, (n - 1) * q + 4)
    pulls = (q * n - 3, 0.0, 3.0), (q * n - 1, (s.waist_z + sag) / SCALE[6], 100.0)       # it ends level and at the waist, if it can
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
    return best, float(check(s, room, best, 2).min())
