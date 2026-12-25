"""The sleeve with free places to hold it: three neighbouring points of the edge at the shoulder end or at the cuff (card 339).

The grip is ideal, as at the shoulder end: the points follow the robot's hand, with some give. The robot's hand and the fabric do not
touch otherwise (the benchmark's own simplification).
"""
import mujoco
import numpy as np

from assistive_mujoco.envs.agents.sleeve import Sleeve


class TwoGripSleeve(Sleeve):
    TIED_AT_THE_POINT = False              # True: while the garment holds the shoulder end, its points turn about where they are. False, as until card 418: about places 1 m beside them (MjSpec's default data), found by card 408

    SKIN = None                            # friction from the moment the robot begins to take the sleeve off: moist skin 0.65 (card 432). None: as the sleeve was put on

    def begins(self):
        if self.SKIN is not None:
            self.sim.model.flex_friction[self.flex_id, 0] = self.SKIN

    def edge_points(self):
        n = len(self.vertices)
        return [*range(self.N_AROUND), *range(n - self.N_AROUND, n)]

    def add_to_scene(self, spec, colliding_bodies):
        super().add_to_scene(spec, colliding_bodies)
        hand = spec.worldbody.add_body(name=self.n('hand2'), mocap=True, pos=[0, 0, 4.0])
        for k in self.edge_points():                                    # each point of the two edges can be held; none is at first
            e = spec.add_equality(name=self.n('grab%d' % k), type=mujoco.mjtEq.mjEQ_CONNECT, objtype=mujoco.mjtObj.mjOBJ_BODY, name1=self.n('v%d' % k), name2=hand.name)
            e.solref, e.solimp, e.active = list(self.EDGE_SOLREF), list(self.EDGE_SOLIMP), False

    def bind(self, sim):
        super().bind(sim)
        sim.model.flex_friction[self.flex_id, 0] = self.FRICTION        # compiled models are kept, also the one whose last person had moist skin
        eq = mujoco.mjtObj.mjOBJ_EQUALITY
        self.top_eq = [self.name2id(eq, 'hold%d' % k) for k in self.held]
        self.grab_eq = {k: self.name2id(eq, 'grab%d' % k) for k in self.edge_points()}
        self.hand2 = int(sim.model.body_mocapid[self.name2id(mujoco.mjtObj.mjOBJ_BODY, 'hand2')])
        self.body_of = [self.name2id(mujoco.mjtObj.mjOBJ_BODY, 'v%d' % k) for k in range(len(self.vertices))]
        if getattr(self, 'built_for', None) is not sim.model:
            self.built, self.built_for = tuple(np.array(x) for x in (sim.model.body_mass, sim.model.body_invweight0, sim.model.dof_invweight0)), sim.model
        self.from_hand = self.garment = None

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
        m.flex_friction[self.flex_id, 0] = self.FRICTION
        if self.garment is not None:
            self.sim.data.mocap_quat[self.anchor_mocap] = self.quat_then
        if getattr(self, 'ties_then', None) is not None:
            m.eq_data[self.top_eq], self.ties_then = self.ties_then, None
        self.from_hand = self.garment = None

    def points(self, edge, direction, pinch=False):
        """The point of the edge ('top': shoulder end, 'cuff') furthest in ``direction`` and its two neighbours, 6 to 8 cm of the edge; with
        ``pinch`` only that point, as between two finger tips."""
        first, n = 0 if edge == 'top' else len(self.vertices) - self.N_AROUND, self.N_AROUND
        j = int(np.argmax(self.positions()[first:first + n] @ np.asarray(direction)))
        return [first + (j + i) % n for i in ((0,) if pinch else (-1, 0, 1))]

    def within(self, points, fingers, reach):
        """What the hand holds when it closes: the point of these points' edge nearest to the place between the fingers, and its neighbours, if it is within ``reach`` (m); else nothing (card 414)."""
        n, p = self.N_AROUND, self.positions()
        first = 0 if points[0] < n else len(self.vertices) - n
        far = np.linalg.norm(p[first:first + n] - fingers, axis=1)
        j = int(np.argmin(far))
        return [first + (j + i) % n for i in ((0,) if len(points) == 1 else (-1, 0, 1))] if far[j] <= reach else []

    def hold(self, points, gripper):
        if not points:
            return
        d, m, p = self.sim.data, self.sim.model, self.positions()
        self._weigh(points, self.held[0])
        self.from_hand = p[points[len(points) // 2]] - gripper
        d.mocap_pos[self.hand2] = p[points[len(points) // 2]]
        for k in points:
            m.eq_data[self.grab_eq[k], :3], m.eq_data[self.grab_eq[k], 3:6] = 0.0, p[k] - p[points[len(points) // 2]]
            d.eq_active[self.grab_eq[k]] = True

    def held_by_garment(self, place):
        """From now on the shoulder end goes with the upper arm, as if the rest of the garment held it there. ``place()``: a point of the
        upper arm and the arm's direction (unit); the end turns with it."""
        d = self.sim.data
        self.garment, (at, self.arm_then) = place, place()
        if self.TIED_AT_THE_POINT:
            m, p = self.sim.model, self.positions()
            self.ties_then = m.eq_data[self.top_eq].copy()
            for k, e in zip(self.held, self.top_eq):
                v, a = int(m.eq_obj1id[e]), int(m.eq_obj2id[e])
                assert v == self.body_of[k] and m.body_mocapid[a] == self.anchor_mocap
                m.eq_data[e, :3], m.eq_data[e, 3:6] = 0.0, d.xmat[a].reshape(3, 3).T @ (p[k] - d.xpos[a])
        self.from_garment, self.quat_then = d.mocap_pos[self.anchor_mocap] - at, d.mocap_quat[self.anchor_mocap].copy()

    def let_go(self):
        self.sim.data.eq_active[list(self.grab_eq.values())] = False
        self._weigh(self.grab_eq, self.N_AROUND * self.RING)
        self.from_hand = None

    def move_anchor(self, gripper):
        if self.garment is None:
            super().move_anchor(gripper)
        else:
            d, (at, now) = self.sim.data, self.garment()
            axis = np.cross(self.arm_then, now)
            turn, q = np.array([1 + self.arm_then @ now, *axis]), np.zeros(4)      # the smallest turn from the direction then to the one now
            turn /= np.linalg.norm(turn)
            moved = np.zeros(3)
            mujoco.mju_rotVecQuat(moved, self.from_garment, turn)
            mujoco.mju_mulQuat(q, turn, self.quat_then)
            d.mocap_pos[self.anchor_mocap], d.mocap_quat[self.anchor_mocap] = at + moved, q
        if self.from_hand is not None:
            self.sim.data.mocap_pos[self.hand2] = gripper + self.from_hand

    def pull(self):
        """The force (N) that the hand feels in the fabric it holds."""
        d = self.sim.data
        rows = (d.efc_type[:d.nefc] == mujoco.mjtConstraint.mjCNSTR_EQUALITY) & np.isin(d.efc_id[:d.nefc], list(self.grab_eq.values()))
        return float(np.linalg.norm(d.efc_force[:d.nefc][rows].reshape(-1, 3).sum(axis=0))) if rows.any() else 0.0
