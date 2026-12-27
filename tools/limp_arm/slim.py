"""The slim hand (card #369): long and thin enough to go through a sleeve, with a wrist joint of its own and two jaws that close round a person's hand and hold it without
squeezing.

Each jaw is two curved bars. Closed, they reach a little behind the widest part of the hand, so it cannot slip out, and the drive does not give way backwards (a worm gear), so
it only presses as hard as the hand pulls. The cups come in steps of 5 mm. The cup's frame: the origin is its middle, y points to the person,
the jaws close along x, and the wrist joint turns about x.
"""
import mujoco
import numpy as np

from assistive_mujoco.envs.agents.sleeve import CLOTH_CONTACT_BIT
from tools.limp_arm.scene import PREFIX, TOOL_BIT

BAR, SPREAD, FROM, TO = 0.006, np.radians(34), np.radians(-62), np.radians(40)      # m: the bars' radius; how far each is above or below the middle; where they begin and end round the hand
PIVOT, SPEED, SQUEEZE, LOCK = 0.014, 0.5, (0.6, 1.5), 15.0                              # m; rad/s; Nm: it closes with the first of these (about 8 N at the bars) and holds on with the second; Nm: what the closed drive holds
ROOT, WRIST = 0.022, np.radians(110)                                               # m: from the cup's edge back to the wrist joint; how far that bends
FRICTION = [0.9, 0.01, 0.0001]                                                     # rubber on skin
CUFF = 0.0                                                                         # m: how far each bar goes on along the forearm behind the hand, so that the arm lies in a cuff (card #442), 0: not


def cup(r):
    """The cup for a hand of radius ``r``: the next size up."""
    return float(np.ceil((r + 0.001) / 0.005) * 0.005)


def opened(c):
    """How far a jaw turns to let a hand of the cup's size in (rad)."""
    reach = c + ROOT + c * np.sin(TO)
    return float((c + 0.016 - (c + BAR) * np.cos(TO) * np.cos(SPREAD)) / reach)


def add(spec, body, c, tube, long, touch=True, name='slim', bits=0):
    """Give ``body`` the slim hand: its origin is the hand's own wrist joint, the tube goes back from there along -y, and the cup of radius ``c`` sits in front of it, on the
    joint, which bends it up and down (about x)."""
    look = dict(contype=(TOOL_BIT | CLOTH_CONTACT_BIT | bits) if touch else 0, conaffinity=0, friction=FRICTION, condim=4, solref=[0.01, 1], rgba=[0.20, 0.45, 0.80, 1])
    body.add_geom(name=name + '_tube', type=mujoco.mjtGeom.mjGEOM_CAPSULE, fromto=[0, 0, 0, 0, -long, 0], size=[tube, 0, 0], mass=0.45, **{**look, 'friction': [0.3, 0.005, 0.0001]})   # polished: the sleeve slides on it
    root = -(c + ROOT)
    cup = body.add_body(name=name + '_cup', pos=[0, -root, 0], gravcomp=1.0)
    w = cup.add_joint(name=name + '_wrist', type=mujoco.mjtJoint.mjJNT_HINGE, axis=[1, 0, 0], pos=[0, root, 0], range=[-WRIST, WRIST])
    w.armature, w.damping = 0.005, [0.05, 0, 0]
    a = spec.add_actuator(name=name + '_wrist', trntype=mujoco.mjtTrn.mjTRN_JOINT, target=w.name)
    a.set_to_position(kp=200.0, kv=3.0)
    a.forcelimited, a.forcerange = True, [-LOCK, LOCK]
    cup.add_geom(name=name + '_palm', type=mujoco.mjtGeom.mjGEOM_BOX, pos=[0, root + 0.004, 0], size=[0.018, 0.006, 0.010], mass=0.05, **look)
    for side in (-1, 1):
        j = cup.add_body(name='%s_jaw%d' % (name, side > 0), pos=[side * PIVOT, root, 0], gravcomp=1.0)
        q = j.add_joint(name='%s_jaw%d' % (name, side > 0), type=mujoco.mjtJoint.mjJNT_HINGE, axis=[0, 0, -side], range=[-0.6, 0.9])
        q.armature, q.damping = 0.002, [0.02, 0, 0]
        for up in (-1, 1):
            p = [np.array([side * PIVOT, root, up * 0.006])] + [np.array([side * (c + BAR) * np.cos(a) * np.cos(SPREAD), (c + BAR) * np.sin(a), up * (c + BAR) * np.cos(a) * np.sin(SPREAD)]) for a in np.linspace(FROM, TO, 5)]
            if CUFF:
                near, y = float(spec.geom(PREFIX + 'left_forearm').size[0]) + BAR + 0.002, (c + BAR) * np.sin(TO) + 0.015
                p += [np.array([side * near * np.cos(SPREAD), y + k, up * near * np.sin(SPREAD)]) for k in (0.0, CUFF)]
            for i, (a, b) in enumerate(zip(p, p[1:])):
                j.add_geom(name='%s_bar%d%d%d' % (name, side > 0, up > 0, i), type=mujoco.mjtGeom.mjGEOM_CAPSULE, fromto=[*(a - [side * PIVOT, root, 0]), *(b - [side * PIVOT, root, 0])], size=[BAR, 0, 0], mass=0.010, **look)
        a = spec.add_actuator(name='%s_jaw%d' % (name, side > 0), trntype=mujoco.mjtTrn.mjTRN_JOINT, target=q.name)
        a.set_to_position(kp=300.0, kv=2.0)
        a.forcelimited, a.forcerange = True, [-LOCK, LOCK]
    e = spec.add_equality(name=name + '_jaws', type=mujoco.mjtEq.mjEQ_JOINT, name1=name + '_jaw0', name2=name + '_jaw1')      # one motor for both
    e.data[:5] = [0, 1, 0, 0, 0]


