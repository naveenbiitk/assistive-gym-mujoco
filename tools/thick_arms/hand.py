"""An ideal hand for the sleeve, and the sleeve that can be held at either end (card 411).

The ideal hand is card 390's (tools/classic/hands.py on card-390-classic-control): a point that goes where it is told, no robot in the way.
"""
import mujoco
import numpy as np


def two_grips(robot, cond, change=None):
    """The dressing scene of the common command with a sleeve that can be taken at both ends. ``change``: other numbers of the cloth, e.g. dict(FRICTION=0.2)."""
    import gymnasium as gym
    from tools.sleeve_off.grip import TwoGripSleeve
    from tools.tuned_script import run as script
    tag = '_'.join('%s%s' % (k.lower(), str(v).replace('.', 'p')) for k, v in (change or {}).items())
    env = script._ENVS.get((robot, cond))
    if env is not None and getattr(env.unwrapped, 'two', None) == tag:
        return env
    if env is None or hasattr(env.unwrapped, 'two'):                    # else somebody made this person's scene already (tools/compare/sizes.py)
        script._ENVS.clear()
        env = script.env_of(robot, cond)
    base = type(env.unwrapped)
    wide = {k: getattr(base.sleeve_class, k) for k in ('BASE_RADIUS', 'CUFF_RADIUS') if getattr(base.sleeve_class, k) != getattr(TwoGripSleeve, k)}      # card 522: the sleeve that fits this person
    name = '%s_two_%s' % (base.__name__, tag)
    cls = type(name, (base,), dict(sleeve_class=type(name + '_cloth', (TwoGripSleeve,), {**wide, **(change or {})}), two=tag, __module__=__name__, __qualname__=name))
    script._ENVS.clear()
    script._ENVS[robot, cond] = gym.wrappers.TimeLimit(cls(), max_episode_steps=200)
    return script._ENVS[robot, cond]


class IdealHand:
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

    def jump(self, to):
        """An open hand that holds nothing is simply somewhere else."""
        self.hand = self.goal = np.array(to, float)

    def restore(self):
        m = self.u.sim.model
        for g, a, b in self.were:
            m.geom_contype[g], m.geom_conaffinity[g] = a, b
        self.u.sim.__dict__.pop('forward', None)
        self.u.sim.substep_hooks[:] = self.hooks


class IdealBase:
    """The same for the blanket: in place of a robot a point in the air holds the cloth's corner and goes where it is told (also card 390's)."""

    def __init__(self, base, speed=0.25):
        self.sim, self.robot, self.sign, self.speed = base.sim, base.robot, base.sign, speed
        self.hand, self.goal, self.held, self.apart = base.tip(), base.tip(), [], []

    def take(self, equalities):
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
        v = self.goal - self.hand
        self.hand = self.hand + v * min(1.0, self.speed * self.sim.timestep / max(np.linalg.norm(v), 1e-9))
        self._tie()


def ideal_bases(s):
    """Ideal hands in place of the two robots of a blanket scene."""
    s.bases = [IdealBase(b) for b in s.bases]
    for b, e in zip(s.bases, s.grips):
        b.take([e])

    def after():
        for b in s.bases:
            b.move()
        s._feel()
    s.sim.on_substep = after
