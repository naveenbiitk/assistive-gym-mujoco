"""A gait belt with handles on a person who sits in a wheelchair and leans forward, for many different people.

The task, the ideal hands that hold the belt all along, the way in between the back and the backrest and the buckle that closes only on touch are
Dot's (dot-tasks draft PR 92, ``experiments/seated_gait_belt/wheelchair.py``). New here: a wide belt with four handles, as used to help people up (Naveen,
23 December 2026), any body size, a belt set to the person's waist, and a pull on the handles at the end.

Not real: ideal hands (no robot), a person who does not react, a buckle that is two balls which stick when they meet, a belt material that nobody measured.
The person is not lifted: the pull shows what the belt does, not whether somebody can stand up with it.
"""
import math
import os

import mujoco
import numpy as np
from scipy.spatial import ConvexHull

from assistive_mujoco.envs.agents.furniture import Wheelchair
from assistive_mujoco.envs.human_creation import PREFIX, BodySize, add_human
from assistive_mujoco.envs.human_params import SITTING_POSE

assert mujoco.__version__ == '4.2.0', 'this experiment is for MuJoCo 4.2.0 only, not %s' % mujoco.__version__

FINER = int(os.environ.get('FINER', 1))                               # 2: half the time step, to see whether the result hangs on it
NX, NY = 25, 3                                                         # points of the belt along and across
STATIONS = (0, 3, 7, 10, 14, 17, 21, 24)                               # the eight places where it is held, at both edges (Dot: seven); the side handles are held, so that they do not press into the waist
HELD = [k * NY + j for k in STATIONS for j in (0, NY - 1)]
NEXT = [k * NY + j for k in (1, 4, 6, 9, 15, 18, 20, 23) for j in (0, NY - 1)]   # a hand's pad is 4 cm wide: it also holds the point beside it, so the belt cannot fold there
HANDLES = (6, 9, 14, 17)                                               # each is sewn on between this row of points and the next: right side, right back, left back, left side
TOOL, SKIN, BALL = 0.009, 0.003, 0.012                                 # radius of a hand's tip, half the belt's thickness, a buckle half
TABLE = np.array([-1.05, 0.075, 0.59])
SEAT = tuple(PREFIX + k for k in ('hips', 'right_buttock', 'left_buttock'))
FRICTION = float(os.environ.get('BELT_FRICTION', '100'))                # MuJoCo's impratio: 100 is true friction (assistive-gym-mujoco PR 98); 10 was used in the tests before it, where pressed cloth still slid a little
SEAT_LOW, SEAT_BACK = 0.4412, 0.0852                                   # where the hips of Dot's person touch the seat (z) and end at the back (y)
BELT = dict(length=0.88, width=0.10, strap=0.05, mass=0.40, handles=True)      # padded and wide at the back and the sides, a narrow strap in front
USUAL = dict(group='usual', gender='female', height=1.0, thickness=1.0, lean=15.0, forward=0.0, reach=0.0, sway=0.0, hz=0.4, rules=0.0, skin=0.45, place=None)      # Dot's person
GROUPS = ('usual', 'leans little', 'sways')
KEYS = ('belt', 'hard', 'chair', 'floor')


def draw(person):
    """Person number ``person``; the three groups take turns. ``lean``: how far the trunk leans forward, degrees. ``forward``: how much further forward or back on the
    seat than Dot's person, m. ``reach``: the arms, from Dot's posture (0, elbows out to the side) to nearly straight forward (1). ``sway``: how far the body swings to each side, m."""
    r, group = np.random.default_rng([92, person]), GROUPS[person % 3]
    return dict(group=group, gender=str(r.choice(['male', 'female'])), height=float(r.uniform(0.9, 1.1)), thickness=float(r.uniform(0.85, 1.25)),
                lean=float(r.uniform(5, 10) if group == 'leans little' else r.uniform(12, 22)), forward=float(r.uniform(-0.02, 0.02)), reach=float(r.uniform(0.3, 0.6) if group == 'leans little' else r.uniform(0.6, 1.0)),
                sway=float(r.uniform(0.005, 0.015)) if group == 'sways' else 0.0, hz=float(r.uniform(0.3, 0.6)))


