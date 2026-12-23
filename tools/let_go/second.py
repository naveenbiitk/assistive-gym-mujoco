"""The same cloth on the same person, but now the person can move (card 397).

The cloth tasks weld the person to the world. A welded body that is put somewhere else pushes the cloth but does not drag it: MuJoCo's friction asks how fast a body
moves, and a welded one never does. So, once the robots are away, everything goes over into a second scene, made from the first one's own description:
the furniture, the cloth and what hangs on it are the same, at the same place and speed; the robots are gone; every part of the person is a body of its own,
far too heavy for the cloth to move, that is led along a given path with the right speed.
"""
import mujoco
import numpy as np

HEAVY = 100.0                                                           # kg, and kg m^2: a part of the person; it is put on its path before every step, so this only has to be much more than a corner of the cloth (5 g)
TOLERANCE = 1e-12                                                       # of the solver. With the usual 1e-8 and people of 10 t it stopped too soon and the cloth crept 7 mm a second over a person who lay still (check.py same)
CLOTH_BIT = 4
KEPT = []                                                               # (compiled model, its description), newest last
_compile = mujoco.MjSpec.compile


def _keep(self, *a, **k):
    model = _compile(self, *a, **k)
    if model.nflex:
        KEPT.append((model, self.copy()))
        del KEPT[:-12]
    return model


mujoco.MjSpec.compile = _keep


def spec_of(model):
    return next(s for m, s in reversed(KEPT) if m is model)


def mul(a, b):
    """Quaternion products, w first; arrays of any shape."""
    w, x, y, z = np.moveaxis(np.asarray(a), -1, 0)
    W, X, Y, Z = np.moveaxis(np.asarray(b), -1, 0)
    return np.stack([w * W - x * X - y * Y - z * Z, w * X + x * W + y * Z - z * Y, w * Y - x * Z + y * W + z * X, w * Z + x * Y - y * X + z * W], axis=-1)


def turn(q, v):
    """Vectors ``v`` turned by the quaternions ``q``."""
    u, w = q[..., 1:], q[..., :1]
    t = 2 * np.cross(u, v)
    return v + w * t + np.cross(u, t)


