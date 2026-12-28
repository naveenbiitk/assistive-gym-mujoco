"""The hand holds the whole stretch of the edge between its three points, on the finer mesh too (hub card #524). ASSISTIVE_GRAB=bar.

On today's mesh the cloth between two held points is one straight side, so the hand carries a bar of 11 cm. Cut finer, that stretch has a point of its own that hangs loose. Card #518 found that this alone
makes a part of the lower presses in sleeve on, and wrote ``ASSISTIVE_GRIP=bar`` for it. **That one can't be used in sleeve off:** it ties the points to the holder of the shoulder end and never lets go.
Here the points between are taken and let go together with the ones the hand takes.
"""
import os

import mujoco
import numpy as np

from tools.sleeve_mesh import mesh


def install():
    from tools.sleeve_off.grip import TwoGripSleeve as Sleeve
    if os.environ.get('ASSISTIVE_GRAB') != 'bar' or getattr(Sleeve, 'bar', None):
        return
    assert mesh.chosen() == 2 and not os.environ.get('ASSISTIVE_GRIP')
    cut, bind, hold, let_go, pull = mesh.cut, Sleeve.bind, Sleeve.hold, Sleeve.let_go, Sleeve.pull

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
                self.bars[frozenset(np.flatnonzero(w).tolist())] = e, int(self.new[i]), float(m.body_mass[self.new[i]])
        assert len(self.bars) == 2 * self.N_AROUND, len(self.bars)

    def hold_bar(self, points, gripper):
        hold(self, points, gripper)
        m, d = self.sim.model, self.sim.data
        for a, b in zip(points, points[1:]):
            e, body, _ = self.bars[frozenset((a, b))]
            m.body_mass[body] = m.body_mass[self.body_of[a]]
            m.eq_data[e, :3], m.eq_data[e, 3:6] = 0.0, d.xpos[body] - d.mocap_pos[self.hand2]
            d.eq_active[e] = True

    def let_go_bar(self):
        let_go(self)
        for e, body, kg in self.bars.values():
            self.sim.data.eq_active[e], self.sim.model.body_mass[body] = False, kg

    def pull_bar(self):
        ties, own = self.grab_eq, {-1 - e: e for e, _, _ in self.bars.values()}
        self.grab_eq = {**ties, **own}                                     # the hand feels the whole stretch
        try:
            return pull(self)
        finally:
            self.grab_eq = ties
    mesh.cut, Sleeve.bind, Sleeve.hold, Sleeve.let_go, Sleeve.pull, Sleeve.bar = cut_and_tie, bind_bar, hold_bar, let_go_bar, pull_bar, True
