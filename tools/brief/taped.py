"""The brief as a real one is made (card 356): curved leg openings, narrow between the legs, wings at the waist, a heavier core, elastic at
the legs and the waist, and a tape tab on each rear wing that sticks to the front panel where it is pressed on.

Seen from above on the table: front to -y, rear to +y, the side that will touch the person up. The edges hang over the table a little, so
that a finger can take a tab from below and a grip the front's top edge from the end: worn, the grips are above the edge, not under the wing.

A tab is a stiff strip, sewn onto the wing with its inner end. Its free end has six patches of hooks on the inner side. A patch sticks to
the cloth it touches while the tab is pressed, and lets go for good when it is pulled off with more than ``PEEL`` or along with more than
``SLIDE`` N. A tab can so come off from one end. Both numbers are assumed, no measured ones were found.
"""
import mujoco
import numpy as np

from assistive_mujoco.envs.human_creation import PREFIX
from tools.brief.scene import USUAL, Scene, surface

SHAPE = dict(front=0.25, rear=0.29, crotch=0.045, length=0.72, panel=0.15, straight=0.12)      # half widths at the front, rear and between the legs; length; height of the side panels; half length of the narrow part, m
GRID = 0.032                                                            # m between the cloth's points
TAB, FINGER, GRIP = (0.030, 0.018, 0.0015), 0.007, 0.018                # half sizes of a tab; radius of the finger at a tab and of the grip at a front corner, m
LEG, WAIST = 4.0, 15.0                                                  # N/m of the elastic at the legs and at the waist, front and rear: up to about 0.7 and 1 N when drawn out
THICK = 0.006                                                           # of the cloth, m
PATCHES = [(x, y) for x in (0.008, 0.024) for y in (-0.013, 0.0, 0.013)]      # on the tab's inner side, m from its middle
PEEL, SLIDE, PRESS = 0.5, 4.0, 0.3                                      # N per patch, per patch, and what the tab must press on the cloth to stick


def outline(k):
    """The edge of the right half (x > 0) from the front's middle to the rear's, and which points are the leg opening."""
    L, h = k['length'] / 2, k['panel']

    def curve(w, a, b):                                                 # a quarter round and a soft end, as a leg opening is cut
        u = np.linspace(0, 1, 9)
        return np.c_[k['crotch'] + (w - k['crotch']) * (1 - np.sin(u * np.pi / 2)) ** 1.3, a + (b - a) * u]
    front, rear = curve(k['front'], -L + h, -k['straight']), curve(k['rear'], L - h, k['straight'])[::-1]
    at = L - h / 2                                                      # the tab's height on the wing
    corners = [(0, -L), (k['front'], -L), (k['front'], -L + 0.03), *front, *rear, (k['rear'], at - TAB[1]), (k['rear'], at + TAB[1]), (k['rear'], L), (0, L)]
    P = np.array(corners, float)
    out, leg = [P[0]], [False]
    lo, hi = 3, 3 + len(front) + len(rear) - 1
    for i in range(1, len(P)):
        n = max(1, int(round(np.linalg.norm(P[i] - P[i - 1]) / GRID)))
        if np.linalg.norm(P[i] - out[-1]) < 0.55 * GRID and lo < i < hi:
            continue                                                    # not finer than the rest
        for j in range(1, n + 1):
            out.append(P[i - 1] + (P[i] - P[i - 1]) * j / n if n > 1 else P[i])
            leg.append(lo <= i <= hi)
    return np.array(out), np.array(leg)


def inside(edge, p):
    """Which points ``p`` are inside the closed outline ``edge``: a line to the right crosses it an odd number of times."""
    a, b = edge, np.roll(edge, -1, axis=0)
    x, y = p[:, None, 0], p[:, None, 1]
    with np.errstate(divide='ignore', invalid='ignore'):
        at = a[:, 0] + (y - a[:, 1]) / (b[:, 1] - a[:, 1]) * (b[:, 0] - a[:, 0])
    return (((a[:, 1] > y) != (b[:, 1] > y)) & (x < at)).sum(axis=1) % 2 == 1


def garment(k):
    """Points (n x 2), triangles, and the chains of points along each leg opening and along the rear and front waist."""
    from scipy.spatial import Delaunay
    half, leg = outline(k)
    left = half[1:-1][::-1] * [-1, 1]
    edge = np.vstack([half, left])
    y = np.arange(-k['length'] / 2 + GRID * 0.8, k['length'] / 2 - GRID * 0.5, GRID * 0.87)
    fill = np.array([(x + (GRID / 2 if j % 2 else 0), b) for j, b in enumerate(y) for x in np.arange(-14, 15) * GRID])
    fill = np.array([p for p in fill[inside(edge, fill)] if np.linalg.norm(edge - p, axis=1).min() > 0.6 * GRID])
    P = np.vstack([edge, fill])
    T = Delaunay(P).simplices
    T = T[inside(edge, P[T].mean(axis=1))]
    a, b, c = P[T[:, 0]], P[T[:, 1]], P[T[:, 2]]
    turn = (b - a)[:, 0] * (c - a)[:, 1] - (b - a)[:, 1] * (c - a)[:, 0]
    T = T[abs(turn) > 1e-6]
    turn = turn[abs(turn) > 1e-6]
    T[turn < 0] = T[turn < 0][:, ::-1]
    n = len(half)
    right = [i for i in range(n) if leg[i]]
    mirror = {i: (n + (n - 2 - i) if 0 < i < n - 1 else i) for i in range(n)}
    waist = sorted((i for i in range(len(edge)) if abs(edge[i][1] - k['length'] / 2) < 1e-6), key=lambda i: edge[i][0])
    belly = sorted((i for i in range(len(edge)) if abs(edge[i][1] + k['length'] / 2) < 1e-6), key=lambda i: edge[i][0])
    return P, T, [right, [mirror[i] for i in right], waist, belly]


