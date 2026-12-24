"""What the classic controllers share: a hand that gives way, and an ideal hand (card 390)."""
import mujoco
import numpy as np

from tools.dressing_path.aside import aside
from tools.dressing_path.damper import damped
from tools.rl_teachers import _damped_pos_ik

DT = 0.1                                                                # s, one control step


class Compliance:
    """Admittance control: the hand's goal gives way to the force the hand feels, like a spring (``stiff``, N/m) with a damper (``slow``, s).
    Forces under ``dead`` (N) are ignored. What the hand feels at the start (the cloth's weight) counts as zero."""

    def __init__(self, stiff=150.0, slow=0.3, dead=0.5, most=0.15):
        self.stiff, self.slow, self.dead, self.most, self.e, self.zero = stiff, slow, dead, most, np.zeros(3), None

    def feel(self, force):
        f = np.asarray(force, float)
        self.zero = f.copy() if self.zero is None else self.zero
        f = f - self.zero
        n = np.linalg.norm(f)
        f = f * max(0.0, 1 - self.dead / n) if n > 0 else f
        self.e = self.e + min(1.0, DT / self.slow) * (f / self.stiff - self.e)
        self.e *= min(1.0, self.most / max(np.linalg.norm(self.e), 1e-9))
        return self.e


class Stiff:
    """The hand that does not give way."""
    e = np.zeros(3)

    def feel(self, force):
        return self.e


def pull_on_hand(sim, equalities, sign=1.0):
    """The force (N, a vector) of these ties on the hand. ``sign`` 1: the hand is the ties' first body, -1: the second."""
    d = sim.data
    rows = (d.efc_type[:d.nefc] == mujoco.mjtConstraint.mjCNSTR_EQUALITY) & np.isin(d.efc_id[:d.nefc], list(equalities))
    return sign * d.efc_force[:d.nefc][rows].reshape(-1, 3).sum(axis=0) if rows.any() else np.zeros(3)


class ArmHand:
    """A robot arm's hand goes to a point: damped least squares, the textbook way. ``room`` (m): the arm's links keep this far from the person where they can without moving the hand, by the same rule as for
    the scripts and with the person as wrong as the hand's path has it (card 414); None: nothing is done about them."""

    def __init__(self, u, room=None, wrong=None, slow=None):
        self.u, self.jpos, self.jrot = u, np.zeros((3, u.sim.model.nv)), np.zeros((3, u.sim.model.nv))
        self.room, self.wrong, self.slow = room, wrong, slow            # ``slow`` (m): with the velocity damper of card 428 too

    def at(self):
        return self.u.sim.data.site_xpos[self.u.ee_site].copy()

    def toward(self, goal):
        u = self.u
        mujoco.mj_jacSite(u.sim.model, u.sim.data, self.jpos, self.jrot, u.ee_site)
        J, scale = self.jpos[:, u.robot_dofadr], u.ACTION_REPEAT * u.ACTION_SCALE * u.action_scale()
        act = _damped_pos_ik(J, 2.5 * (goal - self.at()), scale).astype(np.float32)
        if self.room or self.slow:
            was, u.told_wrong = u.__dict__.get('told_wrong'), self.wrong      # both rules take the person to be where the path does, also in sleeve off, where the scene itself tells nothing
            if self.room:
                act = aside(u, act, J, scale, self.room, float(np.linalg.norm(goal - self.at())))
            if self.slow:
                act = damped(u, act, J, self.slow)
            u.told_wrong = was
        return act.astype(np.float32)


class IdealHand:
    """The ceiling for the sleeves: a point that goes where it is told, at most ``speed`` m/s. The robot stays parked and touches nothing."""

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

    def toward(self, goal):
        self.goal = np.array(goal, float)
        return np.zeros(self.u.action_robot_len, np.float32)

    def restore(self):
        m = self.u.sim.model
        for g, a, b in self.were:
            m.geom_contype[g], m.geom_conaffinity[g] = a, b
        self.u.sim.__dict__.pop('forward', None)
        self.u.sim.substep_hooks[:] = self.hooks


class IdealBase:
    """The ceiling for blanket, towel and bib: in place of a robot a point in the air holds the cloth and goes where it is told."""

    def __init__(self, base, speed=0.25):
        self.sim, self.robot, self.sign, self.speed = base.sim, base.robot, base.sign, speed
        self.hand, self.goal, self.held, self.apart = base.tip(), base.tip(), [], []

    def take(self, equalities):
        """From now on these ties hold the cloth to this point and not to the robot."""
        m, d = self.sim.model, self.sim.data
        for e in equalities:
            b = m.eq_obj1id[e]
            self.apart.append(d.xpos[b] + d.xmat[b].reshape(3, 3) @ m.eq_data[e, :3] - self.hand)
            m.eq_obj1id[e] = 0
            self.held.append(e)
        for g in self.robot.geoms:
            m.geom_contype[g] = m.geom_conaffinity[g] = 0
        self._tie()

    def _tie(self):
        for e, a in zip(self.held, self.apart):
            self.sim.model.eq_data[e, :3] = self.hand + a

    def tip(self):
        return self.hand.copy()

    def command(self, goal, along, drive=True):
        self.goal = np.array(goal, float)

    def move(self):
        """After every physics step."""
        v = self.goal - self.hand
        self.hand = self.hand + v * min(1.0, self.speed * self.sim.timestep / max(np.linalg.norm(v), 1e-9))
        self._tie()


class SoftBase:
    """A Stretch whose hand gives way: the same base, its goal moved by the compliance."""

    def __init__(self, base, ties, compliance):
        self.base, self.ties, self.c, self.sim, self.robot, self.sign = base, ties, compliance, base.sim, base.robot, base.sign

    def tip(self):
        return self.base.tip() - self.c.e                               # the path goes on as if the hand had not given way

    def command(self, goal, along, drive=True):
        self.base.command(goal + self.c.feel(pull_on_hand(self.sim, self.ties)), along, drive)