def surface(m, d, g):
    """Points on geom ``g`` (ball, tube, ellipsoid or convex mesh), world frame, at most 1 cm apart."""
    kind, size, G = m.geom_type[g], m.geom_size[g], mujoco.mjtGeom
    if kind == G.mjGEOM_MESH:
        k = m.geom_dataid[g]
        v = m.mesh_vert[m.mesh_vertadr[k]:m.mesh_vertadr[k] + m.mesh_vertnum[k]].astype(float)
        t = v[ConvexHull(v).simplices]
        n = 1 + int(np.linalg.norm(t - np.roll(t, 1, axis=1), axis=2).max() / 0.01)
        w = np.array([[i, j, n - i - j] for i in range(n + 1) for j in range(n + 1 - i)]) / n
        p = np.unique(np.einsum('wk,tkc->twc', w, t).reshape(-1, 3).round(5), axis=0)
    else:
        t, a = np.meshgrid(np.linspace(-np.pi / 2, np.pi / 2, 61), np.linspace(0, 2 * np.pi, 72, endpoint=False))
        u = np.c_[(np.cos(t) * np.cos(a)).ravel(), (np.cos(t) * np.sin(a)).ravel(), np.sin(t).ravel()]
        p = u * (size if kind == G.mjGEOM_ELLIPSOID else size[0])
        if kind == G.mjGEOM_CAPSULE:
            p = np.vstack([p + [0, 0, h] for h in (-size[1], size[1])] + [p[abs(p[:, 2]) < 0.05 * size[0]] + [0, 0, h] for h in np.linspace(-size[1], size[1], 41)])
    return p @ d.geom_xmat[g].reshape(3, 3).T + d.geom_xpos[g]


def hull(m, d, g):
    """Which way the faces of a convex body part look, and where they are: how far out a point is = the most of ``n @ p + c``."""
    p = surface(m, d, g)
    if m.geom_type[g] == mujoco.mjtGeom.mjGEOM_ELLIPSOID:              # every 9 degrees is enough: 1 mm
        p = p.reshape(61, 72, 3)[::3, ::3].reshape(-1, 3)
    elif m.geom_type[g] == mujoco.mjtGeom.mjGEOM_MESH:                 # its corners alone
        k = m.geom_dataid[g]
        p = m.mesh_vert[m.mesh_vertadr[k]:m.mesh_vertadr[k] + m.mesh_vertnum[k]] @ d.geom_xmat[g].reshape(3, 3).T + d.geom_xpos[g]
    e = np.unique(ConvexHull(p).equations.round(6), axis=0)
    return e[:, :3], e[:, 3]


def unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)


