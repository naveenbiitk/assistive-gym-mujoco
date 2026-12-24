"""Shoulder, elbow and wrist from the points a depth camera measures on a person's arm (card 394).

The arm is an average person's: two round bars and a ball for the hand, one number says how much larger or smaller this person is. It is laid into the points so that
their distances from its surface are smallest (Gauss-Newton with a robust weight). Where nothing is seen, the lengths of the bones and the last picture say where a joint is.
"""
import numpy as np

UPPER, FORE = 0.272, 0.276                                               # m: average person, shoulder to elbow, elbow to wrist
R_UPPER, R_FORE, R_HAND = 0.0395, 0.030, 0.0395
SEAT = np.array([[0.169, 0.03, 1.01], [0.36, 0.03, 0.82], [0.37, -0.245, 0.82]])      # where these are on an average person in this wheelchair, the arm half raised
USUAL = np.array([0.03, 0.08, 0.10])                                     # m: how far from there shoulder, elbow, wrist of a person may be, roughly
def _starts():
    """Arms of a seated person to begin the search with: upper arm 25 to 75 degrees out from hanging down, forearm to the front, up to 30 degrees up, down, in or out."""
    out = []
    for a in np.radians((25, 40, 55, 70)):
        for b in np.radians((-25, 0, 25)):
            for c in np.radians((-25, 0, 25)):
                E = SEAT[0] + UPPER * np.array([np.sin(a), 0, -np.cos(a)])
                out.append(np.r_[SEAT[0], E, E + FORE * np.array([np.sin(b) * np.cos(c), -np.cos(b) * np.cos(c), np.sin(c)])])
    return out


TRUNK = ((np.array([-0.265, 0.0, 0.0]), np.array([-0.074, 0.0, 0.0]), 0.099), (np.array([-0.19, 0.0, -0.137]), np.array([-0.155, 0.0, -0.137]), 0.127))      # shoulder girdle and chest of the average person, from the left shoulder: two bars that say where the shoulder is
THIGH = np.array([0.09, 0.03, 0.57]), np.array([0.09, -0.38, 0.57]), 0.08, 0.02      # the left leg on the seat: its points are not an arm's
POINT, SHARE = 0.004, 0.02                                               # m, and which share of the points counts as independent
BONE, SIZE = 0.008, 0.07                                                 # m: how far a bone is from what the size says; the spread of sizes
JUMP = np.array([0.02, 0.04, 0.05])                                      # m: the same when it looks everywhere again
STEP = np.array([0.004, 0.010, 0.012])                                    # m: how far shoulder, elbow, wrist may have moved since the last picture


def _bar(P, a, b):
    """Nearest place on the line a-b for each point: (share of the way, direction from there, distance)."""
    ab = b - a
    t = np.clip((P - a) @ ab / (ab @ ab), 0, 1)
    v = P - a - t[:, None] * ab
    d = np.linalg.norm(v, axis=1)
    return t, v / np.maximum(d, 1e-9)[:, None], d


