"""The robot's arm goes out of the person's way while its hand keeps to its path (cards 339, 342).

Our scripts prescribe only where the hand is: three numbers. An arm with seven joints has four movements left that do not move the hand.
Where a link comes closer to the person than ``room``, this movement takes it away.
"""
import mujoco
import numpy as np


def push(u, room, gain=4.0):
    """Joint movement (rad) that takes the arm's links away from the person where they are closer than ``room`` (m): the push of every
    close pair, as the joints feel it. The hand's own geoms are left out: the hand has to be close.
    ``u.told_wrong`` (m, three numbers), where it is set: the robot takes the person to be so far from where the person is (cards 389, 422)."""
    m, d, dof = u.sim.model, u.sim.data, u.robot_dofadr
    hand, seg, J, dq = m.site_bodyid[u.ee_site], np.zeros(6), np.zeros((3, m.nv)), np.zeros(len(dof))
    links = [g for g in u.robot_geoms if m.geom_contype[g] and m.body_weldid[m.geom_bodyid[g]] not in (0, m.body_weldid[hand])]
    H = np.array([g for g in u.human_geoms if m.geom_contype[g] or m.geom_conaffinity[g]])
    wrong = u.__dict__.get('told_wrong')
    wrong = np.zeros(3) if wrong is None else wrong
    d.geom_xpos[H] += wrong
    for g in links:
        near = H[np.linalg.norm(d.geom_xpos[H] - d.geom_xpos[g], axis=1) < m.geom_rbound[H] + m.geom_rbound[g] + room]
        best, at = room, None
        for h in near:
            x = mujoco.mj_geomDistance(m, d, int(g), int(h), room, seg)
            if x < best:
                best, at = x, seg.copy()
        if at is None:
            continue
        n = (at[:3] - at[3:]) * (1 if best > 0 else -1)
        if np.linalg.norm(n) < 1e-9:
            continue
        mujoco.mj_jac(m, d, J, None, at[:3], m.geom_bodyid[g])
        Jn = (n / np.linalg.norm(n)) @ J[:, dof]
        dq += (room - best) * Jn / (Jn @ Jn + 0.02)
    d.geom_xpos[H] -= wrong
    return gain * dq


def aside(u, act, J, scale, room, behind=0.0, gain=4.0):
    """The action ``act`` for the hand, with the links taken aside. ``J``: the hand's position Jacobian for the arm's joints. The hand comes
    first: the links get what it leaves of the joints' speed, and a joint near its limit does not go further that way.
    When the hand is ``behind`` its goal by more than 4 cm the links push less, at 8 cm not at all: they may have gone to the side from which
    the hand cannot reach."""
    m, dq = u.sim.model, push(u, room, gain)
    if not dq.any():
        return act
    j = m.dof_jntid[u.robot_dofadr]
    q, (lo, hi) = u.sim.data.qpos[m.jnt_qposadr[j]], m.jnt_range[j].T
    can = ~(m.jnt_limited[j].astype(bool) & (((q < lo + 0.1) & (dq < 0)) | ((q > hi - 0.1) & (dq > 0))))
    K, free = J * can, np.where(can, dq, 0.0)
    free = (free - K.T @ np.linalg.solve(K @ K.T + 1e-4 * np.eye(3), K @ free)) / scale
    free *= min(1.0, 0.5 / max(np.abs(free).max(), 1e-9)) * float(np.clip(2 - behind / 0.04, 0, 1))
    left = np.where(free > 0, 1 - act, 1 + act) / np.maximum(np.abs(free), 1e-9)
    return act + free * float(np.clip(left.min(), 0, 1))
