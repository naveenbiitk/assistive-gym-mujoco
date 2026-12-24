"""No robot: an ideal hand goes the script's path and knows the arm exactly. ``IdealHand`` is the one of card #390 (tools/classic/hands.py there)."""
import mujoco
import numpy as np


class IdealHand:
    """A point that goes where it is told, at most ``speed`` m/s. The robot stays parked and touches nothing."""

    def __init__(self, u, speed=0.25):
        self.u, self.speed, m = u, speed, u.sim.model
        self.hand = u.sim.data.site_xpos[u.ee_site].copy()
        self.goal = self.hand.copy()
        self.were = [(g, int(m.geom_contype[g]), int(m.geom_conaffinity[g])) for g in u.robot_geoms]
        for g, *_ in self.were:
            m.geom_contype[g] = m.geom_conaffinity[g] = 0
        self.hooks, self.forward = list(u.sim.substep_hooks), u.sim.forward
        u.sim.substep_hooks[:] = [self._move]

        def forward():                                                  # who asks where the robot's hand is gets the ideal hand
            self.forward()
            u.sim.data.site_xpos[u.ee_site] = self.hand
        u.sim.forward = forward
        forward()

    def _move(self):
        u, v = self.u, self.goal - self.hand
        self.hand = self.hand + v * min(1.0, self.speed * u.sim.timestep / max(np.linalg.norm(v), 1e-9))
        mujoco.mj_kinematics(u.sim.model, u.sim.data)
        u.sim.data.site_xpos[u.ee_site] = self.hand
        u.sleeve.move_anchor(self.hand)

    def restore(self):
        m = self.u.sim.model
        for g, a, b in self.were:
            m.geom_contype[g], m.geom_conaffinity[g] = a, b
        self.u.sim.__dict__.pop('forward', None)
        self.u.sim.substep_hooks[:] = self.hooks


class Ideal:
    """The script (``teacher``) with an ideal hand in place of the robot."""

    def __init__(self, u, teacher):
        self.hand, self.teacher, still = IdealHand(u), teacher, np.zeros(u.action_robot_len, np.float32)

        def move(err, d):
            self.hand.goal = self.hand.hand + err
            return still
        teacher._move, teacher.room = move, None
        self.step = teacher.action                                      # the teacher's own, also where its ``action`` is put aside for this one

    def action(self):
        return self.step()