class Arm:
    def __init__(self):
        self.x, self.bad = None, 0                                    # shoulder, elbow, wrist, log of the size
        self.seen = dict(upper=0, elbow=0, fore=0, hand=0)

    def parts(self, P, x):
        """For each point the nearest part of the arm: distance from its surface and the derivative of that by x; part 3 is the trunk."""
        S, E, W, k = x[:3], x[3:6], x[6:9], np.exp(x[9])
        t1, n1, d1 = _bar(P, S, E)
        t2, n2, d2 = _bar(P, E, E + 0.88 * (W - E))
        g = R_HAND / FORE
        c = W + g * (W - E)
        v = P - c
        d3 = np.linalg.norm(v, axis=1)
        n3 = v / np.maximum(d3, 1e-9)[:, None]
        R = np.array([R_UPPER, R_FORE, R_HAND]) * k
        D = np.stack([d1 - R[0], d2 - R[1], d3 - R[2]])
        who = np.argmin(np.abs(D), axis=0)
        r = D[who, np.arange(len(P))]
        J = np.zeros((len(P), 10))
        i = who == 0
        J[i, :3], J[i, 3:6] = -n1[i] * (1 - t1[i])[:, None], -n1[i] * t1[i][:, None]
        i = who == 1
        J[i, 3:6], J[i, 6:9] = -n2[i] * (1 - 0.88 * t2[i])[:, None], -n2[i] * (0.88 * t2[i])[:, None]
        i = who == 2
        J[i, 3:6], J[i, 6:9] = n3[i] * g, -n3[i] * (1 + g)
        J[:, 9] = -R[who]
        B = [_bar(P, S + a * k, S + b * k) for a, b, _ in TRUNK]
        q = np.stack([d - R_ * k for (_, _, d), (_, _, R_) in zip(B, TRUNK)])
        h = np.argmin(np.abs(q), axis=0)
        n, q = np.where((h == 0)[:, None], B[0][1], B[1][1]), q[h, np.arange(len(P))]
        trunk = np.abs(q) < np.abs(r)
        r[trunk], J[trunk], who[trunk] = q[trunk], 0.0, 3
        J[trunk, :3], J[trunk, 9] = -n[trunk], -np.array([0.099, 0.127])[h[trunk]]
        return r, J, who, (t1, t2)

    def fit(self, P, cloth, x, before, gates, step=STEP):
        """``before``: the last picture's x, or None for the first."""
        for gate in gates:
            r, J, who, t = self.parts(P, x)
            w = np.clip(1 - (r / gate) ** 2, 0, None) ** 2 * np.where(who == 3, 0.25, 1.0) * SHARE / POINT ** 2
            H, b = (J * w[:, None]).T @ J, -(J * w[:, None]).T @ r

            def add(j, e, s):
                nonlocal H, b
                H, b = H + np.outer(j, j) / s ** 2, b - j * e / s ** 2
            if len(cloth):                                               # the arm does not stick out through the sleeve
                q, K, part, _ = self.parts(cloth, x)
                v = (q < 0.0) & (q > -0.03) & (part < 3)
                H, b = H + 0.3 * SHARE / POINT ** 2 * K[v].T @ K[v], b - 0.3 * SHARE / POINT ** 2 * K[v].T @ q[v]
            for i, L in ((0, UPPER), (3, FORE)):
                v = x[i + 3:i + 6] - x[i:i + 3]
                n = np.linalg.norm(v)
                j = np.zeros(10)
                j[i:i + 3], j[i + 3:i + 6], j[9] = -v / n, v / n, -L * np.exp(x[9])
                add(j, n - L * np.exp(x[9]), BONE)
            add(np.eye(10)[9], x[9], SIZE)
            if before is None:
                for i in range(9):
                    add(np.eye(10)[i], x[i] - SEAT.ravel()[i], USUAL[i // 3])
            else:
                for i in range(9):
                    add(np.eye(10)[i], x[i] - before[i], step[i // 3])
                add(np.eye(10)[9], x[9] - before[9], 0.003)
            x = x + np.clip(np.linalg.solve(H, b), -0.05, 0.05)
        r, J, who, t = self.parts(P, x)
        near = (np.abs(r) < 0.012) & (who < 3)
        return x, near, who, t

    def agrees(self, eye, x):
        """How well the arm x agrees with the picture: places on its near side where a surface is measured, less twice those the camera looks through; and the share of the latter."""
        S, E, W, k = x[:3], x[3:6], x[6:9], np.exp(x[9])
        c = W + R_HAND / FORE * (W - E)
        Q, R = [S + t * (E - S) for t in np.linspace(0.1, 1, 10)], [R_UPPER * k] * 10
        Q, R = Q + [E + t * (W - E) for t in np.linspace(0.1, 0.9, 9)] + [c] * 4, np.array(R + [R_FORE * k] * 9 + [R_HAND * k] * 4)
        Q, on = np.array(Q), np.r_[E - S, W - E].reshape(2, 3)
        n = eye.at[0] - Q
        n /= np.linalg.norm(n, axis=1)[:, None]
        for i, a in ((slice(0, 10), on[0]), (slice(10, 19), on[1])):    # square to the bone
            a = a / np.linalg.norm(a)
            n[i] -= (n[i] @ a)[:, None] * a
        n /= np.linalg.norm(n, axis=1)[:, None]
        tip = (W - E) / np.linalg.norm(W - E)
        for i, side in ((20, tip), (21, np.cross(n[19], tip)), (22, -np.cross(n[19], tip))):
            n[i] = (n[i] + side) / np.linalg.norm(n[i] + side)
        s = eye.there(Q + R[:, None] * n)
        yes, no = (s > 0).sum(), (s < 0).sum()
        return yes - 2.0 * no, no / max(yes + no, 1)

    def look(self, P, cloth, eye):
        """One picture's points: (person, cloth). Returns shoulder, elbow, wrist."""
        S = SEAT if self.x is None else self.x[:9].reshape(3, 3)
        box = ((P > S.min(0) - 0.2) & (P < S.max(0) + 0.2)).all(1)
        P = P[box]
        P = P[_bar(P, *THIGH[:2])[2] > THIGH[2] + THIGH[3]]
        thin = len(P) // 4000 + 1
        P = P[::thin]
        cloth = cloth[::max(1, len(cloth) // 800)]
        def worth(f):
            a, no = self.agrees(eye, f[0])
            far = (f[0][:9] - SEAT.ravel()) / np.repeat(USUAL, 3) if self.x is None else (f[0][:9] - self.x[:9]) / np.repeat(JUMP, 3)
            return f[1].sum() * thin + 15.0 * a - 25.0 * (far @ far), no
        best = None
        if self.x is not None:
            best = self.fit(P, cloth, self.x, self.x, (0.03, 0.025, 0.02, 0.02))
            top, no = worth(best)
            for slide in (-0.05, 0.05):                                  # the hand's ball laid into the forearm, or the other way round: try the wrist further in and out
                x = best[0].copy()
                x[6:9] += slide * (x[6:9] - x[3:6]) / np.linalg.norm(x[6:9] - x[3:6])
                f = self.fit(P, cloth, x, self.x, (0.03, 0.025, 0.02, 0.02), JUMP)
                a, n = worth(f)
                if a > top + 40:
                    best, top, no = f, a, n
            self.bad = self.bad + 1 if no > 0.25 else 0
        if best is None or self.bad >= 3:                                 # the first picture, or the arm is not where it was thought: look everywhere
            self.bad, top = 0, -1e9 if best is None else top + 40
            first = [self.fit(P[::4], cloth[:0], np.r_[s, 0.0], None, (0.08, 0.06, 0.04)) for s in _starts()]
            order = np.argsort([-self.agrees(eye, f[0])[0] * 15 - f[1].sum() * 4 * thin for f in first])
            for i in order[:8]:
                f = self.fit(P, cloth, first[i][0], None, (0.05, 0.04, 0.03, 0.025, 0.02, 0.02, 0.02))
                a = worth(f)[0]
                if a > top:
                    best, top = f, a
        self.x, near, who, t = best
        self.seen = dict(upper=int((near & (who == 0)).sum()), fore=int((near & (who == 1)).sum()), hand=int((near & (who == 2)).sum()),
                         elbow=int((near & (((who == 0) & (t[0] > 0.8)) | ((who == 1) & (t[1] < 0.2)))).sum()))
        return self.x[:9].reshape(3, 3).copy()
