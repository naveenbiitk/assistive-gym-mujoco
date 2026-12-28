"""The hand holds the whole stretch of the edge between its three points, on the finer mesh too (hub card #524). ASSISTIVE_GRAB=bar.

On today's mesh the cloth between two held points is one straight side, so the hand carries a bar of 11 cm. Cut finer, that stretch has a point of its own that hangs loose. Card #518 found that this alone
makes a part of the lower presses in sleeve on, and wrote ``ASSISTIVE_GRIP=bar`` for it. **That one can't be used in sleeve off:** it ties the points to the holder of the shoulder end and never lets go.
Here the points between are taken and let go together with the ones the hand takes. All points in the hand share the weight and the hold that today's three have (card #531).
"""
import os

import mujoco
import numpy as np

from tools.skin_contact.skin import direct
from tools.sleeve_mesh import mesh


def install():
    from tools.sleeve_off.grip import TwoGripSleeve as Sleeve
    if os.environ.get('ASSISTIVE_GRAB') != 'bar' or getattr(Sleeve, 'bar', None):
        return
    assert mesh.chosen() == 2 and not os.environ.get('ASSISTIVE_GRIP')
    cut, bind, hold, let_go, again, pull = mesh.cut, Sleeve.bind, Sleeve.hold, Sleeve.let_go, Sleeve.hold_again, Sleeve.pull

    def cut_and_tie(spec, n):
        W = cut(spec, n)
        ties = {e.name1: e for e in spec.equalities if '/grab' in e.name}
        for i, w in enumerate(W):
            v = ['cloth/v%d' % k for k in np.flatnonzero(w)]
            if all(x in ties for x in v):                                  # between two points of an edge
                t, q = ties[v[0]], 'cloth/fine%d' % i
                e = spec.add_equality(name='cloth/bar%d' % i, type=mujoco.mjtEq.mjEQ_CONNECT, objtype=mujoco.mjtObj.mjOBJ_BODY, name1=q, name2=t.name2)
                e.solref, e.solimp, e.active = list(t.solref), list(t.solimp), False
        return W

    def bind_bar(self, sim):
        bind(self, sim)
        m = sim.model
        self.bars = {}
        for i, w in enumerate(self.W):
            e = mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_EQUALITY, 'cloth/bar%d' % i)
            if e >= 0:
                self.bars[frozenset(np.flatnonzero(w).tolist())] = e, int(self.new[i])
        assert len(self.bars) == 2 * self.N_AROUND, len(self.bars)
        if getattr(self, 'ties_built_for', None) is not m:
            self.ties = [*self.grab_eq.values(), *(e for e, _ in self.bars.values())]
            self.ties_built, self.ties_built_for = m.eq_solref[self.ties].copy(), m

    def hold_bar(self, points, gripper):
        hold(self, points, gripper)
        m, d = self.sim.model, self.sim.data
        between = [self.bars[frozenset(x)] for x in zip(points, points[1:])]
        bodies, share = [self.body_of[k] for k in points], len(points) / max(1, len(points) + len(between))
        for e, body in between:
            m.body_mass[body], m.body_invweight0[body] = m.body_mass[bodies[0]], m.body_invweight0[bodies[0]]
            m.dof_invweight0[m.body_dofadr[body] + np.arange(3)] = m.dof_invweight0[m.body_dofadr[bodies[0]]]
            m.eq_data[e, :3], m.eq_data[e, 3:6] = 0.0, d.xpos[body] - d.mocap_pos[self.hand2]
            d.eq_active[e] = True
        m.body_mass[[*bodies, *(body for _, body in between)]] *= share
        for e in [*(self.grab_eq[k] for k in points), *(e for e, _ in between)]:
            m.eq_solref[e] = share * direct(self.ties_built[self.ties.index(e)])

    def as_built(self):
        self.sim.model.eq_solref[self.ties] = self.ties_built

    def let_go_bar(self):
        let_go(self)
        as_built(self)
        m, (mass, inverse, dof) = self.sim.model, self.built
        for e, body in self.bars.values():
            self.sim.data.eq_active[e], m.body_mass[body], m.body_invweight0[body] = False, mass[body], inverse[body]
            at = m.body_dofadr[body] + np.arange(3)
            m.dof_invweight0[at] = dof[at]

    def hold_again_bar(self):
        again(self)
        as_built(self)

    def pull_bar(self):
        ties, own = self.grab_eq, {-1 - e: e for e, _ in self.bars.values()}
        self.grab_eq = {**ties, **own}                                     # the hand feels the whole stretch
        try:
            return pull(self)
        finally:
            self.grab_eq = ties
    mesh.cut, Sleeve.bind, Sleeve.hold, Sleeve.let_go, Sleeve.hold_again, Sleeve.pull, Sleeve.bar = cut_and_tie, bind_bar, hold_bar, let_go_bar, hold_again_bar, pull_bar, True