class Jaws:
    """The motor of the two jaws: 0 is closed on a hand of the cup's own size, ``wide`` is open."""

    def __init__(self, m, c, name='slim'):
        self.act = [m.actuator('%s_jaw%d' % (name, k)).id for k in (0, 1)]
        self.wact, self.wadr, self.bent, self.want = m.actuator(name + '_wrist').id, int(m.joint(name + '_wrist').qposadr[0]), 0.0, 0.0      # its wrist: commanded now, and wanted
        self.adr = [int(m.joint('%s_jaw%d' % (name, k)).qposadr[0]) for k in (0, 1)]
        self.rest = False
        self.wide, self.goal, self.closing, self.locked, self.felt, self.mark, self.hard = opened(c), opened(c), False, False, 0.0, 9.0, SQUEEZE[1]

    def put(self, d):
        d.qpos[self.adr] = self.goal
        d.ctrl[self.act] = self.goal
        self.bent = d.qpos[self.wadr] = d.ctrl[self.wact] = self.want

    def bend(self, m, most):
        """The gripper's wrist joint turns with at most this torque (Nm): weakly until it holds the hand, so that the bars cannot be pressed into anything."""
        m.actuator_forcerange[self.wact] = -most, most

    def drive(self, d, dt):
        self.bent += min(1.5 * dt, max(-1.5 * dt, min(WRIST - 0.03, max(0.03 - WRIST, self.want)) - self.bent))
        d.ctrl[self.wact] = self.bent
        if self.closing and self.rest:                                # the hand is held another way meanwhile (card #405's ``fuse``), so that the bars feel nothing: the motor stays where it is (card #469)
            pass
        elif self.closing:                                            # it closes until it comes no further on either side of the hand, and again whenever that gives; it never gives way
            if max(abs(float(d.actuator_force[a])) for a in self.act) < (self.hard if self.locked else SQUEEZE[0]) and self.goal > -0.5:
                self.goal -= (0.2 if self.locked else 1.0) * SPEED * dt
            self.mark, self.felt = (self.goal, 0.0) if self.goal < self.mark - 0.015 else (self.mark, self.felt + dt)
            self.locked = self.locked or self.felt > 0.4
        else:
            self.goal = min(self.wide, self.goal + 0.6 * SPEED * dt, float(np.mean(d.qpos[self.adr])) + 0.0012)        # and opens gently
            self.locked, self.felt, self.mark = False, 0.0, 9.0
        d.ctrl[self.act] = self.goal

    def on_hand(self, d):
        """Closed on something as wide as a hand, and far enough to be round it?"""
        return self.locked and -0.22 < float(np.mean(d.qpos[self.adr])) < 0.14
