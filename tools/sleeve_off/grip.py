"""The sleeve with a second place to hold it: three neighbouring points of the cuff's edge (card 339).

The grip is ideal, as at the shoulder end: the points follow the robot's hand, with some give. The robot's hand and the fabric do not
touch otherwise (the benchmark's own simplification).
"""
import mujoco
import numpy as np

from assistive_mujoco.envs.agents.sleeve import Sleeve


class TwoGripSleeve(Sleeve):
    def add_to_scene(self, spec, colliding_bodies):
        super().add_to_scene(spec, colliding_bodies)
        hand = spec.worldbody.add_body(name=self.n('hand2'), mocap=True, pos=[0, 0, 4.0])
        for k in range(len(self.vertices) - self.N_AROUND, len(self.vertices)):          # each point of the cuff can be held; none is at first
            e = spec.add_equality(name=self.n('cuff%d' % k), type=mujoco.mjtEq.mjEQ_CONNECT, objtype=mujoco.mjtObj.mjOBJ_BODY, name1=self.n('v%d' % k), name2=hand.name)
            e.solref, e.solimp, e.active = list(self.EDGE_SOLREF), list(self.EDGE_SOLIMP), False

    def bind(self, sim):
        super().bind(sim)
        eq = mujoco.mjtObj.mjOBJ_EQUALITY
        self.top_eq = [self.name2id(eq, 'hold%d' % k) for k in self.held]
        self.cuff_eq = {k: self.name2id(eq, 'cuff%d' % k) for k in range(len(self.vertices) - self.N_AROUND, len(self.vertices))}
        self.hand2 = int(sim.model.body_mocapid[self.name2id(mujoco.mjtObj.mjOBJ_BODY, 'hand2')])
        self.body_of = [self.name2id(mujoco.mjtObj.mjOBJ_BODY, 'v%d' % k) for k in range(len(self.vertices))]
        if getattr(self, 'built_for', None) is not sim.model:
            self.built, self.built_for = tuple(np.array(x) for x in (sim.model.body_mass, sim.model.body_invweight0, sim.model.dof_invweight0)), sim.model
        self.cuff_from_hand = None

    def _weigh(self, points, like):
        """These points weigh what the point ``like`` weighed when the scene was built: a held one 5 g, a free one a piece of fabric."""
        m = self.sim.model
        for k in points:
            m.body_mass[self.body_of[k]], m.body_invweight0[self.body_of[k]] = self.built[0][self.body_of[like]], self.built[1][self.body_of[like]]
            m.dof_invweight0[self.dofadr[k]] = self.built[2][self.dofadr[like]]

    def release(self):
        self.sim.data.eq_active[self.top_eq] = False
        self._weigh(self.held, self.N_AROUND * self.RING)

    def hold_again(self):
        """Back to the scene as it was built, for the next person."""
        m = self.sim.model
        m.body_mass[:], m.body_invweight0[:], m.dof_invweight0[:] = self.built
        self.cuff_from_hand = None

    def cuff_points(self, direction):
        """The point of the cuff's edge furthest in ``direction`` and its two neighbours."""
        first, n = len(self.vertices) - self.N_AROUND, self.N_AROUND
        j = int(np.argmax(self.positions()[first:] @ np.asarray(direction)))
        return [first + (j + i) % n for i in (-1, 0, 1)]

    def hold_cuff(self, points, gripper):
        d, m, p = self.sim.data, self.sim.model, self.positions()
        self._weigh(points, self.held[0])
        self.cuff_from_hand = p[points[1]] - gripper
        d.mocap_pos[self.hand2] = p[points[1]]
        for k in points:
            m.eq_data[self.cuff_eq[k], :3], m.eq_data[self.cuff_eq[k], 3:6] = 0.0, p[k] - p[points[1]]
            d.eq_active[self.cuff_eq[k]] = True

    def move_anchor(self, gripper):
        super().move_anchor(gripper)
        if self.cuff_from_hand is not None:
            self.sim.data.mocap_pos[self.hand2] = gripper + self.cuff_from_hand
