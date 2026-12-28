"""Card #518's repair of the contact (``tools/skin_contact/spots.py``, 'arm, shared') for the gown (hub card #527).

spots.py changes the constraints' softness (``efc_R``) between MuJoCo's two half steps. The gown's scenes use the ``discrete`` integrator: there spots.py is never called, and if it were, nothing would
change, because that integrator works the softness out anew from every contact's own ``solimp`` (tests/mujoco/test_gown_shared.py). So here the same stiffness goes into ``solimp``, in MuJoCo's control
callback, which comes after the contacts are found and before they are solved. ``Hard`` measures how hard the cloth is where it presses.
"""
import mujoco
import numpy as np

from tools.skin_contact import spots
from tools.skin_contact.skin import BODIES


def share(m, d, known):
    """The cloth's contacts with one part of the person share every point's stiffness between them. Returns the contacts and their stiffness."""
    k, want = ought(m, d, known)
    if len(k):
        c, A = d.contact, d.efc_diagA[d.contact.efc_address[k]]
        s = c.solimp[k]                                      # a contact's stiffness is 1 / (A (1 - d) T^2), as skin.py has it; efc_R is not made yet at this place with this integrator
        s[:, :2] = 1 - np.clip(1 / (want * A * c.solref[k, 0] ** 2), 1e-4, 0.9)[:, None]
        c.solimp[k] = s
    return k, want


def start(sim):
    """From here on every step of this simulation shares its cloth's points out among their contacts. MuJoCo has one callback for all models of a process, and also calls it when it compiles another one,
    so it is set only while this simulation steps."""
    m = sim.model
    known = spots.points(m, *BODIES['arm'][:2])

    def before_solving(model, data):
        share(m, sim.data, known)

    def inside(does):
        def step(*a, **k):
            mujoco.set_mjcb_control(before_solving)
            try:
                return does(*a, **k)
            finally:
                mujoco.set_mjcb_control(None)
        return step
    if hasattr(sim, 'physics_step'):
        sim.physics_step, sim.forward = inside(sim.physics_step), inside(sim.forward)
    return before_solving


def ought(m, d, known):
    """The cloth's contacts with the person and the stiffness that each should have (N per m), as spots.share works it out, without setting anything."""
    n = d.nefc
    kept = d.efc_R[:n].copy(), d.efc_D[:n].copy(), (d.iefc_R[:n].copy(), d.iefc_D[:n].copy()) if d.nisland else None
    with np.errstate(all='ignore'):                          # efc_R may still be empty here
        k, want = spots.share(m, d, known)
    d.efc_R[:n], d.efc_D[:n] = kept[:2]
    if kept[2]:
        d.iefc_R[:n], d.iefc_D[:n] = kept[2]
    return k, want


class Hard:
    """Watches a run: force of the cloth on the person over the force that its depth should give, for the whole person and at the hardest pressed part, at the moments of the largest presses."""
    def __init__(self):
        self.known, self.rows = None, []

    def __call__(self, t):
        m, d = t.m, t.d
        if self.known is None:
            self.known = spots.points(m, *BODIES['arm'][:2])
            self.edge = np.zeros(len(self.known[3]), bool)
            T = self.known[1]
            e, n = np.unique(np.sort(np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]), axis=1), axis=0, return_counts=True)
            self.edge[e[n == 1].ravel()] = True
        k, want = ought(m, d, self.known)
        if not len(k):
            return
        f = np.maximum(d.efc_force[d.contact.efc_address[k]], 0)
        deep = np.maximum(-d.contact.dist[k], 0)
        who = t.counts.of[d.contact.geom[k].max(axis=1)]
        part = np.bincount(who, f)
        i = who == part.argmax()
        W = spots.weights(d.flexvert_xpos[self.known[2]:self.known[2] + len(self.edge)], self.known[1][np.maximum(d.contact.elem[k].max(axis=1), 0)], d.contact.pos[k])
        rim = (W * self.edge[self.known[1][np.maximum(d.contact.elem[k].max(axis=1), 0)]]).sum(axis=1) > 0.5
        over = lambda j: float(f[j].sum() / max((want[j] * deep[j]).sum(), 1e-9))                          # noqa: E731
        self.rows.append((t.t / 10, t.phase, t.counts.parts[int(part.argmax())], float(part.max()), over(i), float(f[i & rim].sum() / f[i].sum()), over(i & rim) if (i & rim).any() else np.nan, over(i & ~rim) if (i & ~rim).any() else np.nan, float(f[i].max() / f[i].sum()), int(i.sum())))
