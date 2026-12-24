"""A spoon holder that lets go by itself (card 410).

The robot's spoon sits in card 374's sprung holder. This one opens when the spoon is loaded with more than ``pull`` newton out of the holder, more than ``push`` newton into it, or more than ``across`` newton
up, down or sideways, taken at the bowl: like a magnet that is torn off its plate. It is a part, not a program: it does not ask the robot and works whatever the robot does. Once open the spoon no longer
hangs on the robot at all, it keeps its own weight, and a switch tells the robot, which stops and draws back.

The load is what the holder's joints carry: their springs and, at the ends of their ways, their stops.
"""
import mujoco
import numpy as np

NAMES = ('holder', 'holder_side', 'holder_along')
SPOON_KG = 0.05


class Holder:
    def __init__(self, env, pull=0.0, push=0.0, across=0.0):
        m = env.sim.model
        self.sim, self.set = env.sim, (across, across, push, pull)
        self.j = [mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_JOINT, 'tool/' + n) for n in NAMES]
        assert min(self.j) >= 0, 'this spoon has no sprung holder'
        self.q, self.v = m.jnt_qposadr[self.j], m.jnt_dofadr[self.j]
        self.arm = np.array([env.tool_class.HOLD[2]] * 2 + [1.0])          # m from the hinge to the bowl
        self.body, self.most, self.opened_at, self.by = m.jnt_bodyid[self.j[0]], np.zeros(4), None, ''

    def load(self):
        """N at the bowl: up and down, sideways, along the handle (positive: the spoon is pushed towards the hand)."""
        d, f = self.sim.data, None
        f = d.qfrc_passive[self.v].copy()
        if d.nefc:
            for k in np.flatnonzero(d.efc_type[:d.nefc] == mujoco.mjtConstraint.mjCNSTR_LIMIT_JOINT):
                if d.efc_id[k] in self.j:
                    i = self.j.index(int(d.efc_id[k]))
                    f[i] += -np.sign(d.qpos[self.q[i]]) * d.efc_force[k]
        return -f / self.arm

    def __call__(self):
        """After every physics step."""
        if self.opened_at is not None:
            return
        up, side, along = self.load()
        now = np.array([abs(up), abs(side), max(along, 0.0), max(-along, 0.0)])
        self.most = np.maximum(self.most, now)
        over = [n for n, x, s in zip(('up or down', 'sideways', 'pushed in', 'pulled out'), now, self.set) if s and x > s]
        if over:
            self.open(over[0])

    def open(self, by):
        m = self.sim.model
        self.opened_at, self.by = self.sim.data.time, by
        self.was = m.jnt_stiffness[self.j].copy(), m.dof_damping[self.v].copy(), m.jnt_limited[self.j].copy(), m.body_gravcomp[self.body].copy()
        m.jnt_stiffness[self.j] = 0
        m.dof_damping[self.v] = [1e-4, 1e-4, 0.02]
        m.jnt_limited[self.j] = 0
        m.body_gravcomp[self.body] = 0                          # nobody carries the spoon any more

    def close(self):
        """The model may be used again for the next person."""
        if self.opened_at is not None:
            m = self.sim.model
            m.jnt_stiffness[self.j], m.dof_damping[self.v], m.jnt_limited[self.j], m.body_gravcomp[self.body] = self.was

    def row(self):
        return dict(load_up=round(self.most[0], 2), load_side=round(self.most[1], 2), load_in=round(self.most[2], 2), load_out=round(self.most[3], 2),
                    opened='' if self.opened_at is None else round(self.opened_at, 2), opened_by=self.by)


def with_ring(tool, at=0.048, radius=0.019, thick=0.0015, parts=12):
    """``tool`` with a soft ring round the handle, 67 mm behind the spoon's front end: when the spoon goes too deep the ring meets the lips before the robot's fingers do, and loads the holder."""
    class Ringed(tool):
        @classmethod
        def shape(cls, spec):
            super().shape(spec)
            spoon = spec.body(cls.BODY)
            proto = next(g for g in spoon.geoms if g.contype)
            look = dict(margin=proto.margin, contype=proto.contype, conaffinity=proto.conaffinity, group=1, rgba=[0.55, 0.75, 0.95, 1])
            point = lambda t: np.array([radius * np.cos(t), 0.011 + radius * np.sin(t), at])                    # noqa: E731
            t = 2 * np.pi * np.arange(parts + 1) / parts
            lines = [(point(a), point(b)) for a, b in zip(t[:-1], t[1:])] + [(point(0.0), point(np.pi))]
            for i, (a, b) in enumerate(lines):
                spoon.add_geom(name=cls.prefix + 'spoon_ring_%d' % i, type=mujoco.mjtGeom.mjGEOM_CAPSULE, fromto=np.r_[a, b], size=[thick, 0, 0], **look)
    return Ringed
