"""The same cotton gown on a finer mesh (hub card #508): every triangle of ``tools/cotton_gown/pattern.py`` cut into n * n.

The old points keep their numbers, so everything that the script and the counting look up (armholes, sleeves, cuffs, corners) stays what it was. A new point on the edge between two points that
the same tool holds side by side is held there too, lies where the hoop's bow or the clamp's line has it, and is let go together with them. The held points of one tool weigh together what they
weighed before.
"""
import numpy as np

from assistive_mujoco.envs.agents.sleeve import Sleeve
from tools.cotton_gown import pattern, scene
from tools.cotton_gown.scene import OVER, SIDES, UNDER, UP, CottonGown


def cut(vertices, elements, uv, n):
    """Points, triangles, places along the threads with every triangle cut into n * n, and for each new point (first number: the one after the last old one) the old points it lies between with their shares."""
    V, T, UV, at, of = [np.asarray(p, float) for p in vertices], [], [], {}, []

    def point(ids, shares):
        key = tuple(sorted((int(a), int(s)) for a, s in zip(ids, shares) if s))
        if len(key) == 1:
            return key[0][0]
        if key not in at:
            at[key] = len(V)
            V.append(sum(s / n * np.asarray(vertices[a], float) for a, s in key))
            of.append({a: s / n for a, s in key})
        return at[key]
    for t, w in zip(elements, uv):
        k = {(i, j): point(t, (n - i - j, i, j)) for i in range(n + 1) for j in range(n + 1 - i)}
        x = {(i, j): ((n - i - j) * w[0] + i * w[1] + j * w[2]) / n for i, j in k}
        for i in range(n):
            for j in range(n - i):
                for c in ([(i, j), (i + 1, j), (i, j + 1)], [(i + 1, j), (i + 1, j + 1), (i, j + 1)] if i + j < n - 1 else None):
                    if c:
                        T.append([k[q] for q in c])
                        UV.append([x[q] for q in c])
    return np.array(V), np.array(T), np.array(UV), of


def between(places, of):
    """Values of the old points carried over to the new ones."""
    return np.vstack([places, [sum(s * places[a] for a, s in w.items()) for w in of]]) if of else places