def way_round(s, z, band=0.035, n=720):
    """The person's outline between ``z - band`` and ``z + band``, hips and waist together, as a taut cloth lies on it: points from the front's
    middle over the left side to the back and on, m along it."""
    from scipy.spatial import ConvexHull
    pts = []
    for part in ('hips', 'waist'):
        g = s.m.geom(PREFIX + part).id
        c, r, h = s.d.geom_xpos[g], s.m.geom_size[g][0], s.m.geom_size[g][1]
        near = np.clip(c[2], z - band, z + band)
        if abs(near - c[2]) < r:
            q, t = np.sqrt(r * r - (near - c[2]) ** 2), np.linspace(0, 2 * np.pi, 181)
            for e in (-h, h):
                pts.append(np.c_[c[0] + e + q * np.cos(t), c[1] + q * np.sin(t)])
    for side in ('right_buttock', 'left_buttock') if s.who.get('body') == 'real' else ():
        p = surface(s.m, s.d, s.m.geom(PREFIX + side).id)
        pts.append(p[abs(p[:, 2] - z) <= band][:, :2])
    pts = np.vstack(pts)
    H = pts[ConvexHull(pts).vertices]
    H = np.vstack([H, H[:1]])
    far = np.r_[0, np.cumsum(np.linalg.norm(np.diff(H, axis=0), axis=1))]
    u = np.linspace(0, far[-1], n, endpoint=False)
    H = np.c_[np.interp(u, far, H[:, 0]), np.interp(u, far, H[:, 1])]
    start = int(np.argmin(np.where(abs(H[:, 0]) < 0.01, H[:, 1], 9)))      # the hull runs against the clock: from the front (-y) over +x, the person's left
    return np.roll(H, -start, axis=0), far[-1]


