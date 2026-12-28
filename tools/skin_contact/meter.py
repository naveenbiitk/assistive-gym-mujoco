"""How deep the cloth is in the person, read after every physics step, and the changes that a run needs for ``skin`` (hub card #513)."""
import numpy as np

from assistive_mujoco.core.sim import Simulator
from tools.skin_contact import skin, spots


class Meter:
    def __init__(self):
        self.of = {}
        self.clear()

    def clear(self):
        self.deepest = self.work = self.force = 0.0
        self.hard = (0.0, 0.0, 0)

    def read(self, sim):
        m, d = sim.model, sim.data
        if not m.nflex or not d.ncon:
            return
        if id(m) not in self.of:
            f = 0
            e0, a, n = m.flex_elemdataadr[f], m.flex_vertadr[f], m.flex_vertnum[f]
            T = m.flex_elem[e0:e0 + 3 * m.flex_elemnum[f]].reshape(-1, 3)
            self.of[id(m)] = np.array([m.body(int(b)).name.startswith('human/') for b in m.geom_bodyid]), skin.shares(d.flexvert_xpos[a:a + n], T)[1] > 0, T, a
        human, edge, T, a = self.of[id(m)]
        c = d.contact
        geom = c.geom
        k = np.flatnonzero((c.flex >= 0).any(axis=1) & (c.efc_address >= 0) & (geom >= 0).any(axis=1))
        k = k[human[geom[k].max(axis=1)]]
        if not len(k):
            return
        deep, f = -1000 * c.dist[k], d.efc_force[c.efc_address[k]]
        self.deepest = max(self.deepest, float(deep.max()))
        self.work += float((deep * f).sum())
        self.force += float(f.sum())
        i = int(np.argmax(f))
        if f[i] > self.hard[0]:
            v, e = int(c.vert[k[i]].max()), int(c.elem[k[i]].max())
            if v < 0:                                                      # a contact of a triangle: its corner that is nearest
                v = int(T[e][np.argmin(np.linalg.norm(d.flexvert_xpos[a + T[e]] - c.pos[k[i]], axis=1))])
            self.hard = float(f[i]), float(deep[i]), int(edge[v])

    def row(self):
        return dict(sink_most_mm=round(self.deepest, 2), sink_by_force_mm=round(self.work / self.force, 2) if self.force else '', hard_n=round(self.hard[0], 2), hard_mm=round(self.hard[1], 2), hard_edge=self.hard[2])


METER = Meter()


def install():
    skin.install()
    spots.install()
    if getattr(Simulator, 'skin_meter', None):
        return
    step = Simulator.physics_step

    def with_meter(self):
        step(self)
        METER.read(self)
    Simulator.physics_step, Simulator.skin_meter = with_meter, True
    from tools.sleeve_off.grip import TwoGripSleeve
    weigh = TwoGripSleeve._weigh

    def weigh_only(self, points, like):
        """A point that is taken or let go changes its mass, not how far the body gives way under it."""
        m = self.sim.model
        kept = m.body_invweight0.copy()
        weigh(self, points, like)
        if skin.chosen():
            m.body_invweight0[:] = kept
    TwoGripSleeve._weigh = weigh_only
