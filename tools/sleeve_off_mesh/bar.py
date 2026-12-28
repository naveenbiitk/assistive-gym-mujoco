"""tools/bent_elbows/bar.py for any finer mesh (hub card #528). ASSISTIVE_GRAB=bar: the hand holds the whole stretch of the edge between its three points, 11 cm, with 1 point of the cut on each side on a mesh twice as fine and 2 on one
three times as fine.

**The rows of card #528 were made before a repair here** (commit f91600f). tools/skin_contact/skin.py keeps the hand's hold as hard as it was, but knows a point that the hand takes by '/grab' in the name of its tie. The ties between the points were
called '/bar', here as in card #524's file, so they held with 5.5 instead of 325 N per m: next to nothing. Found by the review of 28 December 2026 (hub card #518). Now they are called '/grabfine', and all points of the stretch hold alike (tests/mujoco/test_sleeve_off_mesh.py).
Only one person was run with it, to see that it works."""
import os

import mujoco
import numpy as np

from tools.sleeve_mesh import mesh


def install():
    from tools.sleeve_off.grip import TwoGripSleeve as Sleeve
    if os.environ.get('ASSISTIVE_GRAB') != 'bar' or getattr(Sleeve, 'bar', None):
        return
    assert mesh.chosen() > 1 and not os.environ.get('ASSISTIVE_GRIP')
    cut, bind, hold, let_go, pull = mesh.cut, Sleeve.bind, Sleeve.hold, Sleeve.let_go, Sleeve.pull

    def cut_and_tie(spec, n):
        W = cut(spec, n)
        ties = {e.name1: e for e in spec.equalities if '/grab' in e.name}
        for i, w in enumerate(W):
            v = ['cloth/v%d' % k for k in np.flatnonzero(w)]
            if all(x in ties for x in v):                                  # between two points of an edge
                t, q = ties[v[0]], 'cloth/fine%d' % i
                e = spec.add_equality(name='cloth/grabfine%d' % i, type=mujoco.mjtEq.mjEQ_CONNECT, objtype=mujoco.mjtObj.mjOBJ_BODY, name1=q, name2=t.name2)
                e.solref, e.solimp, e.active = list(t.solref), list(t.solimp), False
        return W

    def bind_bar(self, sim):
        bind(self, sim)
        m = sim.model
        self.bars = {}
        for i, w in enumerate(self.W):
            e = mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_EQUALITY, 'cloth/grabfine%d' % i)
            if e >= 0:
                self.bars.setdefault(frozenset(np.flatnonzero(w).tolist()), []).append((e, int(self.new[i]), float(m.body_mass[self.new[i]])))
        assert len(self.bars) == 2 * self.N_AROUND and {len(v) for v in self.bars.values()} == {mesh.chosen() - 1}, len(self.bars)

    def hold_bar(self, points, gripper):
        hold(self, points, gripper)
        m, d = self.sim.model, self.sim.data
        for a, b in zip(points, points[1:]):
            for e, body, _ in self.bars[frozenset((a, b))]:
                m.body_mass[body] = m.body_mass[self.body_of[a]]
                m.eq_data[e, :3], m.eq_data[e, 3:6] = 0.0, d.xpos[body] - d.mocap_pos[self.hand2]
                d.eq_active[e] = True

    def let_go_bar(self):
        let_go(self)
        for each in self.bars.values():
            for e, body, kg in each:
                self.sim.data.eq_active[e], self.sim.model.body_mass[body] = False, kg

    def pull_bar(self):
        ties = self.grab_eq
        self.grab_eq = {**ties, **{-1 - e: e for each in self.bars.values() for e, _, _ in each}}                  # the hand feels the whole stretch
        try:
            return pull(self)
        finally:
            self.grab_eq = ties
    mesh.cut, Sleeve.bind, Sleeve.hold, Sleeve.let_go, Sleeve.pull, Sleeve.bar = cut_and_tie, bind_bar, hold_bar, let_go_bar, pull_bar, True
