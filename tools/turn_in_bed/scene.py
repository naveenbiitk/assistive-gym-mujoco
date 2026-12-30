"""Bed, mattress, pillow, wedge and person in one scene, and what is measured (card #379). MuJoCo 4.2.0 only.

The person lies on the back, head towards +y, right side towards -x, where the robots are. ``tilt``: 0 on the back, 90 degrees on the left side."""
import math
import os

import mujoco
import numpy as np

import person as P
from foam import MMHG, Foam
from person import PREFIX

assert mujoco.__version__ == '4.2.0', 'this experiment is for MuJoCo 4.2.0 only, not %s' % mujoco.__version__

BED, WIDE, LONG, THICK = 0.70, 0.45, 1.05, 0.15                        # height of the mattress, half width, half length, thickness of the foam, m
DT = float(os.environ.get('TURN_DT', 0.002))                          # s; the checks halve it
IMPRATIO = float(os.environ.get('TURN_IMPRATIO', 1))                    # a check: 100 makes MuJoCo's own contacts hold instead of creep (card #381). Mattress, wedge and sheet have their own friction
STIR = dict(hip=6.0, waist=6.0, knee=4.0, shoulder=2.5, elbow=1.5, pecs=2.0)  # Nm: a person who stirs, one standard deviation
SACRUM = 0.055                                                         # m: the sacrum's skin is within this of the middle line, at the height of the buttocks


