"""Room for the sleeve (hub card 522): a person who holds the arm so that the sleeve is not pinched, and a sleeve that is wide enough for the arm.

In MuJoCo the sleeve's cloth is 10 mm thick, and with a contact that gives way like a person (card 513) it can't sink into the body any more. An arm that hangs down holds it between upper arm and chest (20 to 176 N on 12 of 15 used
people of real US sizes, before any robot comes) or lies on the wheelchair's armrest (card 516). And the script that puts the sleeve on before sleeve off goes back from every force over 8 N: from 57 mm of the arm's radius it
stayed below the elbow for 24 of 26 people.

ASSISTIVE_ROOM=arm,sleeve,start switches all three on, or some of them; without it nothing changes. They belong to the scene: they go by the body's measures alone and are the same for every method.

- ``free``: sleeve off. The person lowers the arm as asked (``run.ARMS``), but only so far that ``CHAIR`` is left to the wheelchair (Duet's rule, card 516) and ``TRUNK`` between the trunk and the part of the upper arm that is in the
  sleeve. Not lowering it is tried first; if that is not enough, the arm goes up, two parts in the shoulder and one in the shoulder girdle.
- 'start': sleeve off, real US sizes. Where the sleeve is still below the elbow at the end, the script puts it on once more and goes back only from 30 N: the person who is undressed already wears the sleeve, and how it got there is not what is counted.
- ``width``: sleeve on and off, real US sizes. The smallest of the sleeves of card 358 whose narrow end is ``EASY`` wider all round than the arm.
"""
import copy
import os

import mujoco
import numpy as np

CHAIR, TRUNK, STEP, MOST = 0.030, 0.015, 2.5, 45.0                       # m, m, degrees, degrees. Trunk: of 33 used people nobody with 10 mm or more was pressed with more than 5 N, below 5 mm 10 of 10 lowered arms with more than 100 N
SHARE = 0.70                                                            # so far up the upper arm the sleeve reaches
EASY = 0.02                                                             # m, as in card 358
FORE, UPPER, BODY = ('left_elbow', 'left_forearm', 'left_wrist', 'left_hand'), ('left_upperarm',), ('chest', 'waist', 'pelvis', 'hips', 'left_thigh')


def wanted(what):
    asked = [x for x in os.environ.get('ASSISTIVE_ROOM', '').split(',') if x]
    assert set(asked) <= {'arm', 'sleeve', 'start'}, 'ASSISTIVE_ROOM: arm, sleeve, start, not ' + ','.join(asked)
    return what in asked


class Gaps:
    """How much room (m, negative: inside) the arm has in a posture, by geometry alone. Nothing of the scene is touched: the places are worked out in a copy."""

    def __init__(self, u):
        self.u, self.m, self.d = u, u.sim.model, copy.copy(u.sim.data)
        m = self.m
        touches = lambda g: m.geom_contype[g] or m.geom_conaffinity[g]                                    # noqa: E731
        part = lambda names: [g for g in u.human_geoms if touches(g) and m.body(int(m.geom_bodyid[g])).name.split('/')[-1] in names]      # noqa: E731
        self.fore, self.upper, self.body = part(FORE), part(UPPER), part(BODY)
        self.chair = [g for g in u.furniture_geoms if touches(g)]
        h = u.human
        self.held = np.array(h.target_angles, float)
        self.swings = [s * np.array(h.tremors, float) for s in (-1, 0, 1)] if u.impairment == 'tremor' else [np.zeros(len(self.held))]

    def least(self, A, B, most=0.3):
        seg = np.zeros(6)
        return min((mujoco.mj_geomDistance(self.m, self.d, int(a), int(b), most, seg) for a in A for b in B), default=most)

    def at(self, change):
        """(to the wheelchair, from the sleeve's part of the upper arm to the trunk) with the joints ``change`` (degrees) from how they are held; a trembling arm at the worst end of its swing."""
        u, m, d, h = self.u, self.m, self.d, self.u.human
        lo, hi = m.jnt_range[h.joint_ids].T
        delta, out = np.radians([change.get(j.replace('j_left_', ''), 0.0) for j in h.live_joints]), []
        for swing in self.swings:
            a = self.held + swing + delta
            d.qpos[h.qadr] = np.where(m.jnt_limited[h.joint_ids], np.clip(a, lo, hi), a)
            mujoco.mj_kinematics(m, d)
            chair, usual = self.least(self.fore + self.upper, self.chair), m.geom_size[self.upper].copy()
            s, e = d.xpos[u.shoulder_id].copy(), d.xpos[u.elbow_id].copy()
            long = float(np.linalg.norm(s - e))
            try:
                for g in self.upper:                                    # the capsule only as far up from the elbow as the sleeve goes
                    axis = d.geom_xmat[g].reshape(3, 3)[:, 2]
                    lower, upper = sorted(float((d.geom_xpos[g] + k * m.geom_size[g][1] * axis - e) @ (s - e)) / long for k in (-1, 1))
                    upper = min(upper, SHARE * long)
                    m.geom_size[g][1] = (upper - lower) / 2
                    d.geom_xpos[g] = e + (s - e) / long * (upper + lower) / 2
                trunk = self.least(self.upper, self.body)
            finally:
                m.geom_size[self.upper] = usual
            out.append((chair, trunk))
        return tuple(float(x) for x in np.min(out, axis=0))


def free(u, asked, row=None):
    """The change of the joints (degrees) in place of ``asked``: the same if there is room, else lowered less or lifted, as little as it takes. If nothing is enough, the posture with the most room."""
    if not wanted('arm'):
        return asked
    gaps, x, best = Gaps(u), asked.get('shoulder_x', 0.0), None
    lowered = np.arange(x, -1e-9, -STEP) if x > 0 else np.array([x])
    ways = [dict(asked, shoulder_x=float(k)) if k else dict(asked) if not x else {**asked, 'shoulder_x': 0.0} for k in lowered]
    ways += [dict(asked, shoulder_x=min(x, 0.0) - 2 * k / 3, pecs_y=asked.get('pecs_y', 0.0) - k / 3) for k in np.arange(STEP, MOST + 1e-9, STEP)]
    first = None
    for way in ways:
        now = gaps.at(way)
        first = first or now
        short = max(CHAIR - now[0], TRUNK - now[1], 0.0)
        if best is None or short < best[0] - 1e-9:
            best = short, way, now
        if short == 0:
            break
    short, way, now = best
    if row is not None:
        row.update(room_first='%.1f %.1f' % (1000 * first[0], 1000 * first[1]), room_now='%.1f %.1f' % (1000 * now[0], 1000 * now[1]), lifted='%.1f %.1f' % (asked.get('shoulder_x', 0.0) - way.get('shoulder_x', 0.0), -way.get('pecs_y', 0.0)))
    return way if way != asked else asked


def width(radius, narrow):
    """How many times as wide as the usual one the sleeve is, for an arm of this radius (m)."""
    from tools.tuned_script.run import SIZES
    return next((k for k in SIZES if k * narrow - radius >= EASY), SIZES[-1]) if wanted('sleeve') else 1.0
