"""The hoop lets go of the sleeve and comes away (hub card #421).

The edge's ties open all at once; then the robot draws the hoop back along its stem, away from the person, and stands still. Looked at: how hard anything presses on the
person meanwhile, and where the sleeve is when the hoop is out and ``WAIT`` seconds later.
"""
import numpy as np

from tools.dressing_path.ring import ring_up
from tools.real_holder.drive import unit

OUT = 0.22                                       # m back along the stem: the hoop's open ends are then clear of the thickest arm and of the sleeve
OPENS = 3                                        # steps of 0.1 s in which the gripper opens
WAIT = 10.0                                      # s, as card #397


def weigh(u):
    """The freed points of the edge weigh what a piece of the cloth weighs, no longer what a held point weighs. Returns what undoes it."""
    m, s = u.sim.model, u.sleeve
    like = s.N_AROUND * s.RING
    was = [(a, a.copy()) for a in (m.body_mass, m.body_invweight0, m.dof_invweight0)]
    at = {int(k): i for i, k in enumerate(s.moving)}
    for k in s.held:
        m.body_mass[s.bodies[at[k]]], m.body_invweight0[s.bodies[at[k]]] = m.body_mass[s.bodies[at[like]]], m.body_invweight0[s.bodies[at[like]]]
        m.dof_invweight0[s.dofadr[at[k]]] = m.dof_invweight0[s.dofadr[at[like]]]

    def undo():
        for a, b in was:
            a[:] = b
    return undo


def lie(u):
    """How steep the upper arm is, from the elbow up to the shoulder, degrees."""
    a = unit(u.sim.data.xpos[u.shoulder_id] - u.sim.data.xpos[u.elbow_id])
    return float(np.degrees(np.arcsin(a[2])))


class LetGo:
    """Takes over from the driver when the sleeve is up: ``pause`` s still, open, back by ``OUT`` at ``speed`` m/s, still for WAIT s."""

    def __init__(self, u, t, pause=0.5, speed=0.10, wait=WAIT):
        self.u, self.t, self.speed, self.steps, self.k = u, t, speed, (round(pause * 10), OPENS + round(OUT / speed * 10) + 5, round(wait * 10)), 0
        self.row, self.peak = {}, np.zeros(3)
        self.row.update(held_up=ring_up(u)[0], slope=lie(u))
        self.p, self.R = t.holder.pose()
        self.undo = None

    @property
    def total(self):
        return sum(self.steps)

    def action(self):
        u, t, still = self.u, self.t, np.zeros(self.u.action_robot_len, np.float32)
        a, b, _ = self.steps
        if self.k == a:
            m = u.sim.model
            u.sim.data.eq_active[[m.equality(u.sleeve.n('hold%d' % k)).id for k in u.sleeve.held]] = False
            self.undo = weigh(u)
        if t.holder.clip and a <= self.k < a + OPENS:
            t.holder.open((self.k - a + 1) / OPENS)
        back = np.clip((self.k - a - OPENS + 1) / 10 * self.speed, 0, OUT)
        goal = self.p + back * self.R[:, 0]
        self.k += 1
        if t.holder.kind == 'hand':
            t.hand_to = (goal, self.R)
            return still
        if self.k > a + b:
            return still
        p, R = t.holder.pose()
        return t.carry(goal - p, self.R @ R.T, R[:, 0], turns=True)

    def look(self):
        """After every step."""
        u, (a, b, w) = self.u, self.steps
        if a < self.k <= a + b:
            self.peak = np.maximum(self.peak, (u.robot_force_newtons + u.cloth_force_newtons, u.cloth_force_newtons, u.robot_force_newtons))
        if self.k == a + b:
            left = float(np.linalg.norm(self.t.holder.pose()[0] - self.p - OUT * self.R[:, 0]))
            self.row.update(out_up=ring_up(u)[0], out_n=self.peak[0], out_cloth_n=self.peak[1], out_own_n=self.peak[2], out_miss_mm=1000 * left)
        if self.k > a + b and (self.k - a - b) in (10, 20, 50, w):
            self.row['up_%ds' % round((self.k - a - b) / 10)] = ring_up(u)[0]
