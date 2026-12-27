"""A gown cut like a real one from measured cotton (hub card #425): a front, two back halves, two sleeves, with the threads along the squares of the mesh.

The gown of card #359 is the original Assistive Gym's, with triangles in all directions. The elastic sheet of card #408 needs squares along the threads: across them a coarse mesh
locks. So this gown is sewn from flat pieces. Lying flat, front down, both sleeves to the side, it is its own pattern and carries no tension; that is how the model is made.

    python -m tools.cotton_gown.pattern          # sizes and weight

Frame, lying flat and held up by the shoulders: +x the wearer's left, +z up, all in the plane y = 0; the wearer would look to -y. Points around each armhole count from the
shoulder (0) down the back (1 to 11) to the armpit (12) and up the front, as on the hoop of card #420.
"""
import numpy as np

AROUND, RINGS = 24, 9                                             # the sleeve of card #408: points around, rings along
LENGTH, BASE, CUFF = 0.22, 0.11, 0.075                            # m: its length and the radius at both ends when it stands open
SEAM = 0.10                                                       # m: shoulder seam, from the armhole to the neck
CORNER = 0.18                                                     # m: from the armhole along the upper edge of the back to its corner, where the ties are
HALF = 0.31                                                       # m: half the width of the front
BACK = 0.30                                                       # m: width of each half of the back from the armpit down
LONG = 0.90                                                       # m: shoulder to hem
LOWER = 9                                                         # rows of points from the armpit to the hem
SCOOP = 4                                                         # squares that the front is lower at the neck
SIDES = ('left', 'right')


