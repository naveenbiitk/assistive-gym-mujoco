"""One run's force, counted in two ways (hub card #457; the counts are card #442's, tools/limp_gown/counts.py).

all    every press on the person added up by size: cloth, tools, arms and the band round the neck. The rule of cards #425 and #453 and of the other cloth tasks.
push   what the robots add: the gown's forces on both tools added up as arrows, less what only carries the gown's weight, and what a tool or an arm presses the person with itself. A force
       sensor in each wrist reads it on a real robot.
part   the hardest pressed part of the body: all presses on one part (hand, forearm, upper arm of either side, chest, neck, ...) added up by size; the band round the neck is a part of its own.

Naveen chose on 26 December for the gown: push and part each within the limit; ``all`` is shown beside it.
"""
import mujoco
import numpy as np

from tools.cotton_gown.pattern import SIDES


class Counts:
    def __init__(self, dresser):
        self.t = t = dresser
        m = self.m = t.m
        assert m.opt.cone == mujoco.mjtCone.mjCONE_ELLIPTIC, 'the first three numbers of a contact are its force only with elliptic cones'
        names, self.of = {}, np.full(m.ngeom + 1, -1)
        for g in t.env.human_geoms:
            self.of[g] = names.setdefault(m.body(m.geom_bodyid[g]).name.split('/')[-1], len(names))
        names['band on neck'] = len(names)
        self.parts, self.tool_of = list(names), np.append(np.where(t.side_of < 4, t.side_of, 0), 0)
        self.cloth_on_tools = {s: np.zeros(3) for s in SIDES}
        self.push, self.part, self.most = 0.0, 0.0, {}
        self.now, self.trace = [0.0] * 4 + [''], []             # each tenth of a second: the largest since the last, for ``TRACES``

    def arms_too(self):
        """The robots' links count as their tool."""
        self.tool_of = np.append(np.where(self.t.side_of < 4, self.t.side_of, 0), 0)

    def step(self, tool, band):
        """Called after every physics step with what tools and arms press the person with and the press of the band; returns what cloth and band press (N, sizes added up)."""
        t, m, d = self.t, self.m, self.t.d
        n, P = d.ncon, np.zeros(len(self.parts))
        g, flex, a = d.contact.geom[:n], (d.contact.flex[:n] >= 0).any(axis=1), d.contact.efc_address[:n]
        who, held = self.of[g].max(axis=1), self.tool_of[g].max(axis=1)
        i = np.flatnonzero((a >= 0) & ((who >= 0) & (flex | (held > 0)) | flex & (held > 0)))
        cloth, on = 0.0, {s: np.zeros(3) for s in SIDES}
        if len(i):
            A, F = a[i], d.efc_force
            f = np.stack([F[A], F[A + 1], F[A + 2]], 1)
            size = np.linalg.norm(f, axis=1)
            k = who[i] >= 0
            np.add.at(P, who[i][k], size[k])
            cloth = float(size[k & flex[i]].sum())
            k = np.flatnonzero(flex[i] & (held[i] > 0))      # the gown on the tools: on the contact's second body along its frame, on the first against it
            if len(k):
                world = np.einsum('ij,ijk->ik', f[k], d.contact.frame[i[k]].reshape(-1, 3, 3)) * np.where(self.tool_of[g[i[k], 1]] > 0, 1.0, -1.0)[:, None]
                for j, s in enumerate(SIDES):
                    on[s] = world[held[i[k]] == j + 1].sum(axis=0)
        P[-1] = band
        self.cloth_on_tools = on
        w = float(m.body_mass[t.g.vbody].sum()) * 9.81
        x = sum(t.drawn(s) + on[s] for s in SIDES)
        self.push = float(np.hypot(np.hypot(x[0], x[1]), x[2] - np.clip(x[2], -w, 0))) + tool
        k = int(P.argmax())
        self.part = float(P[k])
        most = self.most.setdefault(t.phase, [0.0, 0.0, '', 0.0])
        most[0], most[3] = max(most[0], self.push), max(most[3], tool)
        if self.part > most[1]:
            most[1:3] = self.part, self.parts[k]
        now = self.now
        now[0], now[1], now[3] = max(now[0], cloth + band + tool), max(now[1], self.push), max(now[3], tool)
        if self.part > now[2]:
            now[2], now[4] = self.part, self.parts[k]
        return cloth + band

    def tick(self, *more):
        self.trace.append((self.t.t, self.t.phase, *self.now, *more))
        self.now = [0.0] * 4 + ['']

    def row(self):
        """The largest of each count, and when; at rest: while nobody touches the gown any more."""
        if not self.most:
            return {}
        a, b = max(self.most, key=lambda p: self.most[p][0]), max(self.most, key=lambda p: self.most[p][1])
        alone = self.most.get('alone', [0.0, 0.0])
        return dict(n_push=self.most[a][0], push_when=a, n_part=self.most[b][1], part_of='%s: %s' % (b, self.most[b][2]), rest_part=alone[1], snag_n=alone[0])
