"""Who sits there. The person of ``../stand_up`` (card 367): the gym's man or woman, free, with own muscles that are only so strong. Different here: the elbows are up, hands at the chest, so that
a belt can pass under the arms; and before they get up they sit, lean forward a little and hold still while the belt goes on."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(1, os.path.join(HERE, '..', 'stand_up'))
os.environ.setdefault('ASSISTIVE_BODY', 'real')                        # the gym's body with real legs, feet and buttocks (card 375); 'tubes': the old one

import mujoco                                                                                            # noqa: E402
import numpy as np                                                                                       # noqa: E402
from scipy.spatial import ConvexHull                                                                     # noqa: E402

import body                                                                                              # noqa: E402
from assistive_mujoco.envs.human_creation import PREFIX                                                  # noqa: E402
from people import GROUPS, draw as draw_person                                                           # noqa: E402,F401
from shape import narrowest, slices                                                                          # noqa: E402
from wrap import SKIN, WIDTH                                                                             # noqa: E402

CROSSED, RAISED = dict(body.ARMS), {}
for side, sign in (('right', 1), ('left', -1)):                       # hands at the chest, elbows up and out
    RAISED.update({'j_%s_shoulder_x' % side: sign * 1.1, 'j_%s_shoulder_y' % side: -0.75, 'j_%s_shoulder_z' % side: sign * 0.5, 'j_%s_elbow' % side: -2.2})
body.ARMS.update(RAISED)
UPRIGHT, FORWARD = 0.05, 0.25                                          # how far the back leans when the person just sits, and while the belt goes on, rad
TRUNK = [PREFIX + k for k in ('chest', 'waist', 'hips')]
BODY = os.environ['ASSISTIVE_BODY']


def draw(person):
    """The people of card 367, new numbers. ``knows``: what the robot gets wrong about them and about the belt."""
    who = draw_person(person)
    r = np.random.default_rng([376, person])
    u = lambda a: float(r.uniform(-a, a))                                                                # noqa: E731
    who['knows'] = dict(x=u(1), y=u(1), z=u(1), lean=u(1), girth=u(1), height=u(1), belt_x=u(1), belt_y=u(1), belt_turn=u(1), handles=[[u(1), u(1), u(1)], [u(1), u(1), u(1)]])      # shares of the largest errors (ERRORS)
    return who


def trunk(m):
    """The trunk's parts: chest, waist, hips, and the buttocks where the body has them."""
    return [m.geom(n).id for n in TRUNK] + [g for g in range(m.ngeom) if m.geom(g).name.endswith('_buttock')]


class Waist:
    """Where the waist is, in the chest's own frame: the narrowest place between hips and ribs, square to the back."""

    def __init__(self, m, d):
        root = m.body(PREFIX + 'chest').id
        O, R = d.xpos[root], d.xmat[root].reshape(3, 3)
        self.m, self.parts = m, [(g, R.T @ (d.geom_xpos[g] - O), R.T @ d.geom_xmat[g].reshape(3, 3)) for g in trunk(m)]
        z = self.parts[1][1][2] + np.linspace(-0.04, 0.03, 29)
        around = [self.round_at(h)[1] for h in z]
        self.at = narrowest(z, around, len(self.parts) > 3)
        self.outline, self.girth = self.round_at(self.at)
        self.ribs = float(self.parts[0][1][2])                         # their widest place
        self.back = float(self.outline[:, 1].max())

    def round_at(self, z):
        p = np.vstack([slices(self.m, g, c, R, h) for h in np.linspace(z - WIDTH / 2, z + WIDTH / 2, 7) for g, c, R in self.parts])
        hull = ConvexHull(p)
        return p[hull.vertices], hull.area

    def in_world(self, pos, mat, p):
        return pos + mat @ p


class Arms:
    """The person's arms are stiff in these simulations. When the belt is on, the person crosses them on the chest, as in card 367: raised elbows would come down in the robot's way when they lean
    forward. The arms' parts turn from one posture to the other, in the scene and in the person's picture of themselves."""

    def __init__(self, who, *models):
        now, self.models, self.way = dict(body.ARMS), models, []
        P = []
        for pose in (RAISED, CROSSED):
            body.ARMS.update(pose)
            P.append(simple(who, UPRIGHT)[0])
        body.ARMS.update(now)
        for b in range(P[0].nbody):
            n = P[0].body(b).name
            if n.startswith(PREFIX) and np.abs(P[0].body_quat[b] - P[1].body_quat[b]).max() + np.abs(P[0].body_pos[b] - P[1].body_pos[b]).max() > 1e-6:
                self.way.append(([m.body(n).id for m in models], [(p.body_pos[b].copy(), p.body_quat[b].copy()) for p in P]))

    def cross(self, u):
        """``u`` 0: raised, 1: crossed."""
        for ids, ((p0, q0), (p1, q1)) in self.way:
            q = q0 + (q1 * (1 if q0 @ q1 >= 0 else -1) - q0) * u
            for m, b in zip(self.models, ids):
                m.body_pos[b], m.body_quat[b] = p0 + (p1 - p0) * u, q / np.linalg.norm(q)


def simple(who, lean):
    """Person and chair alone, in the seated posture: model, data, and the person's picture of themselves."""
    who = dict(who, lean0=lean)
    s = mujoco.MjSpec.from_string('<mujoco><worldbody><geom name="floor" type="plane" size="4 4 .1" contype="3" conaffinity="3"/></worldbody></mujoco>')
    body.add_person(s, who)
    body.add_chair(s, who)
    body.soft_seat(s)
    m = s.compile()
    w = body.Will(m, who)
    q = body.sit(w, who)
    d = mujoco.MjData(m)
    d.qpos[w.bq] = q[w.sq]
    mujoco.mj_forward(m, d)
    return m, d, w


class Sit:
    """The person sits and leans as asked, ``lean`` rad, going there at 0.15 rad/s."""

    def __init__(self, will, lean):
        d = self.w = will
        d = will.d
        self.lean, self.now = lean, lean
        self.y0, self.z0 = float(d.xpos[will.hips][1]), float(d.xpos[will.hips][2])

    def goal(self, t, dt):
        step = np.clip(self.lean - self.now, -0.15 * dt, 0.15 * dt)
        self.now += step
        d = self.w.d
        return dict(com=d.subtree_com[self.w.root][:2].copy(), com_v=np.zeros(2), z=self.z0, z_v=0.0, lean=self.now, lean_v=step / dt, bend=0.0, stay=True, share=0.0, y0=self.y0)
