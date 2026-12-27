"""A part of the robot that is close to the person may come closer only slowly, and not closer than a limit (card 428): a velocity damper (Faverjon and Tournassoud 1987).

``aside`` (cards 339, 342) pushes the links away with the movement that leaves the hand where it is. That is not enough where the hand itself takes a link against the person, mostly at the end of the
pull. Here the arm first turns away with the hand on its way; only if that is not enough the hand goes slower or another way.
"""
import os

import mujoco
import numpy as np

SHARE = 0.33                                                             # of the movement that is asked for, the servos make about a third in a step
FREE = 0.001                                                             # m in a step


def switch():
    """ASSISTIVE_LIMITS in the environment: what every method's rule knows of the joints' limits. Nothing or 0: nothing, as before card 487; needed: the repair; 1: card 472's, in every step;
    all: ``needed`` and what card 499 adds: the wheelchair, no link that no joint can take away, and ``when_done``."""
    x = os.environ.get('ASSISTIVE_LIMITS') or '0'
    if x not in ('0', '1', 'needed', 'all'):
        raise ValueError('ASSISTIVE_LIMITS is %r, not 0, 1, needed or all' % x)
    return {'0': False, '1': True}.get(x, x)


def noted():
    """What the note of a result file says: ``switch``, and the parts of ``all`` where somebody has set them one by one (limits_run.py)."""
    return ', '.join([str(switch()), *('%s=%s' % (k[10:].lower(), os.environ[k]) for k in ('ASSISTIVE_CHAIR', 'ASSISTIVE_FREE', 'ASSISTIVE_DONE') if os.environ.get(k))])


def damped(u, act, J, slow=0.015, sees=0.08, rate=0.3, turns=60, limits=False, chair=False):
    """The movement next to ``act`` (-1 to 1 for each joint) in which no link comes closer to the person than ``slow`` (m), and closer only by ``rate`` of what is left to that in a step.
    ``J``: the hand's position Jacobian for the arm's joints. The person is where the robot is told (``u.told_wrong``).
    ``limits``: it also knows how far each joint can still go (``_within_limits``); 'needed': only where it would otherwise count on a joint that cannot go so far, every other step stays bit by bit as it was.
    ``switch``: the same for every method at once (cards 487 and 499).
    ``chair`` or ``ASSISTIVE_CHAIR=needed``: it also knows the person's wheelchair (``_chair``, card 499), only where its answer would take a link into it, every other step stays bit by bit as it was.
    ``ASSISTIVE_FREE`` (m): a link that all joints together cannot take away by this much in a step is left out: the rule turned the whole arm for it and took the sleeve off again (card 499)."""
    asked = switch()
    everything = asked == 'all'
    limits, chair = limits or ('needed' if everything else asked), chair or everything or os.environ.get('ASSISTIVE_CHAIR', '')
    free = float(os.environ.get('ASSISTIVE_FREE') or (FREE if everything else 0))
    u.asked_the_rule = u.iteration, slow                                # ``when_done``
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
                a = (seg[:3] - seg[3:]) / x @ Jp[:, dof] * step
                if free and np.abs(a).sum() < free:
                    continue
                A.append(a)
                b.append(-rate * (x - slow))
    d.geom_xpos[H] -= wrong
    if not A:
        return act
    beside = _chair(u, links, step) if chair else ([], [])

    def round_it(x):                                                    # an answer that takes a link into the wheelchair: the same question again, with the chair in it
        if not beside[0] or (np.array(beside[0]) @ x - beside[1]).min() > -3e-4:
            return x
        return _within_limits(u, act, J, [*A0, *beside[0]], [*b0, *beside[1]], step)
    A0, b0 = A, b
    if limits and limits != 'needed':
        return round_it(_within_limits(u, act, J, A, b, step))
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
            return round_it(_within_limits(u, act, J, A0, b0, step))
    return round_it(x)


def _chair(u, links, step, sees=0.05, gap=0.005, rate=0.3):
    """What the links may do beside the wheelchair the person sits in: come closer than ``gap`` (m) never, and only slowly before; nobody has to leave it. Without this the rule sent a link through the chair to
    take the next one off the person's arm; the chair held it, the motors pushed with all they had, and the arm between them stayed pressed with up to 66 N. The chair does not move and the robot stands
    beside it: where it is is known, not measured 2 cm wrong as the person is."""
    m, d, dof = u.sim.model, u.sim.data, u.robot_dofadr
    C = [g for g in range(m.ngeom) if m.geom_contype[g] and m.geom(g).name.startswith('furniture/wheelchair')] if 'chair_geoms' not in u.__dict__ or u.chair_geoms[0] is not m else u.chair_geoms[1]
    u.chair_geoms, C, A, b, seg, Jp = (m, C), np.array(C, int), [], [], np.zeros(6), np.zeros((3, m.nv))
    for g in links if len(C) else ():
        for h in C[((d.geom_xpos[C] - d.geom_xpos[g]) ** 2).sum(1) < (m.geom_rbound[C] + m.geom_rbound[g] + sees) ** 2]:
            x = mujoco.mj_geomDistance(m, d, int(g), int(h), sees, seg)
            if x < sees and abs(x) > 1e-6:
                mujoco.mj_jac(m, d, Jp, None, seg[:3], m.geom_bodyid[g])
                a = (seg[:3] - seg[3:]) / x @ Jp[:, dof] * step
                if np.abs(a).sum() > 1e-4:                              # a link that no joint moves
                    A.append(a)
                    b.append(-rate * max(x - gap, 0.0))
    return A, b


def kept():
    """Whether a method that is done keeps the rule."""
    return switch() == 'all' or bool(os.environ.get('ASSISTIVE_DONE'))


def when_done(u, act):
    """A method that has the rule keeps it when it is done and stands still (card 499): the person's arm goes on moving and came to rest on the robot. ``act`` as it is while the method asks the rule by itself."""
    asked = u.__dict__.get('asked_the_rule')
    if asked is None or asked[0] == u.iteration or np.any(act):
        return act
    J = np.zeros((3, u.sim.model.nv))
    mujoco.mj_jacSite(u.sim.model, u.sim.data, J, None, u.ee_site)
    x = damped(u, np.zeros(len(act)), J[:, u.robot_dofadr], asked[1])
    return np.asarray(x, np.float32)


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
