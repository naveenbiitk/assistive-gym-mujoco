"""Chin and blanket's edge from depth pictures of a person who lies in bed (card 394).

The robot knows where the bed is and at which end the pillow lies, not how the person lies there: on the back or on a side. The numbers of an average head are from practice people.
"""
import numpy as np

SEES_CROWN = (-0.25, 0.10, 0.50), (0.146, 0.166, 0.184)                  # m: from the crown it sees to the chin line, by how far along the bed the camera is: from the foot end the crown is hidden
TOO_FAR, STEP, NEAR_SIDE = -0.25, 0.02, 0.06                             # m: before this place it does not look for the head; how much the jaw's step may differ from the average head; the camera sees the near half of the head
LOST = 0.02                                                              # m: at an edge the camera has no reading, so the last measured cloth is this far from the real edge


def head(P, camera_y):
    """(x of the head's middle, y of the chin line, whether the jaw was seen) from the person's points, or None. The chin line is where the head begins above the neck."""
    P = P[(P[:, 2] > 0.8) & (np.abs(P[:, 0] + 0.15) < 0.35) & (P[:, 1] > 0.2) & (P[:, 1] < 0.9)]
    for _ in range(15):
        if len(P) < 60:
            return None
        crown = np.sort(P[:, 1])[-8]
        s = P[(P[:, 1] > crown - 0.06) & (P[:, 1] < crown - 0.02)]
        if len(s) > 15 and np.ptp(np.percentile(s[:, 2], (5, 95))) > 0.07:      # as thick as a head; a raised arm beside the pillow is thinner
            break
        P = P[P[:, 1] < crown - 0.015]
    else:
        return None
    usual = crown - np.interp(camera_y, *SEES_CROWN)
    top = np.array([np.percentile(s[:, 2], 97) if len(s) > 6 else np.nan for s in (P[np.abs(P[:, 1] - y) < 0.0075] for y in np.arange(crown - 0.08, crown - 0.23, -0.005))])
    low = np.flatnonzero(~(top > np.nanmedian(top[:8]) - 0.03))
    jaw = crown - 0.08 - 0.005 * low[0] if len(low) else -9.0             # going down from the crown: where it drops from the jaw to the neck
    seen = abs(jaw - usual) < STEP
    return float(np.median(P[P[:, 1] > crown - 0.12, 0])) + NEAR_SIDE, float(jaw if seen else usual), bool(seen)


def edge(cloth, x0, x1, eye, hands, bin_=0.02, least=4, reach=0.15):
    """The blanket's front edge between x0 and x1: for each strip along the bed the furthest cloth that is measured, if the camera sees past it there. Else something, mostly a
    gripper, hides the rest of the strip. ``hands``: where the grippers are along the bed; an edge further than ``reach`` from them is none. Returns the strips' x and y."""
    q = cloth[(cloth[:, 0] > x0 - bin_) & (cloth[:, 0] < x1 + bin_) & (np.abs(cloth[:, 1] - hands) < reach)]
    k, ends = np.floor(q[:, 0] / bin_).astype(int), []
    for i in np.unique(k):
        s = q[k == i]
        if len(s) >= least:
            ends.append(s[np.argsort(s[:, 1])[-2]])
    if not ends:
        return np.zeros(0), np.zeros(0)
    ends = np.array(ends)
    beyond = [ends + [0, y, 0] for y in (0.02, 0.03, 0.04, 0.05)]
    past, near = (np.array([f(b, 0.03) for b in beyond]) for f in (eye.there, eye.nearer))
    free = (past < 0).any(0) & (near.sum(0) < 2)
    return ends[free, 0], ends[free, 1] + LOST