class Bed:
    """``who``: a dict from ``person.draw``. Subclasses add tools (``tools``, ``bind``) and move them (``control``)."""

    def __init__(self, who=None):
        self.who = {**P.USUAL, **(who or {})}
        s = mujoco.MjSpec.from_string('''<mujoco><compiler angle="radian"/><option timestep="%g" integrator="implicitfast" solver="Newton" iterations="%d" cone="elliptic" impratio="%g"/>
<visual><global offwidth="1280" offheight="960"/><headlight ambient=".5 .5 .5" diffuse=".4 .4 .4" specular="0 0 0"/><map znear=".01"/></visual>
<asset><texture name="sky" type="skybox" builtin="gradient" rgb1=".95 .97 .99" rgb2=".84 .89 .94" width="128" height="128"/></asset>
<worldbody><light pos="-1 -2 3" dir=".2 .4 -1" diffuse=".5 .5 .5"/>
<geom name="floor" type="plane" size="4 4 .1" rgba=".87 .89 .91 1" contype="4" conaffinity="4"/>
<geom name="mattress" type="box" pos="0 0 %g" size="%g %g %g" rgba=".93 .94 .97 1" contype="0" conaffinity="0"/>
<geom name="frame" type="box" pos="0 0 %g" size="%g %g .04" rgba=".62 .66 .72 1" contype="4" conaffinity="4"/>
</worldbody></mujoco>''' % (DT, 20 if IMPRATIO == 1 else 100, IMPRATIO, BED - THICK / 2, WIDE, LONG, THICK / 2, BED - THICK - 0.04, WIDE, LONG))
        self.spec = s
        self.names = P.add_person(s, self.who)
        self.tools(s)
        self.m = m = s.compile()
        self.d = d = mujoco.MjData(m)
        q = np.zeros(4)
        self.root = m.body(PREFIX + 'chest').id
        self.hips = m.body(PREFIX + 'hips').id
        self.adr = {n: m.joint(PREFIX + n).qposadr[0] for n in self.names}
        self.dof = {n: m.joint(PREFIX + n).dofadr[0] for n in self.names}
        base = m.joint(PREFIX + 'base').qposadr[0]
        self.base = base
        mujoco.mj_forward(m, d)
        self.skin = P.skin_of(m, d)
        self.trunk = P.Trunk(m, self.who['stiff'])
        self.mass = float(m.body_subtreemass[self.root])
        w = self.who
        mu = w['mu']
        self.mattress = Foam('flat', [WIDE, LONG, BED], w['mattress'], mu, THICK)
        self.pil = [w['x'], LONG - 0.28, 0.30, 0.17, BED - 0.01, w['pillow']]
        self.pillow = Foam('pillow', self.pil, 25e3, mu, w['pillow'] + 0.03)
        a = np.zeros(4)
        mujoco.mju_euler2Quat(a, np.array([-math.pi / 2, 0, 0]), 'xyz')
        mujoco.mju_axisAngle2Quat(q, np.array([0, 0, 1.0]), w['yaw'])
        r = np.zeros(4)
        mujoco.mju_mulQuat(r, q, a)
        d.qpos[base + 3:base + 7] = r
        d.qpos[base:base + 3] = [w['x'], 0.0, BED + 0.13 * w['trunk']]
        self.pose()
        mujoco.mj_kinematics(m, d)
        head = d.xpos[m.body(PREFIX + 'head').id][1] + 0.1             # the head's middle; the head end of the bed is 25 cm further
        shift = LONG - 0.28 - head
        d.qpos[base + 1] += shift
        self.sacrum = self.find_sacrum()
        self.bind()
        mujoco.mj_forward(m, d)
        self.noise = np.random.default_rng(w['seed'])
        self.steps, self.why, self.stage = 0, '', ''
        self.stir, self.moves = 0.0, np.random.default_rng(w['seed'] + 1)     # how much the person moves by themselves; ``restless`` people always do
        self.shove, self.wish = np.zeros(m.nv), np.zeros(len(self.names))
        self.big = np.array([next((v for k, v in STIR.items() if k in n), 0.5) for n in self.names])
        self.dofs = np.array([self.dof[n] for n in self.names])
        self.press = np.zeros(self.skin.n)
        self.start()
        mujoco.mj_forward(m, d)

    # what subclasses fill in
    def tools(self, s):
        pass

    def bind(self):
        pass

    def start(self):
        pass

    def control(self):
        """Before every step: move the tools; add their forces."""

    def pose(self):
        """How the person lies: legs a little apart, arms beside the body (limp arms do not stay on this round, hard belly), a stiff person with bent hips and knees."""
        w, q = self.who, dict.fromkeys(self.names, 0.0)
        for side, s in (('right', 1), ('left', -1)):
            q['j_%s_hip_y' % side] = 0.10 * s
            q['j_%s_hip_z' % side] = -0.2 * s
            if w.get('bent'):
                q['j_%s_hip_x' % side], q['j_%s_knee' % side] = -w['bent'], 1.6 * w['bent']
                q['j_%s_hip_y' % side], q['j_%s_hip_z' % side] = 0.05 * s, 0.0
            q['j_%s_shoulder_x' % side], q['j_%s_shoulder_y' % side], q['j_%s_elbow' % side] = w[side + '_arm'] * s, 0.05, w['elbows']      # beside the body, more or less far away
        self.start_pose = q
        for n, v in q.items():
            lo, hi = self.m.jnt_range[self.m.joint(PREFIX + n).id]
            v = float(np.clip(v, lo, hi))
            self.d.qpos[self.adr[n]] = v
            if w.get('bent') and ('hip' in n or 'knee' in n):          # contracted: this is where these joints rest
                self.m.qpos_spring[self.adr[n]] = v

    def find_sacrum(self):
        """Skin over the sacrum: in the middle of the back, from the buttocks' height up to the waist."""
        s, d, m = self.skin, self.d, self.m
        at = s.at[(s.body == self.hips)]
        i = np.flatnonzero(s.body == self.hips)
        z = d.xpos[self.hips]
        hip = m.body_pos[m.body(PREFIX + 'right_thigh').id][2]          # the hip joints' height in the frame of the hips
        k = (np.abs(at[:, 0]) < SACRUM) & (s.out[i, 1] > 0.3) & (at[:, 2] > hip - 0.03) & (at[:, 2] < hip + 0.09)
        return i[k]

    # ------------------------------------------------------------- one step
    def step(self):
        m, d = self.m, self.d
        d.xfrc_applied[:] = 0
        self.steps += 1
        most = max(self.stir, self.who['restless'])
        if most > 0:                                                   # every half second another way, changing over smoothly
            if self.steps % round(0.5 / DT) == 1:
                self.wish = self.moves.normal(size=len(self.names)) * self.big
            self.shove[self.dofs] += (most * self.wish - self.shove[self.dofs]) * DT / 0.1
        elif self.shove.any():
            self.shove *= 1 - DT / 0.1
        d.qfrc_applied[:] = self.shove
        self.trunk.act(d)
        self.skin.move(d)
        self.press[:] = 0
        self.touch(self.mattress)
        self.touch(self.pillow)
        self.control()
        t = d.time
        mujoco.mj_step(m, d)
        if d.time <= t or not np.isfinite(d.qpos).all():
            self.why = 'unstable'
            return False
        return True

    def touch(self, foam):
        """The person's skin feels this foam."""
        foam.act(self.m, self.d, self.skin)
        np.maximum(self.press, foam.p, out=self.press)
        return foam.total

    def run(self, seconds, watch=None, every=50):
        for k in range(int(round(seconds / DT))):
            if not self.step():
                return False
            if watch is not None and k % every == 0:
                watch(self)
        return True

    # ------------------------------------------------------------- what is measured
    def tilt_of(self, body):
        """Turned towards the left side, degrees: how the body's left-right line stands to the horizontal."""
        R = self.d.xmat[body].reshape(3, 3)
        return math.degrees(math.atan2(-R[2, 0], -R[2, 1]))

    @property
    def tilt(self):
        return self.tilt_of(self.root)

    @property
    def tilt_hips(self):
        return self.tilt_of(self.hips)

    def angle(self, n):
        return math.degrees(self.d.qpos[self.adr[n]])

    def load(self, foam, parts=None):
        """Upward force (N) of a foam on some parts of the body."""
        return float(foam.total[2] if parts is None else foam.on(np.isin(self.skin.part, list(parts)))[2])
