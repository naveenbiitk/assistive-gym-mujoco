"""Cloth contacts that give way as a person does, whatever the mesh, the cloth's weight and the hand's hold (hub card #513).

MuJoCo makes a contact's stiffness from the mass it moves. A cloth point of inverse mass A that is pressed with the force f goes in by f A (1 - d) T^2 (d the impedance ``solimp``, T the time constant
``solref``), so the points in the robot's hand (5 g each) are 25 times harder than the sleeve's free ones, and light cloth is softer than heavy cloth. Here every point gets the stiffness that the body has
under its share of the cloth:

    inside the cloth   ``bed`` (Pa per m) times the point's area
    on its edge        ``line`` (N per m of edge and m of depth) times the point's length of edge

by two numbers of MuJoCo: ``flex_solimp`` for all points of the cloth, and for the edge's and the hand's points ``body_invweight0``, the inverse mass that MuJoCo uses for a constraint's softness and for
nothing else. The hold of the hand, which uses the same number, is set back to what it was. Masses, friction, edges and time constants stay.
"""
import os
from collections import Counter

import mujoco
import numpy as np

from assistive_mujoco.core.sim import Simulator
from assistive_mujoco.envs.agents.sleeve import Sleeve

NAME = 'ASSISTIVE_CLOTH_SKIN'
# 'rim twice': on a mesh twice as fine every point of the edge is as hard as on today's (card 518's review)
# bed (Pa per m), line (Pa): the middle of the measured ranges, results/measured.csv: 1 kPa and 100 N per m over the depth
BODIES = {'arm': (1000 / 0.3e-3, 100 / 6e-3), 'arm, rim twice': (1000 / 0.3e-3, 200 / 6e-3), 'bone': (1000 / 0.06e-3, 100 / 3e-3), 'leg': (1000 / 0.8e-3, 100 / 10e-3), 'soft end': (1000 / 0.8e-3, 100 / 13e-3), 'hard end': (1000 / 0.05e-3, 100 / 2e-3)}
TIMES = {'cloth/bib': 0.025, 'blanket/sheet': 0.025}                       # s: what MuJoCo mixes today for cloth on the person
HARDEST = 1e-4                                                             # MuJoCo keeps 1 - d at this or more


def shares(X, T):
    """Every point's area (m^2) and its length of the cloth's edge (m; 0 inside)."""
    area, edge, n = np.zeros(len(X)), np.zeros(len(X)), Counter()
    a = np.linalg.norm(np.cross(X[T[:, 1]] - X[T[:, 0]], X[T[:, 2]] - X[T[:, 0]]), axis=1) / 2
    for i in range(3):
        np.add.at(area, T[:, i], a / 3)
        n.update(map(tuple, np.sort(T[:, [i, (i + 1) % 3]], axis=1).tolist()))
    for (p, q), times in n.items():
        if times == 1:
            edge[[p, q]] += np.linalg.norm(X[p] - X[q]) / 2
    return area, edge


def like_skin(m, bed, line, T=None):
    """Sets every cloth of the model. Returns for each its impedance and the stiffness (N per m) of its points."""
    out = {}
    for f in range(m.nflex):
        name = mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_FLEX, f)
        a, n, e0, en = m.flex_vertadr[f], m.flex_vertnum[f], m.flex_elemdataadr[f], m.flex_elemnum[f]
        body = m.flex_vertbodyid[a:a + n]
        X = np.zeros((n, 3))
        d = mujoco.MjData(m)
        mujoco.mj_kinematics(m, d)
        mujoco.mj_flex(m, d)
        X[:] = d.flexvert_xpos[a:a + n]                                    # the cloth as it was cut: the model's own reference pose
        area, edge = shares(X, m.flex_elem[e0:e0 + 3 * en].reshape(-1, 3))
        want = np.where(edge > 0, line * edge, bed * area)
        if m.flex_priority[f] == 0:                                        # bib, blanket, towel: the cloth's numbers count alone on the person, as in card #512
            m.flex_priority[f], m.flex_solref[f] = 1, (TIMES[name], 1.0)
            for g in np.flatnonzero(m.geom_contype & m.flex_conaffinity[f]):
                if m.geom_priority[g]:
                    m.geom_priority[g] += 1
        if T and name not in TIMES:                                        # light bed cloths and the bib tremble twice as much with a shorter time (card 518)
            m.flex_solref[f] = (T, 1.0)
        t = m.flex_solref[f, 0]
        A = m.body_invweight0[body, 0].copy()
        inside = edge == 0
        soft = float(np.median(1 / (A[inside] * want[inside])) / t ** 2)
        limit = soft < HARDEST                                             # harder than MuJoCo lets d be: then the inner points need the second number too
        soft = float(np.clip(soft, 10 * HARDEST if limit else HARDEST, 0.5))
        m.flex_solimp[f, :2] = 1 - soft
        new = 1 / (want * soft * t ** 2)
        if not limit:                                                      # inner points as they are, so that their contact with a mattress stays as it was
            new = np.where(inside & (A > np.median(A[inside]) / 2), A, new)
        old = m.body_invweight0[:, 0].copy()
        m.body_invweight0[body, 0] = new
        for q in range(m.neq):                                             # the hand's hold keeps its softness (1 - d) / d (A1 + A2)
            if m.eq_type[q] == mujoco.mjtEq.mjEQ_CONNECT and m.eq_objtype[q] == mujoco.mjtObj.mjOBJ_BODY and set((m.eq_obj1id[q], m.eq_obj2id[q])) & set(body.tolist()):
                i, j = m.eq_obj1id[q], m.eq_obj2id[q]
                was = old.copy()
                if '/grab' in (mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_EQUALITY, q) or ''):               # sleeve off: a point weighs 5 g once it is taken (tools/sleeve_off/grip.py)
                    was[[i, j]] = np.where(np.isin([i, j], body), 1 / Sleeve.HOLD_MASS, was[[i, j]])
                r = (1 - m.eq_solimp[q, :2]) / m.eq_solimp[q, :2] * (was[i] + was[j]) / (m.body_invweight0[i, 0] + m.body_invweight0[j, 0])
                m.eq_solimp[q, :2] = np.clip(1 / (1 + r), 1e-4, 0.9999)
        beds = [g for g in np.flatnonzero(m.geom_contype & m.flex_conaffinity[f]) if m.geom_priority[g] > m.flex_priority[f]]
        if beds and os.environ.get('ASSISTIVE_BED') == 'firm' and not limit:   # the mattress keeps numbers of its own, but the cloth's edge has a larger inverse mass now and would sink in 20 times deeper (card 520)
            m.geom_solimp[beds, :2] = 1 - (1 - m.geom_solimp[beds, :2]) / max(1.0, float(np.median(new[~inside] / A[~inside])))
        out[name] = dict(impedance=1 - soft, stiffness=1 / (new * soft * t ** 2), wanted=want, edge=edge, area=area)
    return out


def chosen():
    """ASSISTIVE_CLOTH_SKIN: empty is today's contacts; arm, bone, leg, 'soft end' or 'hard end' of BODIES."""
    return os.environ.get(NAME, '')


def install():
    if getattr(Simulator, 'cloth_skin', None):
        return
    start = Simulator.__init__

    def with_skin(self, model, *a, **k):
        if chosen():
            like_skin(model, *BODIES[chosen()])
        start(self, model, *a, **k)
    Simulator.__init__, Simulator.cloth_skin = with_skin, True
