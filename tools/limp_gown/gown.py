"""Gowns that should need less push (hub card #442): the cotton gown of card #425 with wider sleeves, sleeves lined with a slippery fabric, or sleeves that are open along the top.

cuff   the cuff's radius (m), 0: as before, 7.5 cm times the size
slit   the sleeve is open along its top from the armhole's edge to the cuff, as an IV gown is, which has 3 or 4 snaps there. In place of the snaps a lace goes from edge to edge at
       ``LACED``, this long (m) while the sleeve goes on; when the lock has caught, a small reel winds it in, as the ribbons at the neck do. 0: a closed sleeve
lining friction of the sleeves' inside on skin; 0: as the rest of the gown, 0.39
hook_low  m, how far below the hoop's lower end the hook sits that carries the side seam gathered up. Right under the hoop (0.02, card #405) the 10 cm of cloth between armpit
       and hook have nowhere to go but up, against the underside of the arm
hook_y how far that hook sits towards the shoulder. On the other side of the hoop (-0.02, card #405) the gown's lower part goes round the hoop's lower end, which then takes it along
       when it leaves
scoop  squares of 2.9 cm that the front is lower at the neck, 0: 4, as before
"""
import mujoco
import numpy as np

from assistive_mujoco.envs.agents.sleeve import Sleeve
from tools.cotton_gown import pattern
from tools.cotton_gown.pattern import AROUND, RINGS, SIDES
from tools.cotton_gown.scene import OVER, PIECES, UNDER, CottonGown
from tools.skin_contact.skin import BODIES, shares

LACED = (2, 4, 6, 8)                                         # the sleeve's rings, 2.75 cm apart, that a lace closes; the last is the cuff


def cut_open(data):
    """Splits both sleeves along the top; the new edge belongs to the front half."""
    V, T, what = list(data['vertices']), data['elements'].copy(), list(data['what'])
    for s in SIDES:
        S, twin = data['sleeve_' + s], {}
        for r in range(1, RINGS):
            twin[int(S[r, 0])] = len(V)
            V.append(V[S[r, 0]])
            what.append('%s sleeve %d %d' % (s, r, AROUND))
        last = set(int(k) for k in S[:, AROUND - 1])
        for t in T:
            if last & set(int(k) for k in t):
                t[:] = [twin.get(int(k), int(k)) for k in t]
        data['edge_' + s] = np.array([[S[r, 0], twin[int(S[r, 0])]] for r in range(1, RINGS)])
    return dict(data, vertices=np.array(V), elements=T, what=what)


