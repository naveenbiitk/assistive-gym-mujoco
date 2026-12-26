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
    def __init__(self, wide=1.0, front=None, cuff=0.0, slit=0.0, lining=0.0, hook_low=0.02, scoop=0, hook_y=-0.02):
        data = pattern.make(wide, front, cuff or None, int(scoop) or pattern.SCOOP)
        if slit:
            data = cut_open(data)
        super().__init__('cotton', wide, front, True, data, hook_low, hook_y)
        self.cuff_r, self.slit, self.lining = cuff or wide * pattern.CUFF, slit, lining

    def add_cloth(self, spec):
        super().add_cloth(spec)
        if self.lining:                                        # the sleeves are a second piece of cloth on the same points, so that they can have a friction of their own
            f = next(x for x in spec.flexes if x.name == self.n('cloth'))
            inside = set(int(k) for s in SIDES for k in (*self.data['sleeve_' + s].ravel(), *self.data.get('edge_' + s, np.zeros((0, 2))).ravel()))
            sleeve = np.array([all(int(k) in inside for k in t) for t in self.elements])
            uv = self.data['uv']
            g = spec.add_flex(name=self.n('lined'), dim=2, radius=Sleeve.RADIUS, vertbody=list(f.vertbody), elem=self.elements[sleeve].ravel().tolist())
            g.vert, g.selfcollide = np.zeros(3 * len(self.vertices)).tolist(), f.selfcollide
            for k in ('contype', 'conaffinity', 'priority', 'condim', 'solref', 'rgba', 'thickness', 'young', 'shear', 'poisson', 'elastic2d', 'damping'):
                setattr(g, k, getattr(f, k))
            g.friction = [self.lining, 0.005, 0.0001]
            for x, on in ((g, sleeve), (f, ~sleeve)):
                x.elem = self.elements[on].ravel().tolist()
                x.texcoord = np.asarray(uv[on], np.float32).ravel().tolist()
                x.elemtexcoord = np.arange(3 * int(on.sum())).tolist()
        for s in SIDES:
            for r in LACED if self.slit else ():
                a, b = self.data['edge_' + s][r - 1]
                t = spec.add_tendon(name=self.n('lace_%s_%d' % (s, r)), width=0.002, rgba=[0.2, 0.3, 0.5, 1], limited=1, range=[0, self.slit], solref_limit=list(Sleeve.EDGE_SOLREF), solimp_limit=list(Sleeve.EDGE_SOLIMP))
                t.wrap_site(self.n('s%d' % a))
                t.wrap_site(self.n('s%d' % b))

    def bind(self, sim):
        super().bind(sim)
        self.laces = [mujoco.mj_name2id(sim.model, mujoco.mjtObj.mjOBJ_TENDON, self.n('lace_%s_%d' % (s, r))) for s in SIDES for r in LACED] if self.slit else []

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
