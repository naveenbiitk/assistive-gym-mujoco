"""A part of the robot that is close to the person may come closer only slowly, and not closer than a limit (card 428): a velocity damper (Faverjon and Tournassoud 1987).

``aside`` (cards 339, 342) pushes the links away with the movement that leaves the hand where it is. That is not enough where the hand itself takes a link against the person, mostly at the end of the
pull. Here the arm first turns away with the hand on its way; only if that is not enough the hand goes slower or another way.
"""
import os

import mujoco
import numpy as np

SHARE = 0.33                                                             # of the movement that is asked for, the servos make about a third in a step


def switch():
    """ASSISTIVE_LIMITS in the environment: what every method's rule knows of the joints' limits. Nothing or 0: nothing, as before card 487; needed: the repair; 1: card 472's, in every step."""
    x = os.environ.get('ASSISTIVE_LIMITS') or '0'
    if x not in ('0', '1', 'needed'):
        raise ValueError('ASSISTIVE_LIMITS is %r, not 0, 1 or needed' % x)
    return {'0': False, '1': True}.get(x, x)


def damped(u, act, J, slow=0.015, sees=0.08, rate=0.3, turns=60, limits=False):
    """The movement next to ``act`` (-1 to 1 for each joint) in which no link comes closer to the person than ``slow`` (m), and closer only by ``rate`` of what is left to that in a step.
    ``J``: the hand's position Jacobian for the arm's joints. The person is where the robot is told (``u.told_wrong``).
    ``limits``: it also knows how far each joint can still go (``_within_limits``); 'needed': only where it would otherwise count on a joint that cannot go so far, every other step stays bit by bit as it was.
    ``switch``: the same for every method at once (card 487)."""
    limits = limits or switch()
    m, d, dof = u.sim.model, u.sim.data, u.robot_dofadr
    links = [g for g in u.robot_geoms if m.geom_contype[g] and m.body_weldid[m.geom_bodyid[g]]]          # the gripper too: when the sleeve comes off it is the one that presses most
    H = np.array([g for g in u.human_geoms if m.geom_contype[g] or m.geom_conaffinity[g]])
    wrong = u.__dict__.get('told_wrong')
    wrong, step = np.zeros(3) if wrong is None else wrong, SHARE * u.ACTION_REPEAT * u.ACTION_SCALE * u.action_scale()
    A, b, seg, Jp = [], [], np.zeros(6), np.zeros((3, m.nv))
    d.geom_xpos[H] += wrong
    for g in links:
        for h in H[((d.geom_xpos[H] - d.geom_xpos[g]) ** 2).sum(1) < (m.geom_rbound[H] + m.geom_rbound[g] + sees) ** 2]:
            x = mujoco.mj_geomDistance(m, d, int(g), int(h), sees, seg)
            if x < sees and abs(x) > 1e-6:
                mujoco.mj_jac(m, d, Jp, None, seg[:3], m.geom_bodyid[g])
                A.append((seg[:3] - seg[3:]) / x @ Jp[:, dof] * step)
                b.append(-rate * (x - slow))
    d.geom_xpos[H] -= wrong
    if not A:
        return act
    if limits and limits != 'needed':
        return _within_limits(u, act, J, A, b, step)
    A0, b0 = A, b
    A, b, W = np.array(A), np.array(b), np.linalg.inv(J.T @ J + 0.005 * np.eye(len(act)))                # the hand's movement counts most
    G, push, x = A @ W, np.zeros(len(b)), np.clip(act, -1, 1).astype(float)
    size = np.maximum((G * A).sum(1), 1e-12)
    for _ in range(turns):                                              # Hildreth's method: one limit after the other
        for i in range(len(b)):
            k = max(-push[i], (b[i] - A[i] @ x) / size[i])
            push[i] += k
            x = x + k * G[i]
    x = x / max(1.0, float(np.abs(x).max()))
    if limits:
        low, up = can_go(u, step)
        if (x > up + 1e-6).any() or (x < low - 1e-6).any():
            return _within_limits(u, act, J, A0, b0, step)
    return x


def can_go(u, step):
    """How far each joint can still go in a step, in shares of the largest movement, down (-1 to 0) and up (0 to 1). A servo is told no place past its joint's limit."""
    m, d = u.sim.model, u.sim.data
    j = m.dof_jntid[u.robot_dofadr]
    q, (lo, hi), has = d.qpos[m.jnt_qposadr[j]], m.jnt_range[j].T, m.jnt_limited[j].astype(bool)
    return np.where(has, np.clip((lo - q) * SHARE / step, -1, 0), -1.0), np.where(has, np.clip((hi - q) * SHARE / step, 0, 1), 1.0)


def _within_limits(u, act, J, A, b, step, turns=300):
    """The same with how far each joint can still go (card 472). ``damped`` counts on a joint that stands at its limit to take a finger away; that joint does not move, and what the others do beside it brought the finger into the
    arm (84 N). Where the joints that are left cannot take every link away as fast as asked, no link comes closer: that can always be had, the arm stands still."""
    n, (low, up) = len(act), can_go(u, step)
    A, b, W, x0 = np.array([*A, *np.eye(n), *-np.eye(n)]), np.array(b), np.linalg.inv(J.T @ J + 0.005 * np.eye(n)), np.clip(act, -1, 1).astype(float)
    G = A @ W
    size = np.maximum((G * A).sum(1), 1e-12)
    for asked in (b, np.minimum(b, 0.0)):
        c, push, x = np.concatenate([asked, low, -up]), np.zeros(len(A)), x0.copy()
        for _ in range(turns):                                          # Hildreth's method, as above
            most = 0.0
            for i in range(len(c)):
                k = max(-push[i], (c[i] - A[i] @ x) / size[i])
                push[i] += k
                x = x + k * G[i]
                most = max(most, abs(k) * size[i])
            if most < 1e-4:
                break
        x = np.clip(x, low, up)
        if (A[:len(b)] @ x - asked).min() > -3e-4:                      # m in a step
            return x
    return np.zeros(n)