class Scene:
    def __init__(self, who=None, belt=None):
        self.who, self.belt = {**USUAL, **(who or {})}, {**BELT, **(belt or {})}
        self.taking = self.closing = self.pulling = False
        self.loose, self.pace = True, 1.0
        self.peak, self.stage, self.why, self.tension = dict.fromkeys(KEYS, 0.0), '', '', 0.0
        self.near_person, self.near_chair, self.short = 9.0, 9.0, 0.0
        self.person, self.at_peak, self.touch, self.over, self.shut_n = 0.0, ('', ''), '', 0.0, 0.0
        self.build()

    # ------------------------------------------------------------- the scene
    robot, turned = False, (1, 0, 0, 0)

    def start(self):
        """Where the belt's points are at the start: flat on a table."""
        return np.array([[TABLE[0] + u, TABLE[1] + v, TABLE[2] + 0.009] for u, q in zip(self.along, self.across) for v in q])

    def fit(self, s):
        """Anything else that belongs in the scene."""

    def build(self):
        w, b = self.who, self.belt
        L, W = b['length'], b['width']
        self.along = np.linspace(-L / 2, L / 2, NX)
        wide = np.interp(np.abs(np.arange(NX) - NX // 2), [6, 8], [W, b['strap']])
        self.across = wide[:, None] * np.linspace(-0.5, 0.5, NY)
        V = self.start()
        F = [t for k in range(NX - 1) for j in range(NY - 1) for i in [k * NY + j] for t in ([i, i + NY, i + NY + 1], [i, i + NY + 1, i + 1])]
        hands = '' if self.robot else ('<geom name="table" type="box" pos="%g %g %g" size=".53 .15 .025" rgba=".72 .52 .34 1"/><geom name="tableleg" type="box" pos="%g %g .27" size=".05 .05 .27" rgba=".6 .42 .28 1"/>'
                                       % (TABLE[0], TABLE[1], TABLE[2] - 0.025, TABLE[0], TABLE[1])) + ''.join('<body name="hand%d" mocap="true" pos="%g %g %g"><geom name="tool%d" type="sphere" size="%g" rgba=".97 .63 .12 1" contype="2" conaffinity="8"/></body>'
                        % (i, V[v][0], V[v][1], V[v][2] + 0.05, i, TOOL) for i, v in enumerate(HELD))
        s = mujoco.MjSpec.from_string('''<mujoco><option timestep=".002" integrator="discrete" solver="Newton" iterations="50" cone="elliptic" impratio="%g"/>
<visual><global offwidth="1080" offheight="810"/><headlight ambient=".45 .45 .45" diffuse=".35 .35 .35" specular=".05 .05 .05"/></visual>
<asset><texture name="sky" type="skybox" builtin="flat" rgb1=".93 .95 .97" rgb2=".93 .95 .97" width="64" height="64"/></asset>
<worldbody><light pos="-1.5 -2 3" dir=".4 .6 -1" diffuse=".55 .55 .55"/>
<geom name="floor" type="plane" size="4 4 .1" rgba=".90 .92 .94 1"/>
%s
<flexcomp name="belt" type="direct" dim="2" point="%s" element="%s" radius="%g" mass="%g" rgba=".13 .33 .62 1"><edge equality="true"/>
<elasticity elastic2d="bend" young="1e6" poisson=".3" thickness=".003" damping=".01"/>
<contact condim="3" selfcollide="none" friction=".6" contype="4" conaffinity="1" solref=".02 1"/></flexcomp></worldbody></mujoco>'''
                                             % (FRICTION, hands, ' '.join('%.6g' % x for x in V.ravel()), ' '.join(map(str, np.ravel(F))), SKIN, b['mass']))
        G, E, B = mujoco.mjtGeom, mujoco.mjtEq.mjEQ_CONNECT, mujoco.mjtObj.mjOBJ_BODY
        self.fit(s)
        for i, v in enumerate(HELD):
            s.body('belt_%d' % v).add_geom(name='pad%d' % i, type=G.mjGEOM_SPHERE, size=[0.006, 0, 0], mass=0.0004, rgba=[0.13, 0.33, 0.62, 1], contype=8, conaffinity=2)
            s.add_equality(name='hold%d' % i, type=E, objtype=B, name1='hand%d' % i, name2='belt_%d' % v, active=False).solref = [0.012, 1]
            s.add_equality(name='wide%d' % i, type=E, objtype=B, name1='hand%d' % i, name2='belt_%d' % NEXT[i], active=False).solref = [0.012, 1]
        self.ends = [1, (NX - 1) * NY + 1]
        for j, v in enumerate(self.ends):
            s.body('belt_%d' % v).add_geom(name='buckle%d' % j, type=G.mjGEOM_SPHERE, size=[BALL, 0, 0], mass=0.004, rgba=[0.12, 0.12, 0.13, 1], contype=16, conaffinity=17)
        for j, n in ((0, 'buckle'), (-1, 'buckle_up'), (1, 'buckle_low')):      # as wide as the strap
            s.add_equality(name=n, type=E, objtype=B, name1='belt_%d' % (self.ends[0] + j), name2='belt_%d' % (self.ends[1] + j), active=False).solref = [0.01, 1]
        self.handle_rows, self.held, self.stations = HANDLES if b['handles'] else (), HELD, STATIONS
        step, high, out = L / (NX - 1), W * 0.36, 0.045
        for n, k in enumerate(self.handle_rows):                       # a sewn patch with a loop that stands off the belt, room for a hand behind it
            mid = V[[k * NY + 1, (k + 1) * NY + 1]].mean(axis=0)
            h = s.worldbody.add_body(name='handle%d' % n, pos=mid, quat=self.turned)
            h.add_freejoint()
            kw = dict(contype=0, conaffinity=1, rgba=[0.93, 0.42, 0.10, 1], density=300)
            for name, a, c in (('low', [0, -high, 0.004], [0, -high, out]), ('up', [0, high, 0.004], [0, high, out]), ('bar', [0, -high, out], [0, high, out])):
                h.add_geom(name='%s%d' % (name, n), type=G.mjGEOM_CAPSULE, size=[0.0065, 0, 0], fromto=[*a, *c], **kw)
            h.add_geom(name='patch%d' % n, type=G.mjGEOM_BOX, size=[step / 2, W / 2, 0.0035], pos=[0, 0, 0.001], contype=0, conaffinity=0, rgba=[0.09, 0.22, 0.44, 1], density=300)
            for q, (dk, j) in enumerate(((0, 0), (0, NY - 1), (1, 0), (1, NY - 1))):
                s.add_equality(name='sewn%d_%d' % (n, q), type=E, objtype=B, name1='handle%d' % n, name2='belt_%d' % ((k + dk) * NY + j), active=True).solref = [0.01, 1]
        pose = dict(SITTING_POSE)
        lean = math.radians(w['lean'])
        pose.update(j_waist_x=-lean, **{'j_%s_%s' % (side, k): (sign if k == 'shoulder_x' else 1) * (a + (b - a) * w['reach'])
                                             for side, sign in (('right', 1), ('left', -1)) for k, a, b in (('shoulder_x', 1.0, 0.75), ('shoulder_y', 0.0, -0.75), ('elbow', -1.48, -0.75))})
        Wheelchair.add_to_scene(s, arm_mount=False)
        usual = w['height'] == 1 and w['thickness'] == 1
        add_human(s, w['gender'], [], pose=pose, gravcomp=1.0, size=None if usual else BodySize(None, w['thickness'], w['height']))
        chest = s.body(PREFIX + 'chest')
        chest.quat = [math.cos(lean / 2), math.sin(lean / 2), 0, 0]
        chest.mocap = True                                             # the whole body can sway; nothing else moves
        for g in s.geoms:
            if g.name.startswith(PREFIX):
                g.rgba = [0.80, 0.62, 0.50, 1]
            if g.name == 'furniture/wheelchair_visual':
                g.rgba = [0.30, 0.33, 0.37, 1]
        s.option.timestep = 0.002 / FINER
        m = s.compile()
        d = mujoco.MjData(m)
        mujoco.mj_forward(m, d)
        seat = np.vstack([surface(m, d, g) for g in range(m.ngeom) if m.geom(g).name in SEAT])      # onto the seat, as far back as Dot's person
        move = np.array([0, SEAT_BACK - w['forward'] - seat[:, 1].max(), SEAT_LOW - seat[:, 2].min()])
        if w['place'] is not None:                                     # a person told wrong: the middle of the waist is to be there
            move = move + self.shift_to(m, d, move, w['place'])
        chest.pos = np.asarray(chest.pos) + move
        fist = np.mean([d.geom_xpos[m.geom(PREFIX + k + '_hand').id] for k in ('left', 'right')], axis=0) + move
        y, z = fist[1] - m.geom_size[m.geom(PREFIX + 'left_hand').id][0] - 0.022, fist[2]
        x = abs(d.geom_xpos[m.geom(PREFIX + 'left_hand').id][0]) + 0.10
        for a, c in (([-x, y, z], [x, y, z]), ([-x, y, z], [-x, y, 0.03]), ([x, y, z], [x, y, 0.03])):      # the bar the person holds, where the hands reach
            s.worldbody.add_geom(type=G.mjGEOM_CAPSULE, size=[0.022, 0, 0], fromto=[*a, *c], rgba=[0.62, 0.65, 0.68, 1], contype=1, conaffinity=1)
        self.m, self.d, self.bar, self.pose = s.compile(), None, (float(y), float(z), float(x)), pose
        m = self.m
        self.d = d = mujoco.MjData(m)
        mujoco.mj_forward(m, d)
        ids = lambda kind, names: np.array([kind(n).id for n in names], int)                             # noqa: E731
        self.tool, self.pad = ids(m.geom, ['tool%d' % i for i in range(len(HELD))]), ids(m.geom, ['pad%d' % i for i in range(len(HELD))])
        self.hold, self.ball = ids(m.equality, ['hold%d' % i for i in range(len(HELD))]), ids(m.geom, ['buckle0', 'buckle1'])
        self.wide = ids(m.equality, ['wide%d' % i for i in range(len(HELD))])
        self.buckle, self.floor = m.equality('buckle').id, m.geom('floor').id
        self.plate = np.array([self.buckle, m.equality('buckle_up').id, m.equality('buckle_low').id])
        self.hand = m.body_mocapid[ids(m.body, ['hand%d' % i for i in range(len(HELD))])]
        self.root = m.body_mocapid[m.body(PREFIX + 'chest').id]
        self.root0 = d.mocap_pos[self.root].copy()
        self.handle = ids(m.body, ['handle%d' % n for n in range(len(self.handle_rows))])
        m.eq_solref[:], m.eq_solimp[:] = [0.004, 1], [0.95, 0.99, 0.001, 0.5, 2]      # firm: MuJoCo's usual ones let so light a belt stretch by centimetres under a pull
        m.flex_solref[0], m.flex_solimp[0] = [0.004, 1], [0.95, 0.99, 0.001, 0.5, 2]
        m.eq_solref[np.r_[self.hold, self.wide]] = [0.012, 1]
        for n in range(len(self.handle_rows)):                         # the patch is sewn to the belt where it lies on it
            for q in range(4):
                e = m.equality('sewn%d_%d' % (n, q)).id
                m.eq_data[e, :3] = d.xmat[m.eq_obj1id[e]].reshape(3, 3).T @ (d.xpos[m.eq_obj2id[e]] - d.xpos[m.eq_obj1id[e]])
                m.eq_data[e, 3:6] = 0
        n = m.ngeom + 1
        self.is_human, self.is_chair, self.is_hard = (np.zeros(n, bool) for _ in range(3))
        name = lambda g: m.geom(g).name                                                                  # noqa: E731
        solid = [g for g in range(m.ngeom) if m.geom_contype[g] or m.geom_conaffinity[g]]
        self.is_human[[g for g in solid if name(g).startswith(PREFIX)]] = True
        self.is_chair[[g for g in solid if name(g).startswith('furniture/')]] = True
        self.is_hard[[g for g in solid if name(g)[:3] in ('low', 'up0', 'up1', 'up2', 'up3', 'bar') and m.geom_bodyid[g] in self.handle] + list(self.ball)] = True
        self.limbs = np.array([g for g in solid if self.is_human[g] and (m.geom_type[g] in (2, 3, 4) or name(g).split('_')[-1] in ('thigh', 'shin', 'foot'))])
        self.pieces = np.array([g for g in solid if self.is_chair[g]])
        self.trunk = ids(m.geom, [PREFIX + k for k in ('chest', 'waist', 'hips')] + [n for n in SEAT[1:] if mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_GEOM, n) >= 0])
        self.flesh = {int(g): surface(m, d, g) for g in self.trunk if m.geom_type[g] not in (2, 3)}
        self.hulls = {int(g): hull(m, d, g) for g in {*self.trunk, *self.limbs} if m.geom_type[g] not in (2, 3)}
        if w['rules']:
            m.flex_friction[:, 0] = w['skin']
            m.geom_friction[np.flatnonzero(self.is_human[:-1] | self.is_hard[:-1]), 0] = w['skin']      # MuJoCo takes the larger of the two; the body's own number was 1.0
        self.offset = np.array([0, 0, 0.015])                          # from the belt to a hand's middle, before the hands turn
        self.measure()

    def shift_to(self, m, d, move, place):
        """How much further the body has to go for the middle of its waist (y, z) to be at ``place`` = (x, y, z)."""
        q = Scene.__new__(Scene)
        q.m, q.d, q.belt = m, d, self.belt
        q.trunk = np.array([m.geom(PREFIX + k).id for k in ('chest', 'waist', 'hips')] + [m.geom(n).id for n in SEAT[1:] if mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_GEOM, n) >= 0])
        q.flesh = {int(g): surface(m, d, g) for g in q.trunk if m.geom_type[g] not in (2, 3)}
        q.measure()
        return np.asarray(place) - (np.array([0.0, q.mid[1], q.waist_z]) + move)

    def section(self, z):
        """The points of the trunk at height ``z``, seen from above."""
        m, d, out, a = self.m, self.d, [], np.linspace(0, 2 * np.pi, 49)[:-1]
        for g in self.trunk:
            if g in self.flesh:
                p = self.flesh[g]
                out.append(p[abs(p[:, 2] - z) < 0.004, :2])
                continue
            r, half = m.geom_size[g][:2]
            for t in np.linspace(-half, half, 9):
                c = d.geom_xpos[g] + t * d.geom_xmat[g].reshape(3, 3)[:, 2]
                if abs(z - c[2]) < r:
                    q = math.sqrt(r * r - (z - c[2]) ** 2)
                    out.append(np.c_[c[0] + q * np.cos(a), c[1] + q * np.sin(a)])
        return np.vstack(out)

    def out_of(self, g, p):
        """How far the points ``p`` are outside the convex part ``g``. The body moves only as a whole (it sways about the chest), so the faces go along with the chest."""
        n, c = self.hulls[int(g)]
        R, here = self.d.geom_xmat[g].reshape(3, 3), self.d.geom_xpos[g]
        if not hasattr(self, 'first'):
            self.first = {}
        R0, x0 = self.first.setdefault(int(g), (R.copy(), here.copy()))
        return ((p - here) @ R @ R0.T @ n.T + (n @ x0 + c)).max(axis=1)

    def round_at(self, z):
        """The trunk's outline where a belt of this width would lie at height ``z``: outline points, and the way round it, m."""
        p = np.vstack([self.section(h) for h in np.linspace(z - self.belt['width'] / 2, z + self.belt['width'] / 2, 7)])
        h = ConvexHull(p)
        return p[h.vertices], h.area

    def measure(self):
        """Where this person's waist is (the narrowest place between hips and ribs) and how far it is round it."""
        z = self.d.geom_xpos[self.trunk[1]][2] + np.linspace(-0.04, 0.03, 29)
        r = [self.round_at(h)[1] for h in z]
        self.waist_z, self.ribs_z = float(z[int(np.argmin(r))]), float(self.d.geom_xpos[self.trunk[0]][2])      # ribs: their widest place
        self.outline, self.waist = self.round_at(self.waist_z)
        self.back_y, self.mid = float(self.outline[:, 1].max()), self.outline.mean(axis=0)
        self.mid = np.array([0.0, (self.outline[:, 1].max() + self.outline[:, 1].min()) / 2])

    # ------------------------------------------------------------- shapes of the belt
    def sheet(self, line, normal, z):
        """Belt points for its middle line ``line`` (NX, 2) seen from above, upright at height ``z``; and which way each hand looks."""
        v = np.array([[*p, h - w] for p, h, q in zip(line, np.broadcast_to(z, NX), self.across) for w in q])      # turned so that the handles are outside
        return v[HELD], np.repeat(np.c_[normal, np.zeros(NX)][list(STATIONS)], 2, axis=0)

    def flat(self, x, y, z, turn):
        """The belt straight, its handles up (``turn`` 0) or to the back (1)."""
        a = turn * math.pi / 2
        v = np.array([[x + u, y + w * math.cos(a), z - w * math.sin(a)] for u, q in zip(self.along, self.across) for w in q])
        return v[HELD], np.tile([0, math.sin(a), math.cos(a)], (len(HELD), 1))

    def arc(self, theta, back, z):
        r, u = self.belt['length'] / (2 * theta), np.linspace(-theta, theta, NX)
        n = np.c_[np.sin(u), np.cos(u)]
        return self.sheet(n * r + [0, back - r], n, z)

    def closed(self, z, gap=0.0235):
        return self.sheet(*self.closed_line(gap), z)

    def closed_line(self, gap=0.0235):
        """The belt's middle line round the waist: the person's outline, blown up to the belt's length, the ends ``gap`` apart in front."""
        c, p = self.mid, self.outline
        a = np.unwrap(np.arctan2(p[:, 0] - c[0], p[:, 1] - c[1]))
        o = np.argsort(a % (2 * np.pi))
        p = p[o]
        n0 = unit(p - c)
        lo, hi, want = -0.05, 0.30, self.belt['length'] + gap
        for _ in range(40):                                            # as much further out all round as the belt's length needs
            e = (lo + hi) / 2
            q = p + e * n0
            around = np.linalg.norm(np.roll(q, -1, axis=0) - q, axis=1).sum()
            lo, hi = (e, hi) if around < want else (lo, e)
        q = np.vstack([q, q[:1]])
        ang = np.unwrap(np.arctan2(q[:, 0] - c[0], q[:, 1] - c[1]))
        front = np.pi if ang[0] <= np.pi <= ang[-1] else np.pi - 2 * np.pi if ang[0] <= -np.pi <= ang[-1] else np.pi
        s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]
        at = (np.interp(front, ang, s) + gap / 2 + np.linspace(0, self.belt['length'], NX)) % s[-1]
        line = np.c_[np.interp(at, s, q[:, 0]), np.interp(at, s, q[:, 1])]
        return line, unit(line - c)

    # ------------------------------------------------------------- one step
    def forces(self):
        m, d, f, n = self.m, self.d, np.zeros(6), self.d.ncon
        g, dist = d.contact.geom[:n], d.contact.dist[:n]
        cloth = (d.contact.flex[:n] >= 0).any(axis=1)
        hard, human, chair = self.is_hard[g].any(axis=1), self.is_human[g].any(axis=1), self.is_chair[g].any(axis=1)
        out, most = dict.fromkeys(KEYS, 0.0), 0.0
        self.touch = ''
        for i in np.flatnonzero((cloth | hard) & (human | chair | (g == self.floor).any(axis=1))):
            mujoco.mj_contactForce(m, d, i, f)
            x = float(np.linalg.norm(f[:3]))
            if human[i] and x > most:
                most, self.touch = x, ('belt' if cloth[i] else 'handle') + ' on ' + next((m.geom(int(k)).name for k in g[i] if k >= 0 and self.is_human[k]), '')
            out['chair' if chair[i] else 'belt' if human[i] and cloth[i] else 'hard' if human[i] else 'floor'] += x
        if self.taking:
            meet = {frozenset(map(int, p)) for p, q in zip(g, dist) if q <= 0.0005}
            for i, e in enumerate(self.hold):
                p, q = d.geom_xpos[self.tool[i]], d.geom_xpos[self.pad[i]]
                if not d.eq_active[e] and frozenset((int(self.tool[i]), int(self.pad[i]))) in meet and -0.003 <= np.linalg.norm(p - q) - TOOL - 0.006 <= 0.001:
                    m.eq_data[e, :6] = [*(q - p), 0, 0, 0]
                    m.eq_data[self.wide[i], :6] = [*(d.xpos[m.eq_obj2id[self.wide[i]]] - p), 0, 0, 0]
                    d.eq_active[[e, self.wide[i]]] = True
        if self.closing and not d.eq_active[self.buckle]:
            p = d.geom_xpos[self.ball]
            to, V = p[1] - p[0], d.flexvert_xpos
            gap, to = np.linalg.norm(to) - 2 * BALL, unit(to)
            meet = any({int(a), int(b)} == {int(self.ball[0]), int(self.ball[1])} and q <= 0.0005 for (a, b), q in zip(g, dist))
            straight = min(unit(p[0] - V[self.ends[0] + NY]) @ to, -unit(p[1] - V[self.ends[1] - NY]) @ to)
            speed = np.linalg.norm(p - self.before, axis=1).max() / m.opt.timestep
            self.last_try = dict(gap=float(gap), straight=float(straight), speed=float(speed))
            if meet and -0.003 <= gap <= 0.001 and straight >= 0.60 and speed <= 0.08:                    # Dot's conditions
                for e, w in zip(self.plate, (0, -1, 1)):
                    for k, (b, end) in enumerate(((m.eq_obj1id[e], 0), (m.eq_obj2id[e], -1))):
                        m.eq_data[e, 3 * k:3 * k + 3] = p.mean(axis=0) - [0, 0, w * self.across[end][-1]] - d.xpos[b]
                    d.eq_active[e] = True
                self.loose = False
                m.geom_conaffinity[self.ball] = 1                      # the two halves are now one thing
        self.before = d.geom_xpos[self.ball].copy()
        if d.eq_active[self.buckle]:
            self.tension = float(np.linalg.norm(d.efc_force[(d.efc_type == 0) & np.isin(d.efc_id, self.plate)].reshape(-1, 3).sum(axis=0)))
        self.now, self.most_touch = out, most
        return out

    def clearances(self):
        """How near the hands come to the person and to the chair, m (they are moved by force and would go through both)."""
        m, d = self.m, self.d
        p, self.near_now = d.geom_xpos[self.tool], 9.0
        for g in self.limbs:
            if g in self.hulls:
                gap = float(self.out_of(g, p).min()) - TOOL
            else:
                a, v = d.geom_xmat[g].reshape(3, 3)[:, 2], p - d.geom_xpos[g]
                k = np.clip(v @ a, -m.geom_size[g][1], m.geom_size[g][1]) if m.geom_type[g] == 3 else np.zeros(len(v))
                gap = float((np.linalg.norm(v - k[:, None] * a, axis=1) - m.geom_size[g][0]).min()) - TOOL
            self.near_now = min(self.near_now, gap)
            if gap < self.near_person:
                self.near_person, self.near_limb = gap, m.geom(g).name
        for t, q in zip(self.tool, p):
            for g in self.pieces[np.linalg.norm(d.geom_xpos[self.pieces] - q, axis=1) - m.geom_rbound[self.pieces] < 0.03]:
                gap = float(mujoco.mj_geomDistance(m, d, int(t), int(g), 0.03, None))
                self.near_now, self.near_chair = min(self.near_now, gap), min(self.near_chair, gap)

    def place(self, p, look):
        d = self.d
        d.mocap_pos[self.hand] = p + 0.015 * look
        along = unit(np.c_[look[:, 1] + look[:, 2], -look[:, 0], np.zeros(len(look))])                      # the belt's direction at each hand
        for i, h in enumerate(self.hand):
            mujoco.mju_mat2Quat(d.mocap_quat[h], np.c_[along[i], np.cross(look[i], along[i]), look[i]].ravel())

    def move(self, name, seconds, to=None, pull=None, watch=None):
        """The hands go softly to ``to`` = (belt points, which way they look), or along a way ``to``: share of the way -> that. ``pull`` (from, to): newtons on all handles together, up and a little forward."""
        m, d, n = self.m, self.d, int(round(seconds / self.m.opt.timestep))
        p0, n0 = getattr(self, 'at', None) or (None, None) if self.robot else getattr(self, 'at', None) or (d.mocap_pos[self.hand] - self.offset, np.tile([0, 0, 1.0], (len(HELD), 1)))
        p1, n1 = to if to is not None and not callable(to) else (p0, n0)
        self.stage = name
        k, done, waited = -1, 0.0, 0.0                                 # done: how many of the n steps; as many as k + 1 unless the gripper feels a touch and slows down
        while done < n - 1e-6:
            k, done, waited = k + 1, done + self.pace, waited + 1 - self.pace
            if waited * m.opt.timestep > 3:                            # it does not wait for ever
                self.pace = 1.0
            u = min(done / n, 1.0)
            u = u * u * (3 - 2 * u)
            if self.robot:
                p, look = self.steer(u, to)
            else:
                p, look = to(u) if callable(to) else (p0 + (p1 - p0) * u, unit(n0 + (n1 - n0) * u))
                self.place(p, look)
            if self.who['sway']:
                a = 2 * math.pi * self.who['hz'] * d.time
                soft = min(1.0, d.time / 2)
                d.mocap_pos[self.root] = self.root0 + soft * self.who['sway'] * np.array([math.sin(a), 0.5 * math.sin(1.3 * a), 0])
            if pull is not None:
                x = pull[0] + (pull[1] - pull[0]) * u
                d.xfrc_applied[self.handle, :3] = x / len(self.handle) * np.array([0, -math.sin(0.3), math.cos(0.3)])
            t = d.time
            mujoco.mj_step(m, d)
            if d.time <= t or not np.isfinite(d.qpos).all():
                self.why = 'unstable'
                return False
            out = self.forces()
            if not self.pulling and self.loose:                        # once it is closed it is meant to press
                for q, x in out.items():
                    self.peak[q] = max(self.peak[q], x)
            if k % (10 * FINER) == 0:
                self.clearances()
            if watch is not None and k % 50 == 0:
                watch(self)
            if self.who['rules']:                                      # every run goes on to its end and keeps its highest force
                self.count(out)
                if self.peak['floor'] > 0.1:
                    self.why = 'the belt falls down'
                    return False
            elif not self.pulling:
                bad = ('a hand goes into the person' if self.near_person < -0.001 else 'a hand goes into the chair' if self.near_chair < -0.001 else
                       'belt and handles press over 10 N' if self.loose and self.peak['belt'] + self.peak['hard'] > 10 else 'the belt catches on the chair' if self.peak['chair'] > 10 else 'the belt falls down' if self.peak['floor'] > 0.1 else '')
                if not bad and self.robot:
                    bad = 'the robot presses over 10 N on the person' if self.peak['robot'] > 10 or self.loose and self.peak['robot'] + self.peak['belt'] + self.peak['hard'] > 10 else 'the robot presses over 10 N on the chair' if self.peak['robot_chair'] > 10 else ''
                if bad:
                    self.why = bad
                    return False
            if self.closing and d.eq_active[self.buckle]:
                break
        self.at = (p, look)
        return True

    def count(self, out):
        """Robot, belt and handles on the person until the buckle is shut; from then on the belt is meant to press, and only the robot counts."""
        x = out.get('robot', 0.0) + (out['belt'] + out['hard'] if self.loose else 0.0)
        self.over += self.m.opt.timestep * (x > 10)
        if x > self.person:
            self.person, self.at_peak = x, (self.stage, self.touch)
        if not self.loose and not self.pulling:
            self.shut_n = max(self.shut_n, out['belt'] + out['hard'])

    def let_go(self):
        self.d.eq_active[np.r_[self.hold, self.wide]] = False

    def off(self):
        """Where the hands go when they have let go: 3 cm outwards, or as far as the chair leaves room."""
        p, look = self.at
        free = np.array([min([0.04] + [float(mujoco.mj_geomDistance(self.m, self.d, int(t), int(g), 0.04, None)) for g in self.pieces[np.linalg.norm(self.d.geom_xpos[self.pieces] - self.d.geom_xpos[t], axis=1) - self.m.geom_rbound[self.pieces] < 0.05]]) for t in self.tool])
        return p + np.clip(free - 0.006, 0, 0.03)[:, None] * look, look

    def tighten(self, until, z, most=0.30, speed=0.03, watch=None):
        """Pull the strap through the buckle, ``speed`` m/s, until it is ``until`` newtons tight. The hands go along with the belt."""
        m, force = self.m, 0.0
        while self.short < most and force < until:
            self.short += speed * 0.1
            m.eq_data[self.plate, 0] -= speed * 0.1 / 2
            m.eq_data[self.plate, 3] += speed * 0.1 / 2
            if self.near_now < 0.004 and self.d.eq_active[self.hold].any():      # no room left for the hands: they let go and move off, the strap is pulled on
                self.let_go()
                if not self.move('tighten', 0.3, self.off(), watch=watch):
                    return False
            if not self.move('tighten', 0.1, self.closed(z, 0.0235 - self.short) if self.d.eq_active[self.hold].any() else None, watch=watch):
                return False
            force += 0.4 * (self.tension - force)
        return self.move('tighten', 0.3, watch=watch)

    # ------------------------------------------------------------- the end
    def looks(self):
        """The belt now: height of its middle, how much of the way round it goes, how upright it is, the free room behind each handle."""
        V = self.d.flexvert_xpos.reshape(NX, NY, 3)
        c = V[:, 1]
        root = self.d.mocap_pos[self.root] - self.root0
        a = np.unwrap(np.arctan2(c[:, 0] - self.mid[0] - root[0], c[:, 1] - self.mid[1] - root[1]))
        deep = min(float((np.linalg.norm(v - np.clip(v @ a, -h, h)[:, None] * a, axis=1) - r).min()) for v, a, r, h in
                   ((self.d.flexvert_xpos - self.d.geom_xpos[g], self.d.geom_xmat[g].reshape(3, 3)[:, 2], *self.m.geom_size[g][:2]) for g in self.trunk if g not in self.hulls))
        deep = min([deep] + [float(self.out_of(g, self.d.flexvert_xpos).min()) for g in self.trunk if g in self.hulls])
        E = self.m.flex_edge
        long = float((np.linalg.norm(self.d.flexvert_xpos[E[:, 0]] - self.d.flexvert_xpos[E[:, 1]], axis=1) / self.m.flexedge_length0).max())
        return dict(deep=deep, long=long, z=float(c[:, 2].mean()), low=float(c[:, 2].min()), high=float(c[:, 2].max()), around=float(abs(a[-1] - a[0]) / (2 * np.pi)), upright=float(unit(V[:, 0] - V[:, 2])[:, 2].min()))
