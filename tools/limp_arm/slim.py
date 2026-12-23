"""The slim hand (card #369): long and thin enough to go through a sleeve, with two jaws that close round a person's hand and hold it without squeezing.

Each jaw is two curved bars. Closed, they reach a little behind the widest part of the hand, so it cannot slip out, and the drive does not give way backwards (a worm gear), so
it only presses as hard as the hand pulls. The cups come in steps of 5 mm. Its frame: the origin is the middle of the cup, y points to the person, the jaws close along x.
"""
import mujoco
import numpy as np

from assistive_mujoco.envs.agents.sleeve import CLOTH_CONTACT_BIT
from tools.limp_arm.scene import TOOL_BIT

BAR, SPREAD, FROM, TO = 0.006, np.radians(34), np.radians(-62), np.radians(28)      # m: the bars' radius; how far each is above or below the middle; where they begin and end round the hand
PIVOT, SPEED, SQUEEZE, LOCK = 0.014, 0.5, 0.9, 8.0                               # m; rad/s; Nm: closing stops at this torque (about 12 N at the bars); Nm: what the closed drive holds
FRICTION = [0.9, 0.01, 0.0001]                                                     # rubber on skin


def cup(r):
    """The cup for a hand of radius ``r``: the next size up."""
    return float(np.ceil((r + 0.001) / 0.005) * 0.005)


def opened(c):
    """How far a jaw turns to let a hand of the cup's size in (rad)."""
    reach = c + 0.022 + c * np.sin(TO)
    return float((c + 0.016 - (c + BAR) * np.cos(TO) * np.cos(SPREAD)) / reach)


def add(spec, body, c, tube, long, touch=True, name='slim', bits=0):
    """Give ``body`` the slim hand with a cup of radius ``c`` at the end of a tube."""
    look = dict(contype=(TOOL_BIT | CLOTH_CONTACT_BIT | bits) if touch else 0, conaffinity=0, friction=FRICTION, condim=4, solref=[0.01, 1], rgba=[0.20, 0.45, 0.80, 1])
    root = -(c + 0.022)
    body.add_geom(name=name + '_tube', type=mujoco.mjtGeom.mjGEOM_CAPSULE, fromto=[0, root - 0.010, 0, 0, root - long, 0], size=[tube, 0, 0], mass=0.45, **{**look, 'friction': [0.3, 0.005, 0.0001]})          # polished: the sleeve slides on it
    for side in (-1, 1):
        j = body.add_body(name='%s_jaw%d' % (name, side > 0), pos=[side * PIVOT, root, 0], gravcomp=1.0)
        q = j.add_joint(name='%s_jaw%d' % (name, side > 0), type=mujoco.mjtJoint.mjJNT_HINGE, axis=[0, 0, -side], range=[-0.6, 0.9])
        q.armature, q.damping = 0.002, [0.02, 0, 0]
        for up in (-1, 1):
            p = [np.array([side * PIVOT, root, up * 0.006])] + [np.array([side * (c + BAR) * np.cos(a) * np.cos(SPREAD), (c + BAR) * np.sin(a), up * (c + BAR) * np.cos(a) * np.sin(SPREAD)]) for a in np.linspace(FROM, TO, 5)]
            for i, (a, b) in enumerate(zip(p, p[1:])):
                j.add_geom(name='%s_bar%d%d%d' % (name, side > 0, up > 0, i), type=mujoco.mjtGeom.mjGEOM_CAPSULE, fromto=[*(a - [side * PIVOT, root, 0]), *(b - [side * PIVOT, root, 0])], size=[BAR, 0, 0], mass=0.010, **look)
        a = spec.add_actuator(name='%s_jaw%d' % (name, side > 0), trntype=mujoco.mjtTrn.mjTRN_JOINT, target=q.name)
        a.set_to_position(kp=60.0, kv=1.0)
        a.forcelimited, a.forcerange = True, [-LOCK, LOCK]
    e = spec.add_equality(name=name + '_jaws', type=mujoco.mjtEq.mjEQ_JOINT, name1=name + '_jaw0', name2=name + '_jaw1')      # one motor for both
    e.data[:5] = [0, 1, 0, 0, 0]


class Jaws:
    """The motor of the two jaws: 0 is closed on a hand of the cup's own size, ``wide`` is open."""

    def __init__(self, m, c, name='slim'):
        self.act = [m.actuator('%s_jaw%d' % (name, k)).id for k in (0, 1)]
        self.adr = [int(m.joint('%s_jaw%d' % (name, k)).qposadr[0]) for k in (0, 1)]
        self.wide, self.goal, self.closing, self.locked = opened(c), opened(c), False, False

    def put(self, d):
        d.qpos[self.adr] = self.goal
        d.ctrl[self.act] = self.goal

    def drive(self, d, dt):
        if self.closing:                                              # it closes until it feels the hand, and again whenever that gives; it never gives way itself
            if max(abs(float(d.actuator_force[a])) for a in self.act) > SQUEEZE:
                self.locked = True
            elif self.goal > -0.5:
                self.goal -= (0.2 if self.locked else 1.0) * SPEED * dt
        else:
            self.goal = min(self.wide, self.goal + 0.6 * SPEED * dt, float(np.mean(d.qpos[self.adr])) + 0.004)        # and opens gently
            self.locked = False
        d.ctrl[self.act] = self.goal

    def on_hand(self, d):
        """Closed on something as wide as a hand?"""
        return self.locked and float(np.mean(d.qpos[self.adr])) > -0.22
