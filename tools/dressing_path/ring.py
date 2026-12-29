"""Is the arm really in the sleeve? The benchmark asks two triangles of the sleeve's middle ring and says no when the arm passes
between them, for example when the ring is squashed. Here the whole middle ring counts: the arm's line, shoulder to finger tips, goes
through it or it does not (card 317).

    python -m tools.dressing_path.ring          # checks itself
"""
from contextlib import contextmanager

import numpy as np

from assistive_mujoco.envs.human_params import human_params


NEAR, OUT = 1e-12, 1e-7                                                 # m: a line this near to an edge counts as on it (rounding is 1e-16); by this share the ring is taken larger, so that a line on the ring itself is in it
ASIDE = 1e-10 * np.array([[0.6123, 0.3571, 0.7054], [-0.4217, 0.8093, 0.4089], [0.7391, -0.5432, 0.3987], [-0.2719, -0.6317, 0.7259]])      # m


def through(loop, line):
    """(net crossings, [(piece, place on it 0-1)]) of a line of points through the surface that spans the loop from its middle: one flat triangle from the middle to every two neighbours on the ring.

    A line that meets the surface exactly in its middle, on an edge between two triangles or with one of its own points belongs to no triangle or to several (card 531: a ring with the arm exactly in its middle counted as not on
    the arm). Then the whole line is moved by a tenth of a nanometre, to where it goes through triangles only: every way through counts once, and a line that only touches the surface and goes back counts with net 0. A line
    exactly on the ring itself is in it. Every other line is taken as it is."""
    loop, line = np.asarray(loop, float), np.asarray(line, float)
    c = loop.mean(axis=0)
    P = (loop - c) * (1 + OUT)
    Q = np.roll(P, -1, axis=0)
    n, long = np.cross(P, Q), np.linalg.norm(P, axis=1)
    flat = np.linalg.norm(n, axis=1)
    whole = flat > 1e-15                                                # m2: two neighbours in one place, or in one line with the middle, are no triangle
    for aside in (0.0, *ASIDE):
        L = line - c + aside
        high = L @ n.T                                                  # every point of the line over every triangle's plane, times |n|
        tie, D = (np.abs(high) <= NEAR * flat)[:, whole].any(), L[1:] - L[:-1]
        S = np.einsum('ki,kpi->kp', np.cross(D, -L[:-1]), P[None] - L[:-1, None])      # on which side of the edge from the middle to each point of the ring; both triangles there read the same number
        off = np.linalg.norm(np.cross(D[:, None], P[None]), axis=-1)
        seen = off > 1e-9 * np.linalg.norm(D, axis=1)[:, None] * long      # an edge along the line has no side
        if not tie and not (seen & (np.abs(S) <= NEAR * off)).any():
            break
    rim = np.einsum('kpi,kpi->kp', np.cross(D[:, None], P[None] - L[:-1, None]), Q[None] - L[:-1, None])      # and of the ring's own edge
    s, r, z = S > 0, rim > 0, -np.roll(S, -1, axis=1) > 0
    K, I = np.nonzero(whole & ((high[:-1] > 0) != (high[1:] > 0)) & (s == r) & (r == z))
    a, b = high[K, I], high[K + 1, I]
    return int(np.sign(a - b).sum()), [(int(k), float(t)) for k, t in zip(K, a / (a - b))]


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
    """How far up the upper arm the middle of the ring is, 0 at the elbow to 1 at the shoulder, measured along the arm (card 531). ``line``: top of the upper arm's round end, shoulder, elbow, wrist,
    finger tips. 0 when the arm doesn't go through the ring or does so below the elbow, as in :func:`ring_up`; but a ring that leans over the shoulder joint, on the arm's round end, still has the arm in
    it (there it was 0). :func:`ring_up` takes the straight distance from the elbow to the ring's middle, which is more when the ring hangs beside the arm: 5 cm beside it, 58 % of the way up, gives 61 %."""
    net, at = through(ring, line)
    if not net or not any(k <= 1 for k, _ in at):
        return 0.0
    upper = line[1] - line[2]
    return float((ring.mean(axis=0) - line[2]) @ upper / (upper @ upper))


def up_the_arm(u):
    """What the paper scores (card 531): :func:`along_arm` of the sleeve's middle ring, on the real arm with this person's own hand. The methods go on seeing ``ring_up``: they were made with it."""
    from tools.firm_contacts.crossing import Arm
    d, s = u.sim.data, u.sleeve
    ring = s.positions().reshape(-1, 3)[s.RING * s.N_AROUND:(s.RING + 1) * s.N_AROUND]
    a = Arm(u.sim.model)
    shoulder, elbow, wrist, tip = a.line(d)[[4, 3, 2, 0]]
    return along_arm(ring, np.array([shoulder + (shoulder - elbow) / np.linalg.norm(shoulder - elbow) * a.radius[2], shoulder, elbow, wrist, tip]))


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
    middle = line * [0, 1, 0]
    assert abs(through(ring, middle)[0]) == 1 == len(through(ring, middle)[1])      # exactly through the middle
    print('ok')
