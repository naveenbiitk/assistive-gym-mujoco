"""The robot notices that the hand is beside the sleeve instead of in it, goes back and starts again (hub card #421).

It uses what every method of card #389 is given: the arm as it is told (2 cm wrong), and where the sleeve's opening is. When the opening has passed the finger tips by ``AFTER`` m, the told
forearm has to go through it. If it is more than ``OUTSIDE`` m beside the opening for three looks in a row, more than what it is told wrong, the sleeve is empty: back the way it came, let the cloth hang still, and once more with the hoop moved towards the side on
which the arm was. The same when it has not come further for ``STUCK`` steps, because the hoop or the cloth presses: once more, and it begins to turn at the elbow ``EARLIER`` m sooner. And when it is at the end of its way and the sleeve is not up: once more with the hoop aside.
"""
import os

import numpy as np

from tools.dressing_path.ring import through
from tools.real_holder.drive import Drive

AFTER, OUTSIDE, LOOKS, ASIDE, PATIENCE, TRIES, STUCK, EARLIER = 0.09, 0.02, 3, 0.03, 10, 4, 40, 0.02      # m past the finger tips; m; looks of 0.1 s; m that the hoop is moved for the next try; steps that the cloth gets to hang still


class Notice(Drive):
    V = dict(Drive.V, notice=1.0, aside=ASIDE, after=Drive.V['after'], first=0.0, firstup=0.0, stuck=1.0)
    # notice: 0: it looks and says so but goes on; stuck: 0: it stays where it is stuck; first, firstup: m, the hoop is this much nearer to the person, and higher, from the first try on

    def __init__(self, env, wrong, **v):
        super().__init__(env, wrong, **v)
        self.furthest, self.since, self.stuck, self.off = 0.0, 0, 0, np.zeros(2)
        self.tries, self.seen, self.back, self.wait, self.said, self.aside = 1, 0, False, 0, [], np.array([-self.v['first'], self.v['firstup']])

    def way(self):
        W = super().way()
        W.shift = self.aside[0] * W.n + self.aside[1] * W.across0
        return W

    def line(self, W, wrong):
        d, b = self.env.sim.data, self.env
        s, e, w = (d.xpos[i] + wrong for i in (b.shoulder_id, b.elbow_id, b.wrist_id))
        return np.array([s, e, w, W.tip + wrong - self.wrong])

    def inside(self, W, wrong):
        """Whether an arm that is so far from where it really is goes through the sleeve's opening."""
        return through(self.env.sleeve.positions()[:self.env.sleeve.N_AROUND], self.line(W, wrong))[0] != 0

    def gap(self, W):
        """How far (m) the told arm is inside the opening's edge, seen along the arm; negative: outside."""
        P = self.env.sleeve.positions()[:self.env.sleeve.N_AROUND]
        c, look = P.mean(axis=0), W.inward
        e, w = self.line(W, self.wrong)[1:3]
        at = w + ((c - w) @ look) * look - c                             # the forearm's line where the opening's middle is
        a = np.array([[(x - c) @ W.n, (x - c) @ W.across0] for x in P])
        q, b = np.array([at @ W.n, at @ W.across0]), np.roll(a, -1, axis=0)
        t = np.clip(np.einsum('ij,ij->i', q - a, b - a) / np.maximum(np.einsum('ij,ij->i', b - a, b - a), 1e-12), 0, 1)
        d = float(np.linalg.norm(a + t[:, None] * (b - a) - q, axis=1).min())
        v, u = a - q, b - q
        turns = np.arctan2(v[:, 0] * u[:, 1] - v[:, 1] * u[:, 0], np.einsum('ij,ij->i', v, u)).sum()
        return d if abs(turns) > np.pi else -d

    def move_aside(self):
        self.aside = self.aside - self.v['aside'] * self.off / max(float(np.linalg.norm(self.off)), 1e-6)

    def again(self):
        self.back, self.since, self.furthest = True, 0, 0.0

    def no_further(self, W):
        """Whether it is stuck on the way."""
        self.since = 0 if self.at > self.furthest + 0.003 else self.since + 1
        self.furthest = max(self.furthest, self.at) if self.since == 0 else self.furthest
        return self.since >= STUCK and not self.finished

    def look(self, W):
        if self.v['stuck'] and not self.back and self.tries < TRIES and self.no_further(W):
            self.stuck += 1
            if self.at < W.far[-1] - 0.01:
                self.v['before'], self.v['early'] = self.v['before'] + EARLIER, self.v['early'] + EARLIER
            else:                                                        # at the end of the way, and the sleeve is not up
                self.move_aside()
            return self.again()
        past = self.at - W.far[1]
        if self.back or not AFTER <= past <= W.far[2] - W.far[1]:
            self.seen = 0
            return
        off = self.env.sleeve.positions()[:self.env.sleeve.N_AROUND].mean(axis=0) - (W.middle(self.at) - W.shift_at(self.at))
        self.off = np.array([off @ W.n, off @ W.across0])                # from the told arm to the opening's middle
        gap = self.gap(W)
        if os.environ.get('LOOKS'):
            print('LOOK', self.tries, round(past, 3), int(self.inside(W, np.zeros(3))), round(100 * gap, 1), round(self.env.cloth_force_newtons, 2), flush=True)
        self.seen = self.seen + 1 if gap < -OUTSIDE else 0
        if self.seen < LOOKS:
            return
        if self.said and self.said[-1][0] == self.tries:
            return
        self.said.append((self.tries, self.env.iteration, not self.inside(W, np.zeros(3))))      # the last: whether that is true; only for counting
        if self.v['notice'] and self.tries < TRIES:
            self.move_aside()
            self.again()

    def goal(self):
        W = self.way()
        self.look(W)
        if not self.back:
            return super().goal()
        p, R = self.holder.pose()
        to = W.axes(self.at)
        place = W.middle(self.at) + to @ self.holder.out
        if np.linalg.norm(place - p) < 0.04:
            self.at = max(0.0, self.at - 1.3 * self.v['speed'])
        if self.at == 0:
            self.wait += 1
            if self.wait > PATIENCE:
                self.tries, self.back, self.wait, self.seen = self.tries + 1, False, 0, 0
        return place, to