class Taped(Scene):
    """Grippers 0 and 1: the front corners, right and left of the person; 2 and 3: the tabs, right and left."""

    def __init__(self, who=None, size=1.0, leg=True, shape=None, peel=PEEL, slide=SLIDE, elastic=1.0, long=1.6, every=1):
        self.every = every                                              # the elastic at the legs is sewn to every so many-th point, so that the cloth between can wrinkle and the edge gets shorter (card 377)
        self.shape = dict(SHAPE, **(shape or {}))
        for k in ('front', 'rear'):
            self.shape[k] *= size
        self.shape['length'] *= 1 + (long if size > 1 else 0.5) * (size - 1)      # how much of a size's extra width it gets longer
        self.size, self.peel, self.slide, self.elastic = size, peel, slide, elastic
        self.stuck, self.landing, self.ticks, self.inside = np.zeros((2, 6), bool), None, 0, 0.0
        self.reach = 0.006                                             # a patch sticks when the middle of the cloth is this near: the cloth itself is 3 mm thick to each side. Until card 377: 0.012
        super().__init__(who, None, leg)

    def under(self):
        """How far, in m, the middle of the strip is under the lowest point of the trunk, in the person's middle plane."""
        x, low = self.d.geom_xpos[self.m.geom(PREFIX + 'hips').id][0], []
        for name in ('hips', 'right_buttock', 'left_buttock'):
            g = mujoco.mj_name2id(self.m, mujoco.mjtObj.mjOBJ_GEOM, PREFIX + name)
            if g >= 0:
                q = surface(self.m, self.d, g)
                low += list(q[abs(q[:, 0] - x) < 0.02][:, 2])
        return float(min(low) - self.d.flexvert_xpos[int(np.argmin(np.linalg.norm(self.flat, axis=1)))][2])

    # ---------------------------------------------------------------- the scene
    def cloth(self):
        k = self.shape
        P, T, (right, left, waist, belly) = garment(k)
        self.flat, V = P, np.c_[P, np.zeros(len(P))] + [-1.45, 0.07, 0.766]
        self.front = np.flatnonzero(P[:, 1] < -k['length'] / 2 + k['panel'] + 0.03)
        at = k['length'] / 2 - k['panel'] / 2
        tabs = np.array([[x * (k['rear'] + 0.005), at, 0] for x in (-1, 1)]) + [-1.45, 0.07, 0.7705]
        corner = [int(np.argmin(np.linalg.norm(P - [x * k['front'], -k['length'] / 2], axis=1))) for x in (-1, 1)]
        self.corner = [sorted(range(len(P)), key=lambda i: np.linalg.norm(P[i] - P[c]))[:3] for c in corner]
        start = np.vstack([V[corner] + [0, -0.14, 0.004], tabs + np.array([[-0.026, 0, -0.14], [0.026, 0, -0.14]])])
        edge = k['rear'] - 0.012                                        # the table ends under the wings
        xml = '''<mujoco><option timestep=".002" integrator="implicitfast" solver="CG" iterations="60"/><worldbody><light pos="0 -1.5 3" dir="0 .2 -1"/>
<geom name="floor" type="plane" size="2 2 .1" rgba=".82 .85 .87 1"/>
<geom name="tabletop" type="box" pos="-1.45 .07 .735" size="%g %g .025" rgba=".65 .45 .28 1" contype="1" conaffinity="3"/>%s
<flexcomp name="brief" type="direct" dim="2" point="%s" element="%s" radius="%g" mass=".12" rgba=".93 .95 .97 1"><edge equality="true"/>
<contact condim="3" selfcollide="auto" friction=".5" contype="4" conaffinity="5" priority="1" solref=".005 1" solimp=".95 .99 .002"/></flexcomp></worldbody></mujoco>''' % (
            edge, k['length'] / 2 - 0.012, ''.join('<body mocap="true" name="gripper%d" pos="%g %g %g"><geom name="tool%d" type="sphere" size="%g" rgba=".95 .65 .12 1" contype="2" conaffinity="1"/></body>'
                                                  % (i, *p, i, GRIP if i < 2 else FINGER) for i, p in enumerate(start)),
            ' '.join('%.6g' % x for x in V.ravel()), ' '.join(map(str, np.ravel(T))), THICK / 2)
        s = mujoco.MjSpec.from_string(xml)
        core = np.flatnonzero((abs(P[:, 0]) < 0.075) & (abs(P[:, 1]) < k['length'] / 2 - 0.05))
        for i in range(len(P)):                                         # the core weighs 90 g, the rest 40 g
            s.body('brief_%d' % i).mass = 0.090 / len(core) + 0.040 / len(P) if i in core else 0.040 / len(P)
        for n, (chain, short, stiff) in enumerate(((right, 0.80, LEG), (left, 0.80, LEG), (waist, 0.88, WAIST), (belly, 0.88, WAIST))):      # elastic, sewn on stretched
            if n < 2 and self.every > 1:
                chain = [chain[i] for i in sorted({*range(0, len(chain), self.every), len(chain) - 1})]
            if self.elastic:
                t = s.add_tendon(name='elastic%d' % n, stiffness=[stiff * self.elastic, 0, 0], damping=[0.2, 0, 0], width=0.002, rgba=[0.3, 0.55, 0.85, 1])
                long = sum(np.linalg.norm(P[a] - P[b]) for a, b in zip(chain, chain[1:]))
                t.springlength = [0, short * long]
                for i in chain:
                    s.body('brief_%d' % i).add_site(name='e%d_%d' % (n, i), size=[0.001, 0, 0], group=4)
                    t.wrap_site('e%d_%d' % (n, i))
        for i in range(2):
            for j in range(3):
                e = s.add_equality(name='hold%d_%d' % (i, j), type=mujoco.mjtEq.mjEQ_CONNECT, objtype=mujoco.mjtObj.mjOBJ_BODY, name1='gripper%d' % i, name2='brief_%d' % self.corner[i][j], active=False)
                e.solref = [0.015, 1]
            x = (-1, 1)[i]
            b = s.worldbody.add_body(name='tab%d' % i, pos=tabs[i], quat=[1, 0, 0, 0] if x > 0 else [0, 0, 0, 1])      # its x axis points outwards, away from the wing
            b.add_freejoint()
            b.explicitinertial, b.mass, b.ipos, b.iquat, b.inertia = True, 0.004, [0, 0, 0], [1, 0, 0, 0], [1e-5, 1e-5, 1e-5]      # rounder than the strip is, or the finger could not turn it steadily
            b.add_geom(name='tab%d' % i, type=mujoco.mjtGeom.mjGEOM_BOX, size=TAB, mass=0.003, rgba=[0.25, 0.55, 0.85, 1], contype=8, conaffinity=1)
            b.add_geom(name='hooks%d' % i, type=mujoco.mjtGeom.mjGEOM_BOX, pos=[0.0165, 0, 0], size=[0.0135, TAB[1], TAB[2]], mass=0.001, rgba=[0.15, 0.35, 0.75, 1], contype=0, conaffinity=4)
            e = s.add_equality(name='finger%d' % i, type=mujoco.mjtEq.mjEQ_WELD, objtype=mujoco.mjtObj.mjOBJ_BODY, name1='gripper%d' % (i + 2), name2='tab%d' % i, active=False)
            e.solref, e.solimp = [0.01, 1], [0.99, 0.999, 0.001, 0.5, 2]
            near = sorted(range(len(P)), key=lambda q: np.linalg.norm(P[q] - [x * k['rear'], at]))[:4]
            for j, q in enumerate(near):
                e = s.add_equality(name='sewn%d_%d' % (i, j), type=mujoco.mjtEq.mjEQ_CONNECT, objtype=mujoco.mjtObj.mjOBJ_BODY, name1='tab%d' % i, name2='brief_%d' % q, active=True)
                e.data[:3] = [x * (V[q][0] - tabs[i][0]), x * (V[q][1] - tabs[i][1]), V[q][2] - tabs[i][2]]
                e.solref = [0.015, 1]
            for j in range(6):
                e = s.add_equality(name='hook%d_%d' % (i, j), type=mujoco.mjtEq.mjEQ_CONNECT, objtype=mujoco.mjtObj.mjOBJ_BODY, name1='tab%d' % i, name2='brief_0', active=False)
                e.solref = [0.012, 1]
        return s

    def bind_cloth(self):
        m, d = self.m, self.d
        self.tool = [m.geom('tool%d' % i).id for i in range(4)]
        self.tab, self.tabgeom, self.hooks = ([f('%s%d' % (n, i)).id for i in range(2)] for f, n in ((m.body, 'tab'), (m.geom, 'tab'), (m.geom, 'hooks')))
        self.body = [g for g in range(m.ngeom) if self.is_human[g]]
        self.arms = [g for g in self.body if any(x in m.geom(g).name for x in ('arm', 'hand'))]
        self.vert = np.array([m.body('brief_%d' % i).id for i in range(len(self.flat))])
        self.hold = [[m.equality('hold%d_%d' % (i, j)).id for j in range(3)] for i in range(2)] + [[m.equality('finger%d' % i).id] for i in range(2)]
        self.hook = np.array([[m.equality('hook%d_%d' % (i, j)).id for j in range(6)] for i in range(2)])
        self.pad, self.offset, self.pull = self.tabgeom, np.zeros((4, 3)), np.zeros((4, 3))
        m.opt.solver, m.opt.iterations = mujoco.mjtSolver.mjSOL_NEWTON, 40
        m.opt.cone, m.opt.impratio = mujoco.mjtCone.mjCONE_ELLIPTIC, 100      # or cloth this light creeps down although it is pressed on firmly enough
        for e in np.flatnonzero(m.eq_type == mujoco.mjtEq.mjEQ_FLEX):      # with the usual softness the cloth stretched to twice its length and more; so it keeps within 4 %
            m.eq_solref[e], m.eq_solimp[e] = [0.006, 1], [0.98, 0.999, 0.001, 0.5, 2]

    # ---------------------------------------------------------------- one step
    def held(self, i):
        return bool(self.d.eq_active[self.hold[i][0]])

    def let_go(self, which):
        for i in which:
            self.d.eq_active[self.hold[i]] = False

    def grips_and_tabs(self, touching):
        m, d = self.m, self.d
        x = d.flexvert_xpos
        if self.taking:
            for i in range(4):
                if self.held(i):
                    continue
                if i < 2:                                               # it closes when the finger is on the cloth
                    c = self.corner[i][0]
                    if np.linalg.norm(x[c] - d.mocap_pos[i]) <= GRIP + 0.012:
                        for e, v in zip(self.hold[i], self.corner[i]):
                            m.eq_data[e, :3], m.eq_data[e, 3:6] = x[v] - d.mocap_pos[i], 0
                        d.eq_active[self.hold[i]], self.offset[i] = True, d.mocap_pos[i] - x[c]
                        self.events.append(('taken', i, round(float(d.time), 2)))
                else:
                    b = self.tab[i - 2]
                    if frozenset((self.tool[i], self.tabgeom[i - 2])) in touching or np.linalg.norm(d.xpos[b] + d.xmat[b].reshape(3, 3) @ [0.024, 0, -TAB[2]] - d.mocap_pos[i]) <= FINGER + 0.004:
                        inv, q, rel = np.zeros(4), np.zeros(4), np.zeros(3)
                        mujoco.mju_negQuat(inv, d.mocap_quat[i])
                        mujoco.mju_mulQuat(q, inv, d.xquat[b])
                        mujoco.mju_rotVecQuat(rel, d.xpos[b] - d.mocap_pos[i], inv)
                        m.eq_data[self.hold[i][0], :10] = [0, 0, 0, *rel, *q]
                        d.eq_active[self.hold[i]] = True
                        self.events.append(('taken', i, round(float(d.time), 2)))
        rows = d.efc_id[:d.nefc] if d.nefc else np.zeros(0)
        eq = d.efc_type[:d.nefc] == 0
        for i in range(4):                                              # what each gripper pulls, smoothed over about 0.1 s
            f = np.zeros(3)
            for e in self.hold[i]:
                if d.eq_active[e]:
                    r = d.efc_force[:d.nefc][eq & (rows == e)]
                    f = f + r[:3] if len(r) >= 3 else f
            self.pull[i] += 0.02 * (f - self.pull[i])
        for t in range(2):
            b = self.tab[t]
            R, inner = d.xmat[b].reshape(3, 3), None
            for j in range(6):
                e = self.hook[t][j]
                if self.stuck[t][j]:
                    f = d.efc_force[:d.nefc][eq & (rows == e)]
                    if len(f) == 3:
                        off, along = float(f @ R[:, 2]), float(np.linalg.norm(f - (f @ R[:, 2]) * R[:, 2]))      # on the tab, towards the cloth: it is being pulled off
                        if off > self.peel or along > self.slide:
                            d.eq_active[e], self.stuck[t][j] = False, False
                            self.events.append(('patch open', (t, j), round(float(d.time), 2), round(off, 2), round(along, 2)))
                elif self.landing == t and self.pressed[t] > PRESS:
                    if inner is None:
                        inner = x[self.front]
                    p = d.xpos[b] + R @ [*PATCHES[j], TAB[2]]
                    q = inner - p
                    near = int(np.argmin((q ** 2).sum(axis=1)))
                    high = abs(q @ R[:, 2])                              # how far the cloth is from the tab's inner side
                    side = np.linalg.norm(q - np.outer(q @ R[:, 2], R[:, 2]), axis=1)
                    if side.min() < 0.7 * GRID and high[near] < self.reach:
                        v = self.front[near]
                        m.eq_obj2id[e] = self.vert[v]
                        m.eq_data[e, :3], m.eq_data[e, 3:6] = [*PATCHES[j], TAB[2]], p - x[v]
                        d.eq_active[e], self.stuck[t][j] = True, True
                        self.events.append(('patch on', (t, j), round(float(d.time), 2)))

    def forces(self):
        m, d, f, out = self.m, self.d, np.zeros(6), dict(cloth=0.0, tab=0.0, tool=0.0, floor=0.0)
        n = d.ncon
        g, flex, self.pressed, touching = d.contact.geom[:n], (d.contact.flex[:n] >= 0).any(axis=1), np.zeros(2), set()
        human, hooks = self.is_human[g].any(axis=1), np.isin(g, self.hooks).any(axis=1)
        tool, tabs = np.isin(g, self.tool).any(axis=1), hooks | np.isin(g, self.tabgeom).any(axis=1)
        for i in np.flatnonzero((human & (flex | tool | tabs)) | hooks | (flex & (g == self.floor).any(axis=1)) | (tool & ~flex)):
            a, b = int(g[i][0]), int(g[i][1])
            if tool[i]:
                touching.add(frozenset((a, b)))
            mujoco.mj_contactForce(m, d, i, f)
            x = float(np.linalg.norm(f[:3]))
            if hooks[i]:
                self.pressed[self.hooks.index(a if a in self.hooks else b)] += x if flex[i] or human[i] else 0
            if human[i] and (flex[i] or tool[i] or tabs[i]):                # not the feet on the floor
                out['cloth' if flex[i] else 'tool' if tool[i] else 'tab'] += x
            elif flex[i] and self.floor in (a, b):
                out['floor'] += x
        self.ticks += 1
        if self.ticks % 10 == 0:                                        # a gripper more than 2 mm inside the person: stopped like one that presses
            self.inside = max(self.inside, -min(self.nearest(i) for i in range(4)))
            if self.inside > 0.002:
                out['tool'] += 100
        return out, touching

    def nearest(self, i, place=None, parts=None):
        """Room between gripper ``i`` (at ``place``) and the person, m; below zero it is inside. MuJoCo works out no force between the two, both are held in place."""
        m, d, was, ft = self.m, self.d, self.d.geom_xpos[self.tool[i]].copy(), np.zeros(6)
        if place is not None:
            d.geom_xpos[self.tool[i]] = place
        x = min(mujoco.mj_geomDistance(m, d, self.tool[i], g, 0.2, ft) for g in (self.body if parts is None else parts))
        d.geom_xpos[self.tool[i]] = was
        return x

    def closed(self, t):
        return int(self.stuck[t].sum())

    def tabs_out(self, t):
        return self.d.xpos[self.tab[t]].copy(), self.d.xmat[self.tab[t]].reshape(3, 3).copy()