class EasyGown(CottonGown):
    TILTS, firm, skin, give = False, 0.0, '', None

    def __init__(self, wide=1.0, front=None, cuff=0.0, slit=0.0, lining=0.0, hook_low=0.02, scoop=0, hook_y=-0.02):
        data = pattern.make(wide, front, cuff or None, int(scoop) or pattern.SCOOP)
        if slit:
            data = cut_open(data)
        super().__init__('cotton', wide, front, lining=lining, cuff=cuff or None, gathered=True, data=data, hook_low=hook_low, hook_y=hook_y)
        self.cuff_r, self.slit = cuff or wide * pattern.CUFF, slit

    def add_cloth(self, spec):
        super().add_cloth(spec)
        for s in SIDES:
            for r in LACED if self.slit else ():
                a, b = self.data['edge_' + s][r - 1]
                t = spec.add_tendon(name=self.n('lace_%s_%d' % (s, r)), width=0.002, rgba=[0.2, 0.3, 0.5, 1], limited=1, range=[0, self.slit], solref_limit=list(Sleeve.EDGE_SOLREF), solimp_limit=list(Sleeve.EDGE_SOLIMP))
                t.wrap_site(self.n('s%d' % a))
                t.wrap_site(self.n('s%d' % b))

    def bind(self, sim):
        super().bind(sim)
        if self.firm:
            sim.model.flex_solimp[:, :2] = self.firm
        if self.skin:
            self.like_skin(*BODIES[self.skin])
        self.laces = [mujoco.mj_name2id(sim.model, mujoco.mjtObj.mjOBJ_TENDON, self.n('lace_%s_%d' % (s, r))) for s in SIDES for r in LACED] if self.slit else []

    def like_skin(self, bed, line):
        """Contacts that give way as a measured arm does (card #513, tools/skin_contact/skin.py). Its own function takes each cloth of the model alone; here gown and lined sleeves are two on the same
        points, and points are let go on the way, so it is done once for both, and ``weigh`` keeps it."""
        m, X = self.sim.model, np.array(self.data['vertices'])
        area, edge = shares(X, np.asarray(self.elements).reshape(-1, 3))
        want = np.where(edge > 0, line * edge, bed * area)
        T, body = float(m.flex_solref[0, 0]), np.asarray(self.vbody)[:len(X)]
        soft = float(np.clip(np.median(self.mass[:len(X)][edge == 0] / want[edge == 0]) / T ** 2, 1e-4, 0.5))
        soft = 1e-3 if soft <= 1e-4 else soft
        m.flex_solimp[:, :2] = 1 - soft
        old = m.body_invweight0[:, 0].copy()
        self.give = 1 / (want * soft * T ** 2)
        m.body_invweight0[body, 0] = self.give
        mine = set(int(b) for b in body)
        for q in range(m.neq):                               # what holds the cloth stays as soft as it was
            if m.eq_type[q] == mujoco.mjtEq.mjEQ_CONNECT and m.eq_objtype[q] == mujoco.mjtObj.mjOBJ_BODY and mine & {int(m.eq_obj1id[q]), int(m.eq_obj2id[q])}:
                i, j = m.eq_obj1id[q], m.eq_obj2id[q]
                x = (1 - m.eq_solimp[q, :2]) / m.eq_solimp[q, :2] * (old[i] + old[j]) / (m.body_invweight0[i, 0] + m.body_invweight0[j, 0])
                m.eq_solimp[q, :2] = np.clip(1 / (1 + x), 1e-4, 0.9999)

    def weigh(self, points):
        super().weigh(points)
        if self.give is not None:
            for k in points:
                self.sim.model.body_invweight0[self.vbody[k], 0] = self.give[k]

    def wind_in(self, side, k):
        """The ``k``-th piece of the hoop from its lower end is drawn along its own arc into the box on the stem. How the steel slides on the cloth meanwhile is not simulated."""
        m = self.sim.model
        for rod in ('front', 'rear'):
            g = m.geom(self.n('%s%d_%s' % (rod, PIECES - 1 - k, side))).id
            m.geom_contype[g], m.geom_conaffinity[g], m.geom_rgba[g, 3] = 0, 0, 0.0

    def free_hoop(self, side):
        """The opened hoop lets go of the next two points of the armhole, from its lower end up; the clamp still holds the shoulder seam. False when there is none left (as card #425's)."""
        ring, on = self.data['armhole_' + side][:, 0].astype(int), self.sim.data.eq_active
        free = [k for k in (int(ring[j]) for j in (*range(AROUND // 2 + UNDER, 0, -1), *range(-OVER, 0))) if on[self.hold[side][k]]][:2]
        on[[self.hold[side][k] for k in free]] = 0
        self.weigh(free)
        return bool(free)

    def lace_pull(self):
        """N in each lace."""
        d = self.sim.data
        k = d.efc_type == int(mujoco.mjtConstraint.mjCNSTR_LIMIT_TENDON)
        return np.array([float(np.abs(d.efc_force[k & (d.efc_id == t)]).sum()) for t in self.laces])

    def tighten(self, dt, most=1.0, end=0.01, fast=0.04):
        """The reels wind the laces in, each with no more than ``most`` N."""
        m = self.sim.model
        for t, n in zip(self.laces, self.lace_pull()):
            m.tendon_range[t, 1] = max(end, m.tendon_range[t, 1] - fast * dt * max(0.0, 1 - n / most))
