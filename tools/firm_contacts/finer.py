"""The same cloth on a finer mesh, in the scenes of the five tasks (hub card #512). ASSISTIVE_CLOTH_MESH=2: every triangle cut into four.

The old points keep their numbers and are the only ones that the methods and the counting see, so no line of either changes. The new points lie half way between two old ones. The free points
together weigh what they weighed; the edges are four times as unyielding, because an edge's stiffness goes with its points' mass: so the cloth stretches as before (cloth.py, ``drawn``).
The sleeve's weak bending springs stay between the old points.
"""
import os

import mujoco
import numpy as np

NAME = 'ASSISTIVE_CLOTH_MESH'


def chosen():
    return int(os.environ.get(NAME) or 1)


def halves(triangles):
    """The new triangles, and for every new point the two old ones it lies between."""
    n, between, out = int(np.max(triangles)) + 1, {}, []
    mid = lambda a, b: n + between.setdefault((min(a, b), max(a, b)), len(between))                       # noqa: E731
    for a, b, c in np.asarray(triangles).tolist():
        ab, bc, ca = mid(a, b), mid(b, c), mid(c, a)
        out += [(a, ab, ca), (ab, b, bc), (ca, bc, c), (ab, bc, ca)]
    return np.array(out), np.array(list(between))


def cut(spec):
    """Every cloth of this scene, before it is compiled."""
    for f in spec.flexes:
        names, T = list(f.vertbody), np.array(f.elem).reshape(-1, 3)
        T, of = halves(T)
        bodies = [spec.body(x) for x in names]
        P, kg = np.array([b.pos for b in bodies]), np.array([b.mass for b in bodies])
        light = kg < 2 * np.median(kg)                                    # not the points in a hand, which weigh 5 g for themselves
        each = kg[light].sum() / (light.sum() + len(of))
        for b in np.flatnonzero(light):
            bodies[b].mass = each
        for i, (a, b) in enumerate(of):
            q = spec.worldbody.add_body(name='%s/fine%d' % (f.name.split('/')[0], i), pos=list((P[a] + P[b]) / 2))
            q.explicitinertial, q.mass, q.inertia = True, each, [1e-8] * 3
            for axis, x in zip(np.eye(3), 'xyz'):
                q.add_joint(name='%s/fine%d%s' % (f.name.split('/')[0], i, x), type=mujoco.mjtJoint.mjJNT_SLIDE, axis=list(axis))
            names.append(q.name)
        if len(f.vert):
            f.vert = [*f.vert, *[0.0] * (3 * len(of))]
        f.vertbody, f.elem = names, T.ravel().tolist()
        for e in spec.equalities:
            if e.type == mujoco.mjtEq.mjEQ_FLEX and e.name1 == f.name:
                x = list(e.solimp)
                e.solimp = [1 - (1 - x[0]) / 4, 1 - (1 - x[1]) / 4, *x[2:]]


def settle(m, d):
    """Puts every new point half way between its two old ones, at rest."""
    for f in range(m.nflex):
        a, n = int(m.flex_vertadr[f]), int(m.flex_vertnum[f])
        t0, tn = int(m.flex_elemadr[f]), int(m.flex_elemnum[f])
        T = m.flex_elem[3 * t0:3 * (t0 + tn)].reshape(-1, 4, 3)           # four small triangles for each old one, in the order of ``halves``
        pairs = {}
        for (p, ab, ca), (_, q, bc), (_, _, r), _ in T.tolist():
            pairs.update({ab: (p, q), bc: (q, r), ca: (r, p)})
        mujoco.mj_kinematics(m, d)
        mujoco.mj_flex(m, d)
        x, body = d.flexvert_xpos[a:a + n].copy(), m.flex_vertbodyid[a:a + n]
        for k, (p, q) in pairs.items():
            j = m.body_jntadr[body[k]]
            d.qpos[m.jnt_qposadr[j]:m.jnt_qposadr[j] + 3] += (x[p] + x[q]) / 2 - x[k]
            d.qvel[m.jnt_dofadr[j]:m.jnt_dofadr[j] + 3] = 0.0


def install():
    from assistive_mujoco.envs.agents.sleeve import Sleeve
    from tools.bib_place.scene import Bib
    from tools.blanket_cover.scene import Cover
    if chosen() == 1 or getattr(Sleeve, 'finer', None):
        return
    assert chosen() == 2
    compile_, bind, place, gravity = mujoco.MjSpec.compile, Sleeve.bind, Sleeve.place, Sleeve.set_gravity_scale

    def compile_finer(self, *a, **k):
        if len(self.flexes) and not any('/fine0' in b.name for b in self.bodies):
            cut(self)
        return compile_(self, *a, **k)

    def bind_finer(self, sim):
        bind(self, sim)
        s = self.vertex_slice
        self.vertex_slice = slice(s.start, s.start + len(self.vertices))
        self.new = np.array([b for b in range(sim.model.nbody) if sim.model.body(b).name.startswith('cloth/fine')])

    def place_finer(self, gripper):
        place(self, gripper)
        settle(self.sim.model, self.sim.data)

    def gravity_finer(self, scale):
        gravity(self, scale)
        self.sim.model.body_gravcomp[self.new] = 1.0 - scale
    mujoco.MjSpec.compile, Sleeve.bind, Sleeve.place, Sleeve.set_gravity_scale, Sleeve.finer = compile_finer, bind_finer, place_finer, gravity_finer, True
    for scene in (Cover, Bib):
        def stage(self, old=scene._stage):
            forward, self.sim.forward = self.sim.forward, lambda: (settle(self.sim.model, self.sim.data), forward())
            try:
                old(self)
            finally:
                del self.sim.forward
        scene._stage = stage