# -------------------------------------------------------------------- putting it on
def quat(R):
    q = np.zeros(4)
    mujoco.mju_mat2Quat(q, np.asarray(R, float).ravel())
    return q


def mat(q):
    R = np.zeros(9)
    mujoco.mju_quat2Mat(R, np.asarray(q, float))
    return R.reshape(3, 3)


SIZES = (0.84, 0.92, 1.0, 1.08, 1.16, 1.24, 1.32, 1.40)                 # times the usual widths


def size_for(half_way_round, room=0.045):
    """The smallest size whose wings reach over the front panel with ``room`` m to spare."""
    return next((k for k in SIZES if k * (SHAPE['front'] + SHAPE['rear']) >= half_way_round + room), SIZES[-1])


class Outline:
    """The person's outline at one height: place, direction to the front's middle and inward direction, by the way (m) from the front's middle."""

    def __init__(self, s, z):
        thick, y, up = getattr(s, 'wrong', (0, 0, 0))                    # what the robot believes may be off: thickness (radius), place forward and height of the hips, m
        self.P, self.long, self.z = *way_round(s, z - up), z
        if thick or y:
            c = self.P.mean(axis=0)
            self.P = c + (self.P - c) * (1 + thick / s.hips_r) + [0, y]
            self.long *= 1 + thick / s.hips_r

    def at(self, k, far, out=0.0, z=None):
        """Side ``k`` (0 right, 1 left), ``far`` m from the front's middle, ``out`` m off the skin."""
        n, u = len(self.P), (far if k else self.long - far) / self.long
        i = int(round(u * n)) % n
        a, b = self.P[(i - 12) % n], self.P[(i + 12) % n]
        t = (a - b if k else b - a) / np.linalg.norm(a - b)             # towards the front's middle
        inward = np.array([-t[1], t[0]]) * (-1 if k else 1)
        p = self.P[i]
        mid = self.P.mean(axis=0)
        inward = inward if inward @ (mid - p) > 0 else -inward
        return np.r_[p - inward * out, self.z if z is None else z], np.r_[t, 0.0], np.r_[inward, 0.0]


