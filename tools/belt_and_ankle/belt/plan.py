"""Finds the way round the person: for every bend of the belt the place behind the back and the height that keep hands, belt and handles furthest from
the person and the chair. It knows the shapes of both, as the script knows them; nothing is simulated here."""
import numpy as np
from scipy.interpolate import PchipInterpolator
from scipy.spatial import ConvexHull

from scene import surface

BENDS = tuple(np.linspace(0, 3.0, 26).round(3))
HOOKS, DIPS, TIGHT = (0.0, 0.33, 0.67, 1.0), (0.0, 0.035, 0.07), 0.11                         # how much of the bend is at the ends; the tightest bend, m
SOFT = -0.012                                                          # the belt is soft: it may come this much nearer than a hand or a handle
ROOM = 0.04                                                            # further away than this counts no more


class Room:
    """How far points are from the person and from the chair."""
    def __init__(self, s):
        m, d = s.m, s.d
        self.caps = [(d.geom_xpos[g].copy(), d.geom_xmat[g].reshape(3, 3)[:, 2].copy(), m.geom_size[g][0], m.geom_size[g][1] if m.geom_type[g] == 3 else 0.0) for g in s.limbs if g not in s.hulls]
        self.soft = []                                                 # convex parts of the person; like the chair's pieces only as far as ROOM
        for g in s.limbs:
            if g in s.hulls:
                v = surface(m, d, g)
                if v[:, 2].max() > 0.55:
                    n, c = s.hulls[int(g)]
                    self.soft.append((n.T.astype(np.float32), c.astype(np.float32), v.min(axis=0) - ROOM, v.max(axis=0) + ROOM))
        self.hulls = []
        for g in s.pieces:
            k = m.geom_dataid[g]
            if k < 0:
                continue
            v = m.mesh_vert[m.mesh_vertadr[k]:m.mesh_vertadr[k] + m.mesh_vertnum[k]] @ d.geom_xmat[g].reshape(3, 3).T + d.geom_xpos[g]
            if v[:, 2].max() < 0.55:
                continue
            e = np.unique(ConvexHull(v).equations.round(4), axis=0).astype(np.float32)
            self.hulls.append((e[:, :3].T, e[:, 3], v.min(axis=0) - ROOM, v.max(axis=0) + ROOM))

    def __call__(self, p):
        """(points): least distance to the person and to the chair, each at most 0.2 m."""
        a = np.full(p.shape[:-1], 0.2)
        for c, u, r, h in self.caps:
            v = p - c
            k = np.clip(v @ u, -h, h)
            a = np.minimum(a, np.linalg.norm(v - k[..., None] * u, axis=-1) - r)
        q, a = np.asarray(p, np.float32).reshape(-1, 3), a.reshape(-1)
        for n, c, lo, hi in self.soft:
            near = np.flatnonzero(((q > lo) & (q < hi)).all(axis=1))
            if len(near):
                a[near] = np.minimum(a[near], (q[near] @ n + c).max(axis=1))
        b = np.full(len(q), 0.2, np.float32)
        for n, c, lo, hi in self.hulls:                                # further than ROOM from a piece does not matter
            near = np.flatnonzero(((q > lo) & (q < hi)).all(axis=1))
            if len(near):
                b[near] = np.minimum(b[near], (q[near] @ n + c).max(axis=1))
        return a.reshape(p.shape[:-1]), b.reshape(p.shape[:-1])


def solid(s, line, look, z):
    """All that has to pass: (points, their radius) for a belt with this middle line."""
    n3 = np.c_[look, np.zeros(len(look))]
    z = np.broadcast_to(z, len(line))
    v = np.array([[*q, h - w] for q, h, c in zip(line, z, s.across) for w in c])
    hands = v[s.held] + 0.015 * np.repeat(n3[list(s.stations)], 2, axis=0)
    held = v.reshape(len(line), -1, 3)[list(s.stations)]                            # between two hands the belt can also hang straight across
    P, R = [v, hands, ((held[1:] + held[:-1]) / 2).reshape(-1, 3)], [np.full(len(v), -0.002), np.full(len(hands), 0.009), np.full(3 * len(held) - 3, SOFT)]
    for k in s.handle_rows:
        c, n = (line[k] + line[k + 1]) / 2, n3[k] + n3[k + 1]
        n = n / np.linalg.norm(n)
        g = np.array([[*c, (z[k] + z[k + 1]) / 2 + h] for h in np.linspace(-0.036, 0.036, 4)]) + 0.045 * n
        P.append(np.vstack([g, g[[0, -1]] - 0.022 * n]))
        R.append(np.full(6, 0.0065))
    return np.vstack(P), np.concatenate(R)


