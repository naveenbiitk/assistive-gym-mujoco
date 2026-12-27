"""One run's force, counted in three ways (hub card #442).

all    every press on the person added up, by size, whatever its direction: cloth, tools and the ribbon round the neck. The rule of all our cards.
push   what the robots add: the forces of all three tools on the gown added up as arrows, less what only carries the gown's weight, and what any tool presses the person with itself.
       Where the gown touches nothing but the person and the tools, that is what the robots push the person with through the cloth, once the gown's weight is taken off. A force
       sensor in each wrist reads it on a real robot. It does not feel a sleeve that only squeezes, nor two sleeves that press against each other: ``both`` adds up the tools by size instead.
part   the hardest pressed part of the body: all presses on one part (hand, forearm, upper arm of either side, chest, neck, ...) added up by size, the ribbon on the neck.

Everything is stored 50 times a second (the largest value since the last one), so that another way to count needs no new run.
"""
import mujoco
import numpy as np

EVERY = 0.02                                                 # s


class Counts:
    def __init__(self, scene):
        self.h, m = scene, scene.m
        names = {}
        self.of = np.full(m.ngeom + 1, -1)
        for g in range(m.ngeom):
            if scene.is_person[g] and not m.geom(g).name.endswith('_flesh'):
                self.of[g] = names.setdefault(m.body(m.geom_bodyid[g]).name.split('/')[-1], len(names))
        names.setdefault('neck ribbon', len(names))
        self.parts = list(names)
        self.rows, self.stages, self.last, self.now, self.push, self.part = [], [], -1.0, None, 0.0, 0.0

    def tool(self, s):
        """The gown's force on one of the two tools (N, world axes): on its grip, and cloth against the tool."""
        t = self.h.t
        old, t.v['feels'] = t.v['feels'], 1
        f = t.drawn(s)
        t.v['feels'] = old
        return f

    def step(self, counts, resting):
        """Called after every physics step. ``counts``: the present rule's number; ``resting``: the limp arm lies on the lap again."""
        h, m, d = self.h, self.h.m, self.h.d
        n, P = d.ncon, np.zeros(len(self.parts))
        g, fl, a = d.contact.geom[:n], d.contact.flex[:n], d.contact.efc_address[:n]
        cloth = (fl >= 0).any(axis=1)
        i = np.flatnonzero((a >= 0) & (h.is_person[g].any(axis=1) | cloth & h.is_grip[g].any(axis=1)))
        spot, slim, net = 0.0, np.zeros(3), np.zeros((len(P), 3))
        if len(i):
            A, F, G = a[i], d.efc_force, g[i]
            f = np.stack([F[A], F[A + 1], F[A + 2]], 1)
            size = np.linalg.norm(f, axis=1)
            who, held = self.of[G].max(axis=1), h.is_grip[G].any(axis=1)
            on = (who >= 0) & (cloth[i] | h.is_tool[G].any(axis=1) & ~held)      # by cloth or a tool; the hold on the hand is not a press, nor the person's own arm on the trunk
            np.add.at(P, who[on], size[on])
            world = np.einsum('ij,ijk->ik', f, d.contact.frame[i].reshape(-1, 3, 3)) * np.where(self.of[G[:, 1]] >= 0, 1.0, -1.0)[:, None]      # on the person
            np.add.at(net, who[on], world[on])
            spot = float(size[on].max()) if on.any() else 0.0
            k = cloth[i] & held                              # the sleeve on the slim hand and its mitten
            if k.any():
                slim = np.einsum('ij,ijk,i->k', f[k], d.contact.frame[i[k]].reshape(-1, 3, 3), np.where(h.is_grip[G[k, 1]], 1.0, -1.0))      # the gown on the slim hand
        strap = h.gown.strap_on_neck()
        P[-1] = strap
        tools = [self.tool(s) for s in ('left', 'right')]
        carried = float(m.body_mass[h.gown.vbody].sum()) * 9.81
        less = lambda f, w: float(np.hypot(np.hypot(f[0], f[1]), f[2] - np.clip(f[2], -w, 0)))      # noqa: E731
        total = tools[0] + tools[1] + slim
        push, both = less(total, carried), sum(less(f, carried) for f in (*tools, slim))
        x = np.array([counts, push + h.now['robot'], P.max(), spot, both + h.now['robot'], h.now['robot'], strap, float(resting), *P, *np.linalg.norm(net, axis=1)])
        self.push, self.part = float(x[1]), float(x[2])
        self.vectors = np.concatenate([*tools, slim])
        self.now = x if self.now is None else np.maximum(self.now, x)
        if d.time >= self.last + EVERY:
            self.last = d.time
            self.rows.append(np.concatenate([[d.time], self.now, self.vectors]).astype(np.float32))      # the arrows: as they are now
            self.stages.append(h.stage)
            self.now = None

    HEAD = ('t', 'all', 'push', 'part', 'spot', 'both', 'robot', 'strap', 'resting')           # then each part by size, each part as an arrow's length, the three tools' arrows

    def table(self):
        return np.array(self.rows)

    def row(self, before=0.0):
        """The largest of each until the limp arm lies on the lap, and with which part of the body; n_robot: what a robot itself pressed with at any time, also after that and, ``before``, while the arm was taken and lifted without the gown."""
        T = self.table()
        if not len(T):
            return {}
        robot = max(before, float(T[:, 6].max()))
        T, S = T[T[:, 8] == 0], np.array(self.stages)[T[:, 8] == 0]
        k = int(T[:, 3].argmax())
        out = dict(n_robot=robot, n_push=float(T[:, 2].max()), n_part=float(T[k, 3]), n_part_of=self.parts[int(T[k, 9:9 + len(self.parts)].argmax())], n_part_when=S[k], n_spot=float(T[:, 4].max()), n_strap=float(T[:, 7].max()), n_both=float(T[:, 5].max()))
        gone = T[S == 'gown: let go'][-25:]                  # the last half second before the limp arm is laid down: the gown is on, both hoops are away, the slim hand still holds the arm
        if len(gone):
            out.update(rest_all=float(np.median(gone[:, 1])), rest_part=float(np.median(gone[:, 3])))
        late = self.table()[np.array(self.stages) == 'alone']
        if len(late):
            out['rest_strap'] = float(np.median(late[:, 7]))
            tools = late[:, -9:].reshape(len(late), 3, 3)     # what the gown still hangs on, though everybody has let go
            out['snag'] = float(np.median(np.linalg.norm(tools, axis=2).sum(axis=1)))
        return out

    def save(self, path):
        np.savez_compressed(path, rows=self.table(), stages=np.array(self.stages), head=np.array(self.HEAD), parts=np.array(self.parts))