def make(wide=1.0, front=None, cuff=None, scoop=SCOOP, back=None):
    """Points (flat), triangles, for each triangle the places of its corners along the threads, and which points are what. ``wide``: armholes, sleeves and body this many times as wide; ``front``: the front's width by itself (card #405);
    ``cuff``: the cuff's radius (m) by itself, ``scoop``: how many squares the front is lower at the neck (card #442); ``back``: the back halves' width by itself (card #457)."""
    base, cuff, half_front = wide * BASE, cuff or wide * CUFF, HALF * (front or wide)
    depth, half = np.pi * base, AROUND // 2                       # an armhole lying flat is half its round deep
    z = np.concatenate([-np.linspace(0, depth, half + 1), -depth - np.linspace(0, LONG - depth, LOWER)[1:]])
    front = np.concatenate([np.linspace(0, SEAM, 5), [SEAM + 0.5 * (half_front - SEAM), half_front]])      # from the armhole to the middle
    V, T, UV, at = [], [], [], {}

    def point(key, p):
        if key not in at:
            at[key] = len(V)
            V.append(p)
        return at[key]

    def square(q, uv, odd):                                       # its four corners in turn; the direction of the diagonal changes from square to square
        for t in ((0, 1, 2), (0, 2, 3)) if odd else ((0, 1, 3), (1, 2, 3)):
            T.append([q[k] for k in t])
            UV.append([uv[k] for k in t])

    def edge(side, i, piece):
        """The point ``i`` rows down the side of a piece: at the armhole one of the sleeve's, below it the side seam."""
        s = 1 if side == 'left' else -1
        if i <= half:
            j = i if piece == 'back' else (AROUND - i) % AROUND
            return point((side, 'sleeve', 0, j), (s * half_front, 0, z[i]))
        return point((side, 'seam', i), (s * half_front, 0, z[i]))

    for side in SIDES:
        s = 1 if side == 'left' else -1
        for r in range(RINGS):                                    # the sleeve: a flat tube, its two layers sewn along the upper and the lower line
            x, d = r / (RINGS - 1) * LENGTH, np.pi * (base + (cuff - base) * r / (RINGS - 1))
            for j in range(AROUND):
                down = min(j, AROUND - j) / half
                point((side, 'sleeve', r, j), (s * (half_front + x), 0, -0.5 * (depth - d) - down * d))
        width = np.pi * (base + cuff)
        for r in range(RINGS - 1):
            for j in range(AROUND):
                k = [(r, j), (r, j + 1), (r + 1, j + 1), (r + 1, j)]
                square([at[side, 'sleeve', a, b % AROUND] for a, b in k], [(b / AROUND * width, a / (RINGS - 1) * LENGTH) for a, b in k], (r + j) % 2)
        rows = len(z)

        def rear(i, c, side=side, s=s):                           # the back half: it widens from the corner down to the armpit
            if c == 0:
                return edge(side, i, 'back')
            inner = CORNER + ((back or wide) * BACK - CORNER) * min(1.0, i / half)
            x = front[c] if c <= 4 else SEAM + (c - 4) / 2 * (inner - SEAM)
            if i == 0 and c <= 4:
                return point((side, 'shoulder', c), (s * (half_front - x), 0, 0.0))
            return point((side, 'back', i, c), (s * (half_front - x), 0, z[i]))

        def fore(i, c, side=side, s=s):
            if c == 0:
                return edge(side, i, 'front')
            if i == 0 and c <= 4:
                return point((side, 'shoulder', c), (s * (half_front - front[c]), 0, 0.0))
            key = ('front', i) if c == len(front) - 1 else (side, 'front', i, c)      # the middle belongs to both sides
            return point(key, (s * (half_front - front[c]), 0, z[i]))
        for i in range(rows - 1):
            for c in range(6):
                k = [(i, c), (i, c + 1), (i + 1, c + 1), (i + 1, c)]
                q = [rear(*a) for a in k]
                square(q, [(V[p][0], V[p][2]) for p in q], (i + c) % 2)
            for c in range(len(front) - 1):
                if i < scoop and c >= 4:
                    continue
                k = [(i, c), (i, c + 1), (i + 1, c + 1), (i + 1, c)]
                q = [fore(*a) for a in k]
                square(q, [(V[p][0], V[p][2]) for p in q], (i + c) % 2)
    T, UV = same_side_out(T, UV)
    V, T, UV = np.array(V, float), np.array(T), np.array(UV, float)
    out = dict(vertices=V, elements=T, uv=UV, what=[' '.join(str(x) for x in k) for k in at])
    for side in SIDES:
        ring = lambda r: np.array([(at[side, 'sleeve', r, j],) * 2 + (0.0,) for j in range(AROUND)])      # noqa: E731, B023
        out['armhole_' + side], out['ring_' + side] = ring(0), ring((RINGS - 1) // 2)
        out['sleeve_' + side] = np.array([[at[side, 'sleeve', r, j] for j in range(AROUND)] for r in range(RINGS)])
        out['cuff_' + side] = np.array([at[side, 'sleeve', RINGS - 1, j] for j in range(AROUND)])
        out['top_' + side] = np.array([at[side, 'sleeve', 0, 0]] + [at[side, 'shoulder', c] for c in range(1, 5)] + [at[side, 'back', 0, c] for c in (5, 6)])      # shoulder seam and on to the corner
        out['neck_' + side] = np.array(at[side, 'shoulder', 4])
    return out


def same_side_out(T, UV):
    """Turns triangles so that neighbours go round the same way: the pictures need to know the cloth's outside."""
    of, todo, done = {}, [0], {0}
    for n, t in enumerate(T):
        for k in range(3):
            of.setdefault(frozenset((t[k], t[(k + 1) % 3])), []).append(n)
    while todo:
        n = todo.pop()
        ways = {(T[n][k], T[n][(k + 1) % 3]) for k in range(3)}
        for e in list(ways):
            for o in of[frozenset(e)]:
                if o not in done:
                    if any((T[o][k], T[o][(k + 1) % 3]) in ways for k in range(3)):
                        T[o], UV[o] = T[o][::-1], UV[o][::-1]
                    done.add(o)
                    todo.append(o)
    assert len(done) == len(T)
    return T, UV


def areas(g):
    t = g['vertices'][g['elements']]
    return 0.5 * np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1)


if __name__ == '__main__':
    for w in (1.0, 1.2):
        g = make(w)
        a = areas(g)
        used = np.unique(g['elements'])
        print('wide %.1f: %d points (%d used), %d triangles, smallest %.1f mm2, %.2f m2, %.0f g of cotton at 175 g/m2' % (w, len(g['vertices']), len(used), len(a), 1e6 * a.min(), a.sum(), 175 * a.sum()))
