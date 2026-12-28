"""The task's sleeve on any finer mesh (hub card #518). ASSISTIVE_CLOTH_MESH=n: every side of every triangle cut into n, so n * n triangles for each old one.

Card #512's rule (tools/firm_contacts/finer.py, n = 2), for any n: the old points keep their numbers and are the only ones that the methods and the counting see. The free points together weigh what they
weighed, and the edges are n * n times as unyielding, because an edge's stiffness goes with its points' mass: so the cloth stretches as before. The weak bending springs stay between the old points.

The hand holds three old points, 6 cm apart. On today's mesh the cloth between them is one straight side, so the hand carries a bar of 11 cm; on a finer mesh that stretch of the edge is slack cloth.
ASSISTIVE_GRIP=bar: the new points between the held ones are held as well, which gives the bar back. All of them together weigh and hold what the old three did (card #531).
"""
import os

import mujoco
import numpy as np

from tools.skin_contact import skin

NAME = 'ASSISTIVE_CLOTH_MESH'


def chosen():
    return int(os.environ.get(NAME) or 1)


def cut_in(triangles, n):
    """The new triangles, n * n for each old one, and for every new point its place: {old point: share}."""
    old, new, places, out = int(np.max(triangles)) + 1, {}, [], []

    def point(corners, share):
        key = tuple(sorted((c, s) for c, s in zip(corners, share) if s))
        if len(key) == 1:
            return key[0][0]
        if key not in new:
            new[key] = old + len(new)
            places.append({c: s / n for c, s in key})
        return new[key]
    for corners in np.asarray(triangles).tolist():
        at = {(i, j): point(corners, (n - i - j, i, j)) for i in range(n + 1) for j in range(n + 1 - i)}
        for i in range(n):
            for j in range(n - i):
                out.append((at[i, j], at[i + 1, j], at[i, j + 1]))
                if i + j < n - 1:
                    out.append((at[i + 1, j], at[i + 1, j + 1], at[i, j + 1]))
    return np.array(out), places


def weights(places, old):
    W = np.zeros((len(places), old))
    for i, p in enumerate(places):
        W[i, list(p)] = list(p.values())
    return W


def cut(spec, n):
    """The sleeve of this scene, before it is compiled. Returns the new points' shares of the old ones."""
    f, = spec.flexes
    names, uncut = list(f.vertbody), np.array(f.elem).reshape(-1, 3)
    T, places = cut_in(uncut, n)
    W = weights(places, len(names))
    bodies = [spec.body(x) for x in names]
    P, kg = np.array([b.pos for b in bodies]), np.array([b.mass for b in bodies])
    data = [len(kg), *kg, *np.concatenate(skin.shares(P, uncut)), *range(len(kg)), *(min(p) for p in places)]
    spec.add_numeric(name=skin.CUT, size=len(data), data=data)            # skin.py holds the finer cloth as it held this one
    light = kg < 2 * np.median(kg)                                        # not the points in the hand, which weigh 5 g for themselves
    each = kg[light].sum() / (light.sum() + len(places))
    for b in np.flatnonzero(light):
        bodies[b].mass = each
    for i, pos in enumerate(W @ P):
        q = spec.worldbody.add_body(name='cloth/fine%d' % i, pos=list(pos))
        q.explicitinertial, q.mass, q.inertia = True, each, [1e-8] * 3
        for axis, x in zip(np.eye(3), 'xyz'):
            q.add_joint(name='cloth/fine%d%s' % (i, x), type=mujoco.mjtJoint.mjJNT_SLIDE, axis=list(axis))
        names.append(q.name)
    if os.environ.get('ASSISTIVE_GRIP') == 'bar':
        hold = [e for e in spec.equalities if e.type == mujoco.mjtEq.mjEQ_CONNECT and e.name1 in names]
        held = {names.index(e.name1) for e in hold}
        between = [i for i, place in enumerate(places) if set(place) <= held]
        each = kg[list(held)].sum() / (len(held) + len(between))          # MuJoCo scales an attachment's stiffness with this too
        for b in held:
            bodies[b].mass = each
        for i in between:
            q = spec.body('cloth/fine%d' % i)
            q.mass = each
            e = spec.add_equality(name='cloth/holdfine%d' % i, type=mujoco.mjtEq.mjEQ_CONNECT, objtype=mujoco.mjtObj.mjOBJ_BODY, name1=q.name, name2=hold[0].name2)
            e.solref, e.solimp = list(hold[0].solref), list(hold[0].solimp)
    if len(f.vert):
        f.vert = [*f.vert, *[0.0] * (3 * len(places))]
    f.vertbody, f.elem = names, T.ravel().tolist()
    for e in spec.equalities:
        if e.type == mujoco.mjtEq.mjEQ_FLEX and e.name1 == f.name:
            x = list(e.solimp)
            e.solimp = [1 - (1 - x[0]) / n ** 2, 1 - (1 - x[1]) / n ** 2, *x[2:]]
    return W


def settle(m, d, W):
    """Puts every new point at its place between the old ones, at rest."""
    mujoco.mj_kinematics(m, d)
    mujoco.mj_flex(m, d)
    a, old = int(m.flex_vertadr[0]), W.shape[1]
    x = d.flexvert_xpos[a:a + old + len(W)]
    j = m.body_jntadr[m.flex_vertbodyid[a + old:a + old + len(W)]]
    move = W @ x[:old] - x[old:]
    d.qpos[m.jnt_qposadr[j][:, None] + np.arange(3)] += move
    d.qvel[m.jnt_dofadr[j][:, None] + np.arange(3)] = 0.0


def install():
    """For every scene with a sleeve that this process builds."""
    from assistive_mujoco.envs.agents.sleeve import Sleeve
    n = chosen()
    if n == 1 or getattr(Sleeve, 'finer', None):
        # tools/firm_contacts/finer.py may have been first (tools/skin_contact/run.py and tools/sleeve_mesh/run.py bring it): it knows no bar, and the runs would say they had one (card #531)
        assert n == 1 or Sleeve.finer == 'mesh' or os.environ.get('ASSISTIVE_GRIP') != 'bar', 'ASSISTIVE_GRIP=bar has no effect here: start the run with tools.fair.through_arm'
        return
    compile_, bind, place, gravity = mujoco.MjSpec.compile, Sleeve.bind, Sleeve.place, Sleeve.set_gravity_scale

    def compile_finer(self, *a, **k):
        if len(self.flexes) and not any('/fine0' in b.name for b in self.bodies):
            cut(self, n)
        return compile_(self, *a, **k)

    def bind_finer(self, sim):
        bind(self, sim)
        s = self.vertex_slice
        self.vertex_slice = slice(s.start, s.start + len(self.vertices))
        self.W = weights(cut_in(self.elements, n)[1], len(self.vertices))
        self.new = sim.model.flex_vertbodyid[s.start + len(self.vertices):s.stop].copy()

    def place_finer(self, gripper):
        place(self, gripper)
        settle(self.sim.model, self.sim.data, self.W)

    def gravity_finer(self, scale):
        gravity(self, scale)
        self.sim.model.body_gravcomp[self.new] = 1.0 - scale
    mujoco.MjSpec.compile, Sleeve.bind, Sleeve.place, Sleeve.set_gravity_scale, Sleeve.finer = compile_finer, bind_finer, place_finer, gravity_finer, 'mesh'