def curve(s, bend, hook, dip, back, z):
    """The belt's middle line, which way it looks and its height: its ends look ``bend`` (rad) round; ``hook`` 0: an even arc, towards 1: straight behind the back
    and only the ends bent; the ends hang ``dip`` m lower than the back."""
    from scene import NX
    half, u = s.belt['length'] / 2, np.linspace(0, s.belt['length'] / 2, 12 * (NX // 2) + 1)
    flat = max(hook * (half - bend * TIGHT), 0.0)
    a = np.maximum(u - flat, 0) / max(half - flat, 1e-9) * bend
    mid, du = (a[1:] + a[:-1]) / 2, u[1]
    c = np.clip((u / half - 0.3) / 0.6, 0, 1)
    low = -dip * c * c * (3 - 2 * c)
    level = np.sqrt(np.maximum(du ** 2 - np.diff(low) ** 2, 0))        # what goes down does not go round
    x, y = np.r_[0, np.cumsum(np.cos(mid) * level)][::12], np.r_[0, -np.cumsum(np.sin(mid) * level)][::12]
    a, low = a[::12], low[::12]
    return np.c_[np.r_[-x[:0:-1], x], back + np.r_[y[:0:-1], y]], np.c_[np.r_[-np.sin(a[:0:-1]), np.sin(a)], np.r_[np.cos(a[:0:-1]), np.cos(a)]], z + np.r_[low[:0:-1], low]


def way(s, tries=12):
    """[(bend, hook, dip, back, height)], and the least room along it, m. The person's sway is kept free as well."""
    from scene import NX
    room, need = Room(s), 0.008 + s.who['sway']
    ys, zs = s.back_y + np.arange(0.012, 0.115, 0.018), s.waist_z + np.arange(-0.03, 0.16, 0.03)
    S = np.array([(h, dip, y, z) for h in HOOKS for dip in DIPS for y in ys for z in zs])
    C = np.zeros((len(BENDS), len(S)))

    def least(PP, RR):
        a, b = room(PP)
        return (np.minimum(a, b) - RR).min(axis=-1)
    for i, th in enumerate(BENDS):
        PP, RR = zip(*(solid(s, *curve(s, th, *q)) for q in S))
        PP, RR = np.array(PP), np.array(RR)
        C[i] = least(PP, RR)
        if th == 0:                                                    # it comes in from the side: all the way has to be free
            n = len(DIPS) * len(ys) * len(zs)
            for dx in np.arange(-0.9, 0, 0.06):
                C[i] = np.minimum(C[i], np.tile(least(PP[:n] + [dx, 0, 0], RR[:n]), len(HOOKS)))
        if i == len(BENDS) - 1:                                        # and on to the closed belt
            line, look = s.closed_line()
            Q, _ = solid(s, line, look, s.waist_z)
            for u in (0.25, 0.5, 0.75, 1.0):
                C[i] = np.minimum(C[i], least(PP + (Q - PP) * u, RR))
    pay = np.maximum(ROOM - C, 0) ** 2 * 1e4 + np.where(C < need, 1e3 * (need - C) + 20, 0)
    far = np.abs(S[:, None, 2:] - S[None, :, 2:]).max(axis=2)
    sink = np.abs(S[:, None, 1] - S[None, :, 1])
    turn = np.abs(S[:, None, 0] - S[None, :, 0])                       # not more than one of HOOKS at a time
    step = np.where((far > 0.031) | (turn > 0.35) | (sink > 0.036), 1e6, far * 20 + 3 * turn + 20 * sink)
    best_way, best_room = None, -1.0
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
        P = np.array([(th, *S[j]) for th, j in zip(BENDS, k)])
        f, U = PchipInterpolator(np.linspace(0, 1, len(P)), P), np.linspace(0, 1, 4 * len(P) - 3)      # look in between too
        PP, RR = zip(*(solid(s, *curve(s, *q)) for q in f(U)))
        c = least(np.array(PP), np.array(RR))
        c[0], c[-1] = min(c[0], C[0, k[0]]), min(c[-1], C[-1, k[-1]])
        if c.min() > best_room:
            best_way, best_room = P, float(c.min())
        if best_room >= need:
            break
        for q in np.flatnonzero(c < need):                             # too near there: another way round next time
            for i in {q // 4, -(-q // 4)}:
                pay[i, k[i]] += 10 + 1e3 * (need - c[q])
    return best_way, best_room