class Second:
    def __init__(self, model, data, compiled=None, more=None):
        """``compiled``: the model the description belongs to, if ``model`` is a copy of it. ``more(spec)``: puts something new into the scene, its names begin with 'new/' (card 404)."""
        self.old, old = model, model
        s = spec_of(model if compiled is None else compiled).copy()
        self.parts, shapes = [], {}
        for b in range(old.nbody):
            name = old.body(b).name
            if name.startswith('human/'):
                self.parts.append(name)
                shapes[name] = [dict(name=g.name, type=g.type, size=np.array(g.size), pos=np.array(g.pos), quat=np.array(g.quat), meshname=g.meshname, rgba=np.array(g.rgba), group=g.group, contype=g.contype, conaffinity=g.conaffinity)
                                for g in s.body(name).geoms]
        for b in [b for b in s.worldbody.bodies if b.name.startswith(('human/', 'robot/', 'robot2/'))]:
            s.delete(b)
        for name in self.parts:
            b = s.worldbody.add_body(name=name, gravcomp=1.0)
            b.add_freejoint()
            b.explicitinertial, b.mass, b.inertia, b.ipos, b.iquat = True, HEAVY, [HEAVY] * 3, [0, 0, 0], [1, 0, 0, 0]
            for g in shapes[name]:
                mesh = {} if g['type'] != mujoco.mjtGeom.mjGEOM_MESH else dict(meshname=g['meshname'])
                b.add_geom(name=g['name'], type=g['type'], size=g['size'], pos=g['pos'], quat=g['quat'], rgba=g['rgba'], group=g['group'], contype=CLOTH_BIT if g['contype'] & CLOTH_BIT else 0, conaffinity=0, **mesh)
        if more:
            more(s)
        self.model = m = _compile(s)
        KEPT.append((m, s))                                             # a third scene can be made from this one
        self._copy_numbers(old, m, data)
        self.data = d = mujoco.MjData(m)
        self._pairs = []                                                # where each part of the cloth has its place and speed in both scenes
        for b in range(m.nbody):
            name = m.body(b).name
            if m.body_jntnum[b] and name not in self.parts and not name.startswith('new/'):
                o = old.body(name).id
                j, k, n = m.body_jntadr[b], old.body_jntadr[o], m.body_jntnum[b]
                assert n == old.body_jntnum[o], name
                nq, nv = (7, 6) if m.jnt_type[j] == mujoco.mjtJoint.mjJNT_FREE else (n, n)
                self._pairs.append((m.jnt_qposadr[j], old.jnt_qposadr[k], nq, m.jnt_dofadr[j], old.jnt_dofadr[k], nv))
        for a, b, n, i, j, k in self._pairs:
            d.qpos[a:a + n], d.qvel[i:i + k] = data.qpos[b:b + n], data.qvel[j:j + k]
        d.eq_active[:] = [bool(data.eq_active[o]) if o is not None else bool(m.eq_active0[e]) for e, o in enumerate(self._eq)]
        if m.nmocap:
            d.mocap_pos[:] = data.mocap_pos[[old.body_mocapid[old.body(m.body(b).name).id] for b in range(m.nbody) if m.body_mocapid[b] >= 0]]
        ids = [m.body(n).id for n in self.parts]
        self.q0, self.v0 = np.array([m.jnt_qposadr[m.body_jntadr[b]] for b in ids]), np.array([m.jnt_dofadr[m.body_jntadr[b]] for b in ids])
        o = [old.body(n).id for n in self.parts]
        self.pos, self.quat = data.xpos[o].copy(), data.xquat[o].copy()
        self._put(self.pos, self.quat)
        d.qvel[(self.v0[:, None] + np.arange(6)).ravel()] = 0
        mujoco.mj_forward(m, d)
        self.start = d.qpos.copy(), d.qvel.copy(), d.eq_active.copy(), d.qacc_warmstart.copy()
        self.person = [g for g in range(m.ngeom) if m.body(m.geom_bodyid[g]).name.startswith('human/') and (m.geom_contype[g] or m.geom_conaffinity[g])]
        self._check(old, data)

    def _copy_numbers(self, old, m, data):
        """What the task set after compiling: by name, so nothing is taken from the wrong place."""
        for f in ('cone', 'impratio', 'solver', 'iterations', 'tolerance', 'ls_iterations', 'ls_tolerance', 'integrator', 'timestep', 'noslip_iterations', 'jacobian', 'disableflags', 'enableflags'):
            setattr(m.opt, f, getattr(old.opt, f))
        m.opt.gravity[:] = old.opt.gravity
        for g in range(m.ngeom):
            name = m.geom(g).name
            assert name or not (m.geom_contype[g] & CLOTH_BIT), 'a shape without a name that the cloth can touch'
            if name:
                o = old.geom(name).id
                for f in ('geom_solref', 'geom_solimp', 'geom_friction', 'geom_condim', 'geom_priority', 'geom_margin', 'geom_gap'):
                    getattr(m, f)[g] = getattr(old, f)[o]
        for b in range(1, m.nbody):
            name = m.body(b).name
            if name and name not in self.parts and not name.startswith('new/'):
                o = old.body(name).id
                m.body_mass[b], m.body_inertia[b], m.body_gravcomp[b] = old.body_mass[o], old.body_inertia[o], old.body_gravcomp[o]
        for f in ('flex_friction', 'flex_solref', 'flex_solimp', 'flex_condim', 'flex_priority', 'flex_margin', 'flex_gap', 'flex_contype', 'flex_conaffinity', 'flex_edgestiffness', 'flex_edgedamping'):
            getattr(m, f)[:len(getattr(old, f))] = getattr(old, f)      # what is new comes after what was there
        mine, theirs = ([(x.eq_type[e], x.equality(e).name, self._ends(x, e)) for e in range(x.neq)] for x in (m, old))
        self._eq = [theirs.index(k) if k in theirs else None for k in mine]
        both = [(e, o) for e, o in enumerate(self._eq) if o is not None]
        assert len(both) == len(mine) or any(m.body(b).name.startswith('new/') for b in range(m.nbody))
        for e, o in both:
            m.eq_data[e], m.eq_solref[e], m.eq_solimp[e] = old.eq_data[o], old.eq_solref[o], old.eq_solimp[o]
        mujoco.mj_setConst(m, mujoco.MjData(m))
        for e, o in both:                                               # setConst works some of these out again from the scene's first moment
            m.eq_data[e] = old.eq_data[o]
        m.opt.tolerance = TOLERANCE

    @staticmethod
    def _ends(x, e):
        if x.eq_objtype[e] == mujoco.mjtObj.mjOBJ_BODY:
            return x.body(x.eq_obj1id[e]).name, x.body(x.eq_obj2id[e]).name
        return int(x.eq_obj1id[e]), int(x.eq_obj2id[e])

    def _check(self, old, data):
        """Every shape the cloth can touch, and the cloth, are where they were."""
        m, d = self.model, self.data
        for g in range(m.ngeom):
            if m.geom_contype[g] & CLOTH_BIT:
                o = old.geom(m.geom(g).name).id
                assert np.allclose(d.geom_xpos[g], data.geom_xpos[o], atol=2e-6) and np.allclose(d.geom_xmat[g], data.geom_xmat[o], atol=2e-5) and np.allclose(m.geom_size[g], old.geom_size[o], atol=1e-6), m.geom(g).name
        assert np.allclose(d.flexvert_xpos[:len(data.flexvert_xpos)], data.flexvert_xpos, atol=2e-6)
        others = [old.geom(g).name for g in range(old.ngeom) if old.geom_contype[g] & CLOTH_BIT and not old.body(old.geom_bodyid[g]).name.startswith('robot')]
        assert set(others) <= {m.geom(g).name for g in range(m.ngeom)}

    def _put(self, pos, quat):
        q = self.data.qpos
        q[self.q0[:, None] + np.arange(3)], q[self.q0[:, None] + np.arange(3, 7)] = pos, quat

    def back(self):
        """The moment the scene was made at."""
        d = self.data
        mujoco.mj_resetData(self.model, d)
        d.qpos[:], d.qvel[:], d.eq_active[:], d.qacc_warmstart[:] = self.start
        mujoco.mj_forward(self.model, d)

    def lead(self, path, seconds, after_step=None):
        """The person follows ``path(t)`` -> (places, quaternions) of all parts, t an array of times, for so many seconds from now."""
        m, d, h = self.model, self.data, self.model.opt.timestep
        n, t0 = int(round(seconds / h)), d.time
        P, Q = path(t0 + h * np.arange(n + 1))
        V = np.diff(P, axis=0) / h
        dq = mul(Q[:-1] * [1, -1, -1, -1], Q[1:])
        W = 2 * dq[..., 1:] * np.sign(dq[..., :1] + 1e-12) / h          # in the part's own frame, as MuJoCo wants it
        lin, ang = self.v0[:, None] + np.arange(3), self.v0[:, None] + np.arange(3, 6)
        for k in range(n):
            self._put(P[k], Q[k])
            d.qvel[lin], d.qvel[ang] = V[k], W[k]
            mujoco.mj_step(m, d)
            if after_step:
                after_step()
        self._put(P[n], Q[n])
        mujoco.mj_forward(m, d)
        if d.warning[mujoco.mjtWarning.mjWARN_BADQACC].number or not np.isfinite(d.qpos).all():
            raise FloatingPointError('unstable')
