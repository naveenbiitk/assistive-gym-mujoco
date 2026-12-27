"""How hard the cloth's contacts are, in every scene of this process, and how deep the cloth sinks into the person (hub card #512).

ASSISTIVE_CLOTH_CONTACT: empty is today's contacts; a number is both ``dmin`` and ``dmax`` of MuJoCo's ``solimp`` for the contacts of the cloth, and of nothing else: 0.999 is "firm".

MuJoCo makes a contact's stiffness from the mass it moves: at rest a cloth point of mass m that carries the force f sinks in by about f T^2 dmax (1 - d) / m, T the contact's time constant (``solref``), d its
impedance (``solimp``). The points of a cloth are light, so they sink where the cloth is drawn over the body. With d = 0.999 in place of 0.95 the same force sinks in 50 times less.

In the bib's, the blanket's and the towel's scenes MuJoCo mixes the contact's numbers half and half from the cloth's and the body's; there the cloth's numbers are made to count alone, with the
mixed time constant kept, so that only d changes. The mattress keeps its own numbers, as today.

The variable counts only where ``install()`` was called: tools.firm_contacts.run and .through do it. tools.compare.run doesn't, and then the variable does nothing.
"""
import os

import mujoco
import numpy as np

from assistive_mujoco.core.sim import Simulator

NAME = 'ASSISTIVE_CLOTH_CONTACT'
TIMES = {'cloth/bib': 0.025, 'blanket/sheet': 0.025}                       # s: what MuJoCo mixes today for cloth on the person (0.01 of the cloth, 0.04 of the body)


def chosen():
    x = os.environ.get(NAME, '')
    return float(x) if x else None


def firm(m, d):
    """Contacts of the cloth with impedance ``d``. Sleeve: the cloth's own numbers count already (priority 1)."""
    for f in range(m.nflex):
        name = mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_FLEX, f)
        m.flex_solimp[f, :2] = d
        if name in TIMES:
            assert m.flex_priority[f] == 0
            m.flex_priority[f], m.flex_solref[f] = 1, (TIMES[name], 1.0)
            for g in np.flatnonzero(m.geom_contype & m.flex_conaffinity[f]):
                if m.geom_priority[g]:                                    # the mattress and a smooth tray, whose own numbers count today
                    m.geom_priority[g] += 1
                elif m.geom_bodyid[g]:                                    # everything else: the larger friction counts today, and that is the cloth's
                    assert m.geom_friction[g, 0] <= m.flex_friction[f, 0] and m.geom_condim[g] <= 3, mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_GEOM, int(g))
        else:
            assert m.flex_priority[f] == 1, name


class Meter:
    """After every physics step: how deep the cloth is in the person (mm). Reset before every run."""

    def __init__(self):
        self.of, self.on = {}, True
        self.clear()

    def clear(self):
        self.deepest, self.force_depth, self.force, self.steps, self.touching, self.busy, self.each = 0.0, 0.0, 0.0, 0, 0, 0, []

    def read(self, sim):
        m, d = sim.model, sim.data
        if not m.nflex:
            return
        if id(m) not in self.of:
            self.of[id(m)] = np.array([m.body(int(b)).name.startswith('human/') for b in m.geom_bodyid])
        self.steps += 1
        self.busy += int(d.solver_niter[0] >= m.opt.iterations)
        c = d.contact
        if not d.ncon:
            return
        geom, flex = c.geom, c.flex
        k = np.flatnonzero((flex >= 0).any(axis=1) & (c.efc_address >= 0) & (geom >= 0).any(axis=1))
        k = k[self.of[id(m)][geom[k].max(axis=1)]]
        if not len(k):
            return
        deep, f = -1000 * c.dist[k], d.efc_force[c.efc_address[k]]        # an elliptic cone's first row is the normal force
        self.touching += 1
        most = float(deep.max())
        self.deepest = max(self.deepest, most)
        self.each.append(most)
        self.force_depth += float((deep * f).sum())
        self.force += float(f.sum())

    def row(self):
        return dict(sink_most_mm=round(self.deepest, 2), sink_by_force_mm=round(self.force_depth / self.force, 2) if self.force else '', sink_median_mm=round(float(np.median(self.each)), 2) if self.each else '',
                    share_touching=round(self.touching / max(1, self.steps), 3), solver_full=self.busy)


METER = Meter()


def install():
    if getattr(Simulator, 'cloth_contact', None):
        return
    start, step = Simulator.__init__, Simulator.physics_step

    def with_contact(self, model, *a, **k):
        if chosen() is not None:
            firm(model, chosen())
        start(self, model, *a, **k)

    def with_meter(self):
        step(self)
        METER.read(self)
    Simulator.__init__, Simulator.physics_step, Simulator.cloth_contact = with_contact, with_meter, True
