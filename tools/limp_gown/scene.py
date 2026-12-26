"""A seated person with one limp arm, one good arm held out, and the whole cotton gown (hub card #405). MuJoCo 4.2.0 only.

The person, the chair, the lap cushion and the limp left arm are card #369's (tools/limp_arm/scene.py). The right arm is good: the person holds it out in front, as in card #425.
The gown and the two tools that carry it are card #425's (tools/cotton_gown). The slim hand that holds the limp arm is already in the gown's left sleeve.
"""
import os
from types import SimpleNamespace

import mujoco
import numpy as np

from assistive_mujoco.core.sim import Simulator
from assistive_mujoco.envs.agents.sleeve import CLOTH_CONTACT_BIT
from assistive_mujoco.envs.human_creation import PREFIX, body_name
from assistive_mujoco.envs.human_params import RIGHT_ARM_JOINTS
from tools.cotton_gown import pattern
from tools.cotton_gown.scene import APART, SIDES, UNDER, OVER, UP, frame_of, quat
from tools.limp_gown.gown import EasyGown
from tools.gown.people import SPREAD
from tools.gown.scene import both_arms

ROOM = 2.45                                                  # the armhole's radius over the arm's that is asked for: a bent elbow needs more than the straight arms of cards #421 and #425 (1.82)
SIZES = ((1.0, 1.2), (1.2, 1.3), (1.4, 1.7))                 # the gown's sizes: armhole times the usual one of 11 cm radius, front times the usual 62 cm
HOLDS = dict(shoulder=(40.0, 4.0), elbow=(20.0, 2.0), wrist=(4.0, 0.3))      # Nm/rad, Nm s/rad: how stiffly the person holds the good arm out
TUBE, BACK, FRONT = 0.018, 0.40, 0.06                        # m: the slim hand's tube, and how much of it lies behind and before the hoop in the stored gown


def good_arm(person):
    """The right arm's joints (rad): stretched out in front and nearly level, each angle up to 8 degrees different from person to person."""
    side, forward, bent = np.array([10.0, 80.0, 15.0]) + np.random.default_rng([405, person]).uniform(-SPREAD, SPREAD, 3)
    q = both_arms(dict(j_left_shoulder_x=np.radians(-side), j_left_shoulder_y=np.radians(-forward), j_left_elbow=np.radians(-bent)))
    return {j: float(q[j]) for j in RIGHT_ARM_JOINTS}


def hold_out(spec, angles):
    """The person holds this arm out: the muscles carry its weight and give way a little when it is pushed."""
    for j, a in angles.items():
        q = spec.joint(PREFIX + j)
        k, c = HOLDS['shoulder' if 'pecs' in j or 'shoulder' in j else 'elbow' if j.endswith('elbow') else 'wrist']
        q.stiffness, q.damping, q.springref = [k, 0, 0], [c, 0, 0], a
        q.range = [min(q.range[0], a - 0.02), max(q.range[1], a + 0.02)]
    for k in ('pecs', 'upperarm', 'forearm', 'hand'):
        spec.body(PREFIX + 'right_' + k).gravcomp = 1.0


def size_for(radius):
    return next((s for s in SIZES if 0.11 * s[0] >= ROOM * radius), SIZES[-1])


class Env:
    """What the gown's script asks of a scene."""

    def __init__(self, scene, gown):
        m = scene.m
        self.gender, self.gown = scene.who['gender'], gown
        self.sim = SimpleNamespace(model=m, data=scene.d, timestep=float(m.opt.timestep), _force=np.zeros(6))
        self.human_geoms = [g for g in range(m.ngeom) if m.geom(g).name.startswith(PREFIX) and m.geom_contype[g]]
        self.sim.flex_contacts = lambda *a: Simulator.flex_contacts(self.sim, *a)


def add_gown(spec, gown):
    """The gown's cloth, the band round the neck, and what the cloth touches."""
    gown.add_cloth(spec)
    gown.add_neck(spec, body_name('neck'))
    for b in spec.bodies:
        if b.name.startswith((PREFIX, 'furniture/')):
            for x in b.geoms:
                if x.contype or x.conaffinity:
                    x.contype |= CLOTH_CONTACT_BIT


FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'on_tube_%g_%g%s.npy')