class FineGown(CottonGown):
    MESH = 2

    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self.coarse = len(self.vertices)
        V, T, UV, self.of = cut(self.vertices, self.elements, self.data['uv'], self.MESH)
        self.data = dict(self.data, vertices=V, elements=T, uv=UV)
        self.vertices, self.elements = V, T
        from assistive_mujoco.envs.agents.woven import FABRICS
        self.mass = np.zeros(len(V))
        for j in range(3):
            np.add.at(self.mass, T[:, j], FABRICS[self.fabric]['weight'] * pattern.areas(self.data) / 3)
        self.with_ = {}                                       # new held point: the two old ones that it lies between
        before = {s: len(self.on_hoop[s]) + len(self.on_clamp[s]) for s in SIDES}
        for s in SIDES:
            ring, top = [int(x) for x in self.data['armhole_' + s][:, 0]], [int(x) for x in self.data['top_' + s]]
            bow = {ring[j]: j for j in range(-OVER, pattern.AROUND // 2 + UNDER + 1)}
            line = {k: i for i, k in enumerate(top)}
            along = {top[0]: 0.0, **self.on_clamp[s]}
            for i, w in enumerate(self.of):
                if len(w) != 2:
                    continue
                (p, x), (q, y) = w.items()
                if p in bow and q in bow and abs(bow[p] - bow[q]) == 1:
                    c = 2 * np.pi * (x * bow[p] + y * bow[q]) / pattern.AROUND
                    self.on_hoop[s][self.coarse + i] = np.array([self.r * np.sin(c), 0, UP[s] * self.r * np.cos(c)])
                elif p in line and q in line and abs(line[p] - line[q]) == 1:
                    self.on_clamp[s][self.coarse + i] = x * along[p] + y * along[q]
                else:
                    continue
                self.with_[self.coarse + i] = (p, q)
        self.held_kg = {s: 0.6 * Sleeve.HOLD_MASS * before[s] / (len(self.on_hoop[s]) + len(self.on_clamp[s])) for s in SIDES}

    def add_cloth(self, spec):
        super().add_cloth(spec)
        for s in SIDES:
            for k in (*self.on_hoop[s], *self.on_clamp[s]):
                spec.body(self.n('v%d' % k)).mass = self.held_kg[s]

    def free_hoop(self, side):
        more = super().free_hoop(side)
        d = self.sim.data
        free = [k for k in self.on_hoop[side] if k in self.with_ and d.eq_active[self.hold[side][k]] and not all(self.still(side, p) for p in self.with_[k])]
        d.eq_active[[self.hold[side][k] for k in free]] = 0
        self.weigh(free)
        return more

    def still(self, side, k):
        """Is this old point still held by a tool?"""
        return k in self.hold[side] and bool(self.sim.data.eq_active[self.hold[side][k]])


class Firm:
    """Goes before a gown: contacts of the cloth that give less, so that it doesn't sink into the arm. FIRM: both ends of solimp. SKIN: a kind of body of card #513 ('arm'), whose contact
    (``tools/skin_contact/skin.py``) gives way as far as measured arms do, on every mesh; for the person only, not for the hoops' rods. MOIST: the gown's friction in place of 0.39 (0.65: moist skin,
    tools/moist_skin on card #415), not on the hoops' rods, which stay dry (card #511)."""
    FIRM, TOL, SKIN, MOIST = 0.0, 0.0, '', 0.0

    def bind(self, sim):
        super().bind(sim)
        if self.FIRM:
            sim.model.flex_solimp[:, :2] = self.FIRM
        if self.TOL:
            sim.model.opt.tolerance = self.TOL
        if self.SKIN:
            from tools.gown_final import shared
            from tools.skin_contact.skin import BODIES, like_skin
            m = sim.model
            now = m.flex_solref[self.flex_id].copy(), m.flex_solimp[self.flex_id].copy(), m.flex_friction[self.flex_id].copy()
            bed, line, *quick = BODIES['arm, shared' if self.SKIN == 'shared' else self.SKIN]
            if quick:                                        # card #518's 0.005 s is two steps of 0.0025 s, the least that MuJoCo allows; with a longer step it is two of those (card #511)
                quick = [max(quick[0], 2 * m.opt.timestep)]
            like_skin(m, bed, line, *quick)
            if self.MOIST:
                m.flex_friction[self.flex_id, 0] = self.MOIST
            for g in (g for s in SIDES for g in self.geoms[s] if int(m.geom_bodyid[g]) in self.rods[s]):      # the person gives way like an arm; on the hoops' steel rods the cloth stays as it was: our cloth is 1 cm thick for contacts, and firm all round, the seam jams between the two rods
                m.geom_priority[g], m.geom_solref[g], m.geom_solimp[g], m.geom_friction[g], m.geom_condim[g] = 2, *now, 3
            if self.SKIN == 'shared':                        # card #518's repair of that contact, as the gown's integrator needs it (card #527)
                assert m.opt.timestep < 0.0051, 'no longer step has been looked at'
                shared.start(sim)
            self.soft = sim.model.body_invweight0[self.vbody, 0].copy()

    def as_skin(self, points=None):
        """The contact's stiffness hangs on a number that the script sets anew when a point is let go or gets the lock's tab: back to the skin's."""
        if self.SKIN:
            k = np.arange(len(self.vbody)) if points is None else np.asarray(list(points), int)
            self.sim.model.body_invweight0[self.vbody[k], 0] = self.soft[k]

    def weigh(self, points):
        super().weigh(points)
        self.as_skin(points)


def gown_of(n, firm=0.0, tol=0.0, skin='', moist=0.0):
    assert skin or not moist, 'moist skin only with the measured contact: that is where the rods are kept dry'
    return type('Gown_%d_%g_%g_%s_%g' % (n, firm, tol, skin, moist), (Firm, CottonGown if n == 1 else FineGown), dict(MESH=n, FIRM=firm, TOL=tol, SKIN=skin, MOIST=moist))


def opened(gown):
    """The stored hanging gown of the coarse mesh with the new points between the old ones: both meshes start from the same place. The script lets it hang for more than a second before it moves."""
    old = CottonGown(gown.fabric, gown.wide, gown.front, gown.back, cuff=gown.cuff)
    p = scene.opened(old)
    if isinstance(gown, Firm) and hasattr(gown, 'sim'):
        gown.as_skin()
    return between(p, gown.of) if isinstance(gown, FineGown) else p


def use(n, firm=0.0, tol=0.0, skin='', moist=0.0):
    """From here on ``tools.cotton_gown`` makes its gowns with every triangle cut into n * n (1: as it is) with contacts this firm (0: as they are), solved to this tolerance (0: MuJoCo's usual 1e-8), or with card #513's contact (skin), and this friction (moist, 0: 0.39)."""
    from tools.cotton_gown import dress, people
    people.CottonGown = gown_of(n, firm, tol, skin, moist)
    dress.opened = opened
