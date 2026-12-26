"""Checks the tape tabs (card 356): the brief is put on, then the finger takes the right tab again and pulls it off, along the waist, or off and on again.

    python -m tools.brief.peel
"""
import copy

import mujoco
import numpy as np

from tools.brief.scene import draw
from tools.brief.taped import FINGER, TAB, Outline, Taped, put_on, size_for


def worn(person=1):
    who = draw(person)
    who['apart'] = 3 + 0.6 * who['apart']
    s = Taped(who)
    s = Taped(who, size_for(Outline(s, s.hips[2] + 0.07).long / 2))
    if not put_on(s, {}):
        raise SystemExit('not put on: %s, %s' % (s.stage, s.why))
    return s


def take(s):
    """The finger takes the right tab where it is."""
    m, d, b, e = s.m, s.d, s.tab[0], s.hold[2][0]
    R = d.xmat[b].reshape(3, 3).copy()
    place, back, rel, q = d.xpos[b] + R @ [0.024, 0, -TAB[2] - FINGER], np.zeros(4), np.zeros(3), np.zeros(4)
    d.mocap_pos[2] = place
    mujoco.mju_negQuat(back, d.mocap_quat[2])
    mujoco.mju_rotVecQuat(rel, d.xpos[b] - place, back)
    mujoco.mju_mulQuat(q, back, d.xquat[b])
    m.eq_data[e, :10] = [0, 0, 0, *rel, *q]
    d.eq_active[e] = True
    return place, R


def pull(s, a, b, seconds, log, turn=None):
    """The finger goes from ``a`` to ``b``, turning about the tab's short axis; ``log`` gets (mm, N in the hand, patches left) at each change."""
    m, d, n, q0 = s.m, s.d, int(seconds / s.m.opt.timestep), s.d.mocap_quat[2].copy()
    was = s.closed(0)
    for k in range(n):
        u = (k + 1) / n
        d.mocap_pos[2] = a + (b - a) * u
        if turn is not None:
            q = np.zeros(4)
            mujoco.mju_axisAngle2Quat(q, turn, u)
            p = np.zeros(4)
            mujoco.mju_mulQuat(p, q, q0)
            d.mocap_quat[2] = p
        mujoco.mj_step(m, d)
        s.grips_and_tabs(s.forces()[1])
        f = float(np.linalg.norm(s.pull[2]))
        s.most = max(s.most, f)
        if s.closed(0) != was:
            was = s.closed(0)
            log.append((round(1000 * float(np.linalg.norm(d.mocap_pos[2] - a))), round(f, 1), was))


def main():
    s = worn()
    m0, d0, stuck = copy.copy(s.m), copy.copy(s.d), s.stuck.copy()
    print('worn, patches right and left', stuck.sum(axis=1))
    for name in ('straight off', 'off by the free end', 'back along the waist', 'half off and on again'):
        s.m, s.d, s.stuck, s.most, log = copy.copy(m0), copy.copy(d0), stuck.copy(), 0.0, []
        s.pull[:] = 0
        a, R = take(s)
        way = {'straight off': -0.10 * R[:, 2], 'off by the free end': -0.07 * R[:, 2], 'back along the waist': -0.10 * R[:, 0], 'half off and on again': -0.05 * R[:, 2]}[name]
        pull(s, a, a + way, 4.0, log, R[:, 1] if 'end' in name else None)
        print('%s: (mm, N in the hand, patches left) %s; most in the hand %.1f N; left at the end: right %d, left %d' % (name, log, s.most, s.closed(0), s.closed(1)))
        if 'again' in name:
            s.landing, log = 0, []
            pull(s, a + way, a + 0.004 * R[:, 2], 3.0, log)
            print('   pressed on again: %s; patches %d' % (log, s.closed(0)))


if __name__ == '__main__':
    main()