def feel(s, seed=0, soft=0.003, watch=None):
    """Before a brief is chosen: one hand touches the hips in front, one behind, where the robot believes them (``s.wrong``). From the two places it reckons how thick the person is and
    where they stand, each place wrong by about ``soft`` m because skin gives. The height is not felt. Returns the new ``wrong``, or None if a hand found nothing or met something else."""
    d, (thick, y, up), r = s.d, s.wrong, s.hips_r
    x, z = s.hips[0], s.hips[2] + up
    y0, wide = s.hips[1] + y, s.hips_half + r + 0.14
    ends = [y0 - r - thick - 0.09, y0 + r + thick + 0.09]               # 7 cm off the skin it expects, and more
    go = lambda a, b, t: s.move('feel', np.vstack([a, b, d.mocap_pos[2:]]), t, watch=watch)               # noqa: E731
    low = z - 0.04                                                      # round the person below the arms
    a, b = d.mocap_pos[0].copy(), d.mocap_pos[1].copy()
    if not (go(a + [0, -0.25, 0.2], b + [0, -0.25, 0.2], 1.0) and go([-0.75, ends[0] - 0.05, low], [-0.75, ends[1] + 0.05, low], 2.5) and go([x, ends[0], z], [x + (0.07 if s.who.get('body') == 'real' else 0), ends[1], z], 2.0)):
        return None
    start, found, hips = d.mocap_pos.copy(), [None, None], [s.m.geom(PREFIX + n).id for n in ('hips', 'waist') + (('right_buttock', 'left_buttock') if s.who.get('body') == 'real' else ())]

    def closer(u):
        P = d.mocap_pos.copy()
        for i in range(2):
            if found[i] is None:
                if s.nearest(i, parts=hips) <= 0.0005:
                    found[i] = P[i][1] + (GRIP if i == 0 else -GRIP)
                else:
                    P[i][1] = start[i][1] + (0.16 * u if i == 0 else -0.16 * u)
        return P, d.mocap_quat.copy()
    if not s.move('feel', closer, 5.0, watch=watch, until=lambda: None not in found) or None in found:
        return None
    a, b = np.array(found) + np.random.default_rng([356, seed, 11]).normal(0, soft, 2)
    return np.array([(b - a) / 2 - r, (a + b) / 2 - s.hips[1], up])