def threaded(wide, front=None, cuff=0.0, slit=0.0, hook_low=0.02, scoop=0, hook_y=-0.02, seconds=4.0, hang=3.0, step=0.01, report=None):
    """The gown hangs from the two opened tools, and the slim hand's tube goes through the left sleeve: a simulation of its own, as tools/cotton_gown/scene.py's ``unfold``, once for each
    size. Threading the sleeve on the tube is not simulated: while the gown is drawn straight, the tube is there. The middle between the hoops is the origin."""
    f = FILE % (wide, front or wide, ('_cuff%g' % cuff if cuff else '') + ('_slit%g' % slit if slit else '') + ('_hook%g' % hook_low if hook_low != 0.02 else '') + ('_scoop%d' % scoop if scoop else '') + ('_y%g' % hook_y if hook_y != -0.02 else ''))
    if os.path.exists(f):
        return np.load(f).astype(float)
    gown = EasyGown(wide, front, cuff, slit, hook_low=hook_low, scoop=scoop, hook_y=hook_y)
    spec = mujoco.MjSpec()
    spec.option.timestep = step
    gown.add_hands(spec)
    gown.add_cloth(spec)
    mid = np.array([0, 0, 3.0])
    at = mid + [APART / 2, 0, 0]
    spec.worldbody.add_geom(name='tube', type=mujoco.mjtGeom.mjGEOM_CAPSULE, fromto=[*(at + [0, FRONT, 0]), *(at - [0, BACK, 0])], size=[TUBE + 0.002, 0, 0], contype=CLOTH_CONTACT_BIT, conaffinity=0)
    m = spec.compile()
    m.opt.cone, m.opt.impratio = mujoco.mjtCone.mjCONE_ELLIPTIC, 100.0
    gown.bind(SimpleNamespace(model=m, data=mujoco.MjData(m)))
    d, tube = gown.sim.data, m.geom('tube').id
    m.geom_contype[:] = m.geom_conaffinity[:] = 0
    gown.place(gown.vertices + mid + [0, 0, 0.17])
    for s in SIDES:
        gown.put_hand(s, mid + [UP[s] * APART / 2, 0, 0], frame_of(s, np.array([0, 1.0, 0])), jump=True)
    mujoco.mj_forward(m, d)
    first, straight, n = {}, {}, round(seconds / step)
    for s in SIDES:
        for k, q in gown.hold[s].items():
            b = m.eq_obj2id[q]
            first[q] = (d.xmat[b].reshape(3, 3).T @ (d.xpos[gown.vbody[k]] - d.xpos[b]), m.eq_data[q, 3:6].copy())
        p, R = gown.pose(s)
        ring, a = gown.data['armhole_' + s][:, 0].astype(int), 2 * np.pi * np.arange(pattern.AROUND) / pattern.AROUND
        for r in range(1, pattern.RINGS):
            rad = wide * pattern.BASE + (gown.cuff_r - wide * pattern.BASE) * r / (pattern.RINGS - 1)
            for j in range(pattern.AROUND):
                straight[gown.data['sleeve_' + s][r, j]] = p + R @ [rad * np.sin(a[j]), -r / (pattern.RINGS - 1) * pattern.LENGTH, UP[s] * rad * np.cos(a[j])]
            if slit:
                straight[gown.data['edge_' + s][r - 1, 1]] = straight[gown.data['sleeve_' + s][r, 0]]
        for j in range(pattern.AROUND // 2 + UNDER + 1, pattern.AROUND - OVER):
            straight[ring[j]] = p + R @ [gown.r * np.sin(a[j]), 0, UP[s] * gown.r * np.cos(a[j])]
    ks, target = np.array(list(straight)), np.array(list(straight.values()))
    for i in range(n + round(hang / step)):
        if i == n:
            m.geom_contype[tube] = CLOTH_CONTACT_BIT        # the sleeve stands open now: here is the tube, in its middle
        x = min(1.0, 2.0 * i / n)
        pull = x if i < n else max(0.0, 1 - (i - n) * step)
        d.xfrc_applied[gown.vbody[ks], :3] = pull * (2.0 * (target - d.xpos[gown.vbody[ks]]) + [0, 0, 9.81 * gown.mass.mean()])
        for q, (a, b) in first.items():
            m.eq_data[q, 3:6] = a + (b - a) * x
        d.qvel[:] *= 1 - 3 * step
        mujoco.mj_step(m, d)
        if report and i % report == 0:
            print(i, float(np.abs(d.qvel).max()), d.ncon, flush=True)
    out = d.flexvert_xpos[gown.slice].copy() - mid
    np.save(f, out.astype(np.float32))
    return out


if __name__ == '__main__':
    for w in SIZES:
        threaded(*w, report=50)
