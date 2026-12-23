"""Do person, mattress and sheet behave believably? (card #379)

    python check.py            the person lies still; a log is rolled by the sheet and the pull compared with the sum by hand
"""
import math

import mujoco
import numpy as np

from foam import MMHG, Foam, Skin
from sheet import Sheet


def lie(**who):
    """The person lies still: is the weight carried, how deep do they sink, how large and how hard is the contact?"""
    from scene import Bed
    b = Bed(who)
    b.run(4.0)
    w = 9.81 * float(b.m.body_mass[np.array([b.m.body(k).name.startswith('human/') for k in range(b.m.nbody)])].sum())
    p, area = b.press, b.skin.area
    up = b.mattress.total[2] + b.pillow.total[2]
    x = b.skin.x[np.isin(b.skin.part, ('hips',))]
    return dict(weight=w, carried=float(up), sinks=100 * float(0.70 - x[:, 2].min()), hardest=float(p.max() / MMHG), contact=float(1e4 * area[p > MMHG].sum()), mean=float((p * area).sum() / area[p > MMHG].sum() / MMHG),
                sacrum=float(p[b.sacrum].mean() / MMHG))


def log(angle=30.0, weight=40.0, r=0.15, off=0.06):
    """A log whose weight lies ``off`` metres below its middle line is rolled by the sheet, pulled straight up at its side, and held at ``angle``. By hand: the pull has the lever ``r`` about the line
    where the log touches the bed, the weight has ``off * sin(angle)``. Returns (pull in the simulation, pull by hand), N."""
    dt, bed = 0.002, 0.5
    m = mujoco.MjModel.from_xml_string('''<mujoco><option timestep="%g" integrator="implicitfast"/><worldbody>
<body name="log" pos="0 0 %g"><freejoint/><geom name="log" type="capsule" size="%g .3" euler="90 0 0" contype="0" conaffinity="0"/><inertial pos="0 0 %g" mass="%g" diaginertia="1 .4 1"/></body>
<body name="rod" pos="%g 0 %g" gravcomp="1"><freejoint/><geom type="capsule" size=".01 .3" euler="90 0 0" mass="1" contype="0" conaffinity="0"/></body></worldbody></mujoco>''' % (dt, bed + r, r, -off, weight, -r, bed + 0.35))
    d = mujoco.MjData(m)
    mujoco.mj_forward(m, d)
    skin = Skin(m, d, [m.geom('log').id])
    skin.part = np.full(skin.n, 'log')
    foam = Foam('flat', [2, 2, bed], 2e6, 0.8, 0.15, lag=1.0)          # hard, so that it touches in a line
    b, q, v = m.body('log').id, m.jnt_qposadr[1], m.jnt_dofadr[1]
    sheet, z, pull = None, bed + 0.35, []
    for k in range(int(12 / dt)):
        d.xfrc_applied[:] = 0
        skin.move(d)
        foam.act(m, d, skin)
        x = d.xpos[b]
        d.xfrc_applied[b, [0, 1, 2]] -= 30 * d.cvel[b, 3:]
        d.xfrc_applied[b, 3:] -= 6 * d.cvel[b, :3]                     # calms the rocking; nothing moves when it is read
        if sheet is None and k * dt > 0.5:
            sheet = Sheet(m, skin, m.body('rod').id, 0.3, -0.3, 0.3, mu=0.9)
            sheet.lay(d, foam.p, 0.0)
        a = math.degrees(math.atan2(d.xmat[b].reshape(3, 3)[2, 0], d.xmat[b].reshape(3, 3)[2, 2])) * -1
        if sheet is not None:
            f = sheet.act(d, foam.p)
            z += np.clip(0.02 * (angle - a), -0.05, 0.05) * dt
            if k * dt > 11:
                pull.append(np.linalg.norm(f))
        d.qpos[q:q + 7], d.qvel[v:v + 6] = [x[0] - r, 0, z, 1, 0, 0, 0], 0      # straight above the log's side
        mujoco.mj_step(m, d)
    return float(np.mean(pull)), weight * 9.81 * off * math.sin(math.radians(a)) / r, a


def creep(share, seconds=60.0, mu=0.6):
    """The wedge on the mattress, loaded with 200 N, pushed sideways with ``share`` of what friction can hold. Returns how far it moves after the first seconds, m (it stops looking at half a metre)."""
    import wedge as W
    s = mujoco.MjSpec.from_string('<mujoco><option timestep="0.002" integrator="implicitfast"/><worldbody/></mujoco>')
    W.add_wedge(s, [0, 0, 0.5])
    m = s.compile()
    d = mujoco.MjData(m)
    _, sole = W.bind(m)
    bed, b = Foam('flat', [1, 1, 0.5], 100e3, mu, 0.15, lag=1.0), m.body('wedge').id
    weight = 200 + 9.81 * 5.0 * 0.3
    x = 0.0
    for k in range(int(seconds / 0.002)):
        d.xfrc_applied[:] = 0
        sole.move(d)
        bed.act(m, d, sole)
        d.xfrc_applied[b, 2] -= 200
        if k * 0.002 > 2:
            d.xfrc_applied[b, 0] += share * mu * weight
            d.xfrc_applied[b, 4] -= share * mu * weight * (d.xipos[b, 2] - 0.5)       # pushed at its foot, so that it does not tip
        mujoco.mj_step(m, d)
        if k == int(min(5, seconds / 2) / 0.002):
            x = d.xpos[b, 0]
        if d.xpos[b, 0] > 0.5:                                         # gone
            break
    return float(d.xpos[b, 0] - x)


if __name__ == '__main__':
    for a in (0.5, 0.9, 1.1):
        print('wedge pushed with %.1f of what friction holds: moves %.4f m in a minute' % (a, creep(a)))
    print('lying still, 78 kg:', {k: round(v, 1) for k, v in lie().items()})
    for t in (15, 30, 45):
        print('log rolled to %.0f degrees: pull %.1f N, by hand %.1f N' % (t, *log(t)[:2]))
