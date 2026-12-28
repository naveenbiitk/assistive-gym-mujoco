"""Is the arm really in the sleeve? The benchmark asks two triangles of the sleeve's middle ring and says no when the arm passes
between them, for example when the ring is squashed. Here the whole middle ring counts: the arm's line, shoulder to finger tips, goes
through it or it does not (card 317).

    python -m tools.dressing_path.ring          # checks itself
"""
from contextlib import contextmanager

import numpy as np

from assistive_mujoco.envs.human_params import human_params


def through(loop, line):
    """(net crossings, [(piece, place on it 0-1)]) of a line of points through the surface that spans the loop from its middle."""
    centre, net, at = loop.mean(axis=0), 0, []
    for k, (a, b) in enumerate(zip(line[:-1], line[1:])):
        for p, q in zip(loop, np.roll(loop, -1, axis=0)):
            M = np.array([a - b, p - centre, q - centre]).T
            det = np.linalg.det(M)
            if abs(det) < 1e-15:
                continue
            t, u, v = np.linalg.solve(M, a - centre)
            if 0 <= t < 1 and u >= 0 and v > 0 and u + v <= 1:
                net += int(np.sign(det))
                at.append((k, float(t)))
    return net, at


@contextmanager
def as_told(u):
    """While this lasts, how far the sleeve is up the arm is judged by the arm as the robot is told it (``u.told_wrong``), not by the real one: ``ring_up`` and the benchmark's ``sleeve_state`` (card 414)."""
    from assistive_mujoco.envs.util import sleeve_on_arm
    wrong, was, r = u.__dict__.get('told_wrong'), u.sleeve_state, human_params(u.gender).hand_radius
    if wrong is None:
        yield
        return
    u.judged_wrong = wrong
    try:
        u.sleeve_state = sleeve_on_arm(*u.sleeve.triangle_points(), *(u.sim.data.xpos[i] + wrong for i in (u.shoulder_id, u.elbow_id, u.wrist_id)), r, r, r)
        yield
    finally:
        del u.judged_wrong
        u.sleeve_state = was


def ring_up(u):
    """(share of the upper arm that the sleeve's middle has passed, share by the place where the arm crosses the ring); 0, 0 when the arm does not go through the ring or does so below the elbow."""
    d, s = u.sim.data, u.sleeve
    shoulder, elbow, wrist = (d.xpos[i] + u.__dict__.get('judged_wrong', 0.0) for i in (u.shoulder_id, u.elbow_id, u.wrist_id))
    tip = wrist + (wrist - elbow) / np.linalg.norm(wrist - elbow) * 2 * human_params(u.gender).hand_radius
    ring = s.positions().reshape(-1, 3)[s.RING * s.N_AROUND:(s.RING + 1) * s.N_AROUND]
    net, at = through(ring, np.array([shoulder, elbow, wrist, tip]))
    upper = [t for k, t in at if k == 0]
    if not net or not upper:
        return 0.0, 0.0
    state = u.sleeve_state                                     # the benchmark's own distance, only without its yes or no
    return float(state['distance_along_upperarm'] / state['upperarm_length']), 1 - float(np.mean(upper))


def along_arm(ring, line):
    """How far up the upper arm the ring is, 0 at the elbow to 1 at the shoulder, measured along the arm: where the arm's middle line goes through it. ``line``: shoulder, elbow, wrist, finger tips.
    0 when the arm isn't in it or it is below the elbow. Goes the line through a crumpled ring three times, the middle one counts (card 531)."""
    net, at = through(ring, line)
    if not net:
        return 0.0
    k, t = sorted(at)[len(at) // 2]
    return 1 - t if k == 0 else 0.0


def up_the_arm(u):
    """What the paper scores (card 531): :func:`along_arm` of the sleeve's middle ring, on the real arm with this person's own hand. ``ring_up`` takes the straight distance from the elbow to the
    ring's middle, which is up to 5 points more for a ring that hangs; it stays what the methods see, because they were made with it."""
    from tools.firm_contacts.crossing import Arm
    d, s = u.sim.data, u.sleeve
    ring = s.positions().reshape(-1, 3)[s.RING * s.N_AROUND:(s.RING + 1) * s.N_AROUND]
    tip, wrist, elbow, shoulder = Arm(u.sim.model).line(d)[:4]
    return along_arm(ring, np.array([shoulder, elbow, wrist, tip]))


if __name__ == '__main__':
    w = np.linspace(0, 2 * np.pi, 12, endpoint=False)
    ring = np.array([np.cos(w), 0 * w, np.sin(w)]).T
    line = np.array([[0.1, 2.0, 0.1], [0.1, -2.0, 0.1], [0.1, -4.0, 0.1]])
    assert abs(through(ring, line)[0]) == 1 and through(ring, line)[1] == [(0, 0.5)]
    assert through(ring, line + [1.5, 0, 0])[0] == 0           # beside the ring
    flat = ring * [1, 1, 0.12]
    assert abs(through(flat, line - [0, 0, 0.05])[0]) == 1     # a squashed ring still has the arm in it
    back = np.array([[0.1, 2.0, 0.1], [0.1, -2.0, 0.1], [0.3, 2.0, 0.1]])
    assert through(ring, back)[0] == 0                         # in and out again
    print('ok')