def put_on(s, more, watch=None):
    """The steps, for a scene ``s`` with a taped brief. False: stopped, ``s.stage`` and ``s.why`` say where and why."""
    d, k = s.d, s.shape
    wrong = getattr(s, 'wrong', (0, 0, 0))
    L, r, hips = k['length'] / 2, s.hips_r + wrong[0], s.hips + [0, wrong[1], wrong[2]]
    go = lambda *a, **q: s.move(*a, watch=watch, **q)                                                    # noqa: E731
    here = lambda: d.mocap_pos.copy()                                                                    # noqa: E731
    if not go('settle', here(), 1.5):
        return False
    s.taking = True
    P0, Q0 = here(), d.mocap_quat.copy()

    def take(u):                                                        # towards where the edge and the tab are now
        t = np.array([d.flexvert_xpos[s.corner[i][0]] + [0, -GRIP - 0.004, 0] for i in range(2)] + [d.xpos[b] + d.xmat[b].reshape(3, 3) @ [0.024, 0, -TAB[2] - FINGER] for b in s.tab])
        for i in range(4):
            P0[i] = d.mocap_pos[i] if s.held(i) else P0[i]
            t[i] = P0[i] if s.held(i) else t[i]
        return P0 + (t - P0) * u, Q0
    ok = go('take', take, 2.5)
    s.taking = False
    if not ok or not all(s.held(i) for i in range(4)):
        s.why = getattr(s, 'why', 'a corner was not taken: %s' % [i for i in range(4) if not s.held(i)])
        return False
    rel = [None, None]                                                  # how each finger holds its tab
    for i in range(2):
        a = s.m.eq_data[s.hold[i + 2][0]]
        rel[i] = (a[3:6].copy(), a[6:10].copy())

    def finger(i, place, R):
        """Where finger ``i`` must be so that its tab is at ``place`` with the axes ``R``."""
        back, q = np.zeros(4), np.zeros(4)
        mujoco.mju_negQuat(back, rel[i][1])
        mujoco.mju_mulQuat(q, quat(R), back)
        return place - mat(q) @ rel[i][0], q

    def grip(i, corner, turn):
        """The same for the front's corner ``i``; ``turn``: the outline's direction there, or None in front."""
        up, inward = np.array([0, 0, 1.0]), np.array([0, 1.0, 0]) if turn is None else turn
        R = np.c_[np.cross(-up, inward), -up, inward]                   # on the table: x, y (from the edge to the brief's middle), z (the person's side)
        return corner + R @ s.offset[i], quat(R)

    if not go('lift', here() + [0, 0, 0.25], 1.25) or not go('carry', here() + [0.75, 0, 0], 3.5):
        return False
    foot, lift, tight = s.foot_middle, s.who['lift'], more.get('tight', 0.985)

    fold = more.get('fold', 0.5)                                        # how wide it is held between the legs, times its width: gathered lengthwise, as a caregiver does

    def spread(x, a, b, za, zb, wide=1.0):
        """Front edge ``a`` m in front of the foot's middle and ``za`` high, the tabs ``b`` behind it and ``zb`` high, around ``x``."""
        side = np.array([-1, 1])
        return np.vstack([np.c_[x + side * k['front'] * wide, np.full(2, foot - a), np.full(2, za)] + s.offset[:2], np.c_[x + side * k['rear'] * wide, np.full(2, foot + b), np.full(2, zb)] - np.array([mat(d.mocap_quat[i + 2]) @ rel[i][0] for i in range(2)])])
    low = 0.45 * lift + more.get('low', 0.085)
    if not go('lower beside the foot', spread(-0.70, tight * L, tight * (L - k['panel'] / 2), low, low), 2.75) or not go('leg up', here(), 1.5, leg=(0, 1)):
        return False
    mid = more.get('mid', 0.0)
    if not go('under the foot', here() + [0.70 + mid, 0, 0], 4.5):
        return False
    a, b = 0.70 * L, 0.80 * (L - k['panel'] / 2)
    if not go('past the foot', spread(mid, a, b, lift + 0.16 + np.sqrt(L ** 2 - a ** 2), lift + 0.16 + np.sqrt((L - k['panel'] / 2) ** 2 - b ** 2), fold), 3.0):
        return False
    # up between the legs: the ends turn up, front in front of the person and rear behind
    z = hips[2] + L - k['panel'] / 2 - np.pi / 2 * r - more.get('ease', 0.04) + more.get('high', 0.0)      # height of the tabs, worn
    z = min(z, hips[2] + more.get('top', 0.045))                          # but not further above the hips' widest place than it needs to rest on it: the arms are up there
    top = z + k['panel'] / 2
    line = Outline(s, z)
    s.line, s.z = line, z
    half = line.long / 2
    ys = [min(line.P[:, 1]), max(line.P[:, 1])]
    gap = more.get('gap', 0.07)

    back = more.get('back', 0.03)                                       # the back is pulled up higher than the front, or it hangs below the hips' widest part and the brief slides off

    room = more.get('arms', 0.02)                                       # the front's hands stay so far from the person's arms, which hold the bar in front of the hips

    def between_arms(i, y, z):
        """How wide the front may be held at this height, times its width."""
        x = (-1, 1)[i]
        for w in np.arange(1.0, 0.3, -0.02):
            if s.nearest(i, grip(i, np.array([x * k['front'] * w, y, z]), None)[0], s.arms) >= room:
                return w
        return 0.3

    def ends(dz, gap, wide=1.0):
        P, Q = np.zeros((4, 3)), np.zeros((4, 4))
        for i in range(2):
            x = (-1, 1)[i]
            w = min(wide, *(between_arms(i, ys[0] - gap, top + h) for h in (dz - 0.03, dz, dz + 0.03)))
            P[i], Q[i] = grip(i, np.array([x * k['front'] * w, ys[0] - gap, top + dz]), None)
            P[i + 2], Q[i + 2] = finger(i, np.array([x * k['rear'] * wide, ys[1] + gap, z + dz + (back if wide == 1 else 0)]), np.c_[[x, 0, 0], [0, 0, x], [0, -1, 0]])
        return P, Q
    P, Q = ends(-more.get('wait', 0.24), gap + 0.05, fold)
    if not go('up between the legs', P, 3.0, turn=Q):
        return False
    P, Q = ends(-more.get('loose', 0.03), gap, fold)                    # a little low, so that the strip is loose when the thighs come together
    if not go('up to the waist', P, 3.0, turn=Q):
        return False
    if 'early' in more:                                                 # already pulled up while the thighs are apart, until the grips carry this many N together (card 377)
        P, Q = ends(0, gap, fold)
        if not go('up early', P, 2.0, turn=Q, until=lambda: -s.pull[:, 2].sum() > more['early']):
            return False
    s.sag = [s.under()]
    if not go('leg down', here(), 1.5, leg=(1, 0)):                     # only now: while the leg is up the thighs are apart, with it down a flat strip jams at the knees
        return False
    P, Q = ends(-more.get('loose', 0.03), gap)
    if 'early' in more:                                                 # opened at the height it has
        P[:, 2] = np.maximum(P[:, 2], here()[:, 2])
    if not go('open', P, 1.5, turn=Q):
        return False
    P, Q = ends(0, gap)
    firm = more.get('firm', 1e9 if 'blind' in more else 3.5)
    if not go('up', P, 2.0, turn=Q, until=lambda: -s.pull[:, 2].sum() > firm):      # until the grips carry this much together: the brief itself weighs 1.3 N
        return False
    s.sag.append(s.under())
    lower = P[:, 2].mean() - here()[:, 2].mean()
    z, top = z - lower, top - lower
    line = Outline(s, z)
    half = line.long / 2
    s.line, s.z = line, z

    most, given = 1e9 if 'blind' in more else more.get('give', 1.4), np.zeros((4, 3))

    def give(P):
        """The hands at the tabs give way, 15 mm/s for each N above ``most``, to where the cloth pulls them."""
        for i in (2, 3):
            n = np.linalg.norm(s.pull[i])
            if s.held(i) and s.landing != i - 2 and n > most:
                given[i] += s.pull[i] / n * 0.015 * (n - most) * s.m.opt.timestep
            P[i] += given[i]
        return P

    def path(moves):
        """All four from here; ``moves``: gripper -> its place and direction at 0..1, the others stay."""
        P0, Q0 = d.mocap_pos - given, d.mocap_quat.copy()

        def at(u, yields=True):
            P, Q = P0.copy(), Q0.copy()
            for i, f in moves.items():
                a, b = f(u)
                b = b if b @ Q0[i] >= 0 else -b
                w = min(1.0, u / 0.25)                                  # from where it is onto its path
                P[i] = P0[i] + (a - P0[i]) * w if w < 1 else a
                b = Q0[i] + (b - Q0[i]) * w
                Q[i] = b / np.linalg.norm(b)
            return (give(P), Q) if yields else (P, Q)
        at.bare = lambda u: at(u, False)
        return at
    slack, off, blind = more.get('slack', 0.012), more.get('off', 0.045), 'blind' in more      # blind: the same places, reckoned from the person's measures, without stopping by feel
    land = half - (k['rear'] + 0.005) + slack                          # where the tab should land, from the front's middle

    def corner_at(i, far, out):
        p, t, n = line.at(i, far, out)
        return grip(i, np.r_[p[:2], top], n)

    def tab_at(i, far, out):
        p, t, n = line.at(i, far, out)
        p[2] += back * np.clip((far - land) / (half - k['rear'] * 0.6 - land), 0, 1)
        return finger(i, p, np.c_[t, np.cross(n, t), n])
    snug = more.get('snug', 0.8)

    def tighten(moves, limit):
        """Like ``path``, but each gripper stops for itself where it feels ``limit`` N."""
        f, went, last = path(moves), {i: 0.0 for i in moves}, [0.0]

        def at(u):
            P, Q = d.mocap_pos.copy(), d.mocap_quat.copy()
            Pg = f.bare(0)[0]
            for i in (2, 3):
                P[i] = Pg[i]
            for i in moves:
                a, b = f.bare(went[i])
                back = f.bare(went[i] + 0.3)[0][i] - a[i]                  # the way it goes, level: the cloth pulls against it
                if blind or -s.pull[i] @ back / np.linalg.norm(back) < limit:
                    went[i] += u - last[0]
                    a, b = f.bare(went[i])
                P[i], Q[i] = a[i], b[i]
            last[0] = u
            return give(P), Q
        at.went = went
        return at
    front = k['front'] - slack
    wide = [next((w for w in np.arange(0.05, 0.012, -0.004) if s.nearest(i, corner_at(i, front, w)[0], s.arms) >= room), 0.012) for i in range(2)]      # closer to the hips where an arm is near
    if not go('front on', path({i: (lambda u, i=i: corner_at(i, front, wide[i] - (wide[i] - 0.012) * u)) for i in range(2)}), 2.0):
        return False
    if not go('front snug', tighten({i: (lambda u, i=i: corner_at(i, front + (0 if blind else 0.06) * u, 0.012)) for i in range(2)}, snug), 2.0):
        return False
    s.land = [land, land]
    for i in range(2):
        name = ('right', 'left')[i]
        far = half - k['rear'] * 0.6
        f = tighten({i + 2: lambda u: tab_at(i, far + (land - far) * u, off)}, 1.5 * snug)
        if not go('round %s' % name, f, 3.0):
            return False
        a0 = far + (land - far) * f.went[i + 2]
        f = tighten({i + 2: lambda u: tab_at(i, a0 - (0 if blind else 0.06) * u, off)}, snug)
        if not go('snug %s' % name, f, 2.0):
            return False
        at = s.land[i] = a0 - (0 if blind else 0.06) * f.went[i + 2]
        s.landing = i
        on = lambda: s.closed(i) >= more.get('patches', 5)                                               # noqa: E731
        firmly, on_it = 1e9 if blind else more.get('press', 0.8), path({i + 2: lambda u: tab_at(i, at, off - (off + more.get('deep', 0.03)) * u)})
        gone, before = [0.0], [0.0]

        def press(u):                                                   # the finger goes on only while it feels less than ``press`` N, and back a little when it feels more
            gone[0] = min(1.0, max(0.0, gone[0] + (u - before[0]) * (1 if s.pressed[i] < firmly else -0.3 if s.pressed[i] > 1.5 * firmly else 0)))
            before[0] = u
            return on_it(gone[0])
        ok = go('press %s' % name, press, 3.0, until=on)
        s.landing = None
        if not ok:
            return False
        if s.closed(i) < 3:
            s.why = 'the tab did not stick (%d of 6)' % s.closed(i)
            return False
        s.let_go([i + 2])
        P0, n = here(), line.at(i, at)[2]
        P0[i + 2] -= 0.08 * n
        if not go('let go %s' % name, P0, 0.8):
            return False
    worn = np.array([d.xpos[s.tab[0]][2], d.xpos[s.tab[1]][2], d.flexvert_xpos[int(np.argmin(np.linalg.norm(s.flat, axis=1)))][2]])
    s.let_go([0, 1])
    if not go('let go of the front', here() + np.array([[0, -0.10, -0.05], [0, -0.10, -0.05], [0, 0, 0], [0, 0, 0]]), 1.0):
        return False
    began, mid = d.time, int(np.argmin(np.linalg.norm(s.flat, axis=1)))
    height = lambda: np.array([d.xpos[s.tab[0]][2], d.xpos[s.tab[1]][2], d.flexvert_xpos[mid][2]])       # noqa: E731
    ok = go('stay on', here(), 4.0)
    s.sag.append(s.under())
    s.kept_s, s.slid = d.time - began, float((worn - height()).max())    # how far it came down since the front was let go
    if ok and s.slid > 0.03:
        s.why, ok = 'slid down', False
    if ok and min(s.closed(0), s.closed(1)) < 3:
        s.why, ok = 'a tab came off (%d and %d of 6)' % (s.closed(0), s.closed(1)), False
    return ok
