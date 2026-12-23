"""A person with a mouth that works: jaw, soft lips, teeth, tongue, palate and cheeks, different for everybody (card 374).

The gym's face is a closed solid. Here every person gets a head from the ICT Face Model Light (as in card 364, the same
draws, so seed for seed the same faces) and what is behind the lips of that head:

* the jaw is a body on a hinge, where the face model's own ``jawOpen`` turns about; tongue and lower teeth go with it, the
  cheeks and the corners of the mouth go half the way;
* each lip is five soft pads made of this person's own lip, which can move a few millimetres towards the other lip and
  press with a limited force, so that they close round a spoon;
* everything that can be touched is made of small convex pieces of the person's own surfaces.

What is seen is one skin that follows these bodies. How the person behaves is in ``Eater``.
"""
import os
from functools import lru_cache

import mujoco
import numpy as np
from scipy.spatial.transform import Rotation

from assistive_mujoco.core import contact
from tools.feed_faces.make_mouths import CHEEK, HEAD, JAW, LIP_PARTS, hinge, normals
from tools.sight.faces import GYM_MOUTH, TO_GYM, scalp

LIP_MM = 8.0                      # how far a lip can go to meet the other one
LIP_KP, LIP_KV, LIP_KG = 60.0, 3.0, 0.1              # each pad moves as if it weighed 100 g: slow, soft tissue
LIP_GIVES, LIP_GIVES_KV, LIP_GIVES_MM = 400.0, 8.0, 10.0      # N/m: a lip gives way sideways and forwards (an assumption, varied in a check)
TONGUE_GIVES, TONGUE_KV, TONGUE_KG, TONGUE_MM = 200.0, 6.0, 0.1, 12.0      # N/m: so does the tongue, downwards
JAW_KP, JAW_KV, JAW_KG, JAW_INERTIA = 12.0, 1.5, 0.15, 0.002


@lru_cache(None)
def data():
    z = np.load(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'mouths.npz'))
    d = {k: z[k] for k in z.files}
    d['identity'] = (d['identity'] * d['identity_scale'][:, None, None]) @ TO_GYM.T
    d['mean'] = d['mean'].astype(np.float64) @ TO_GYM.T
    d['mean'] += GYM_MOUTH - d['mean'][d['inner_lips']].mean(0)
    d['moves'] = dict(zip(d['move_names'].tolist(), d['moves'].astype(np.float64) @ TO_GYM.T))
    d['landmarks'] = dict(zip(d['landmark_names'].tolist(), d['landmarks'].tolist()))
    d['triangles'], d['with_jaw'] = d['triangles'].astype(np.int64), d['with_jaw'].astype(np.float64)
    cut = np.r_[0, np.cumsum(d['piece_n'])]
    d['pieces'] = [dict(ids=d['piece_of'][a:b].astype(int), thick=float(t), body=int(k), what=str(d['piece_names'][w]))
                   for a, b, t, k, w in zip(cut[:-1], cut[1:], d['piece_thick'], d['piece_body'], d['piece_what'])]
    lining, gums = (d['kinds'].tolist().index(k) for k in ('lining', 'gums'))
    d['turned'] = np.ones(len(d['mean']))                      # which way the triangles of a part look
    d['turned'][np.unique(d['triangles'][d['kind'] == lining])] = d['flips'][0]
    d['turned'][np.unique(d['triangles'][d['kind'] == gums])] = d['flips'][1]
    return d


class Mouth:
    """One person's head in the gym's head frame (m), mouth closed."""

    def __init__(self, seed):
        z, rng = data(), np.random.default_rng([364, seed])
        self.seed = seed
        identity = rng.normal(size=100)
        rng.uniform(0.12, 0.4)                                                  # card 364's fixed opening of the jaw: not used, it moves here
        moves = {'mouthPucker': rng.uniform(0, 0.3) * (rng.random() < 0.5)}
        smile = rng.uniform(0, 0.4) * (rng.random() < 0.3)
        moves['mouthSmile_L'], moves['mouthSmile_R'] = smile, smile * rng.uniform(0.6, 1.0)
        blink = rng.uniform(0, 1) * (rng.random() < 0.3)
        moves['eyeBlink_L'] = moves['eyeBlink_R'] = blink
        v = z['mean'] + np.tensordot(identity, z['identity'], 1)
        for name, much in moves.items():
            v = v + much * z['moves'][name]
        k = rng.normal(size=(64, 3)) / 0.03
        phase, size = rng.uniform(0, 2 * np.pi, 64), rng.normal(size=(64, 3)) * np.sqrt(2 / 64) * 0.001
        self.vertices = v + np.cos(z['mean'] @ k.T + phase) @ size
        self.normals = normals(self.vertices, z['triangles']) * z['turned'][:, None]
        self.hair = None
        if rng.random() < 0.75:
            thick = rng.uniform(0.003, 0.035) * (1 + 0.35 * np.cos(z['mean'] @ k[:8].T + phase[:8]).sum(1) / 2)
            skin = z['triangles'][z['kind'] == 0]
            grown = self.vertices + (scalp(z['mean']) * np.clip(thick, 0.002, 0.045))[:, None] * self.normals
            on = skin[(scalp(z['mean'])[skin] > 0.5).all(1)]
            used = np.unique(on)
            number = np.full(len(grown), -1)
            number[used] = np.arange(len(used))
            self.hair = grown[used], number[on]
            self.hair_colour = [(0.12, 0.09, 0.07), (0.3, 0.2, 0.12), (0.55, 0.5, 0.45), (0.05, 0.05, 0.06), (0.6, 0.45, 0.25)][rng.integers(5)]
        lips = z['landmarks']
        self.mouth = self.vertices[z['inner_lips']].mean(0)                    # between the lips' inner edges
        self.front = (self.vertices[lips['upper_lip_front']] + self.vertices[lips['lower_lip_front']]) / 2
        self.width = float(np.ptp(self.vertices[z['inner_lips']][:, 0]))
        low = self.vertices[z['low_teeth']]
        self.full, self.axis = hinge(low, low + z['moves']['jawOpen'][z['low_teeth']])        # rad at the face model's full opening
        self.reach = float(np.linalg.norm((self.mouth - self.axis)[1:]))       # m from the jaw's axis to the lips


def eater(seed):
    """How this person eats. Four in ten people have one of the ways that make feeding harder."""
    rng = np.random.default_rng([374, seed])
    kind = rng.choice(['usual', 'opens little', 'opens late', 'closes early', 'weak lips'], p=[0.4, 0.15, 0.15, 0.15, 0.15])
    p = dict(kind=str(kind),
             gap=rng.uniform(0.028, 0.040),          # m between the front teeth when the mouth is open
             sees=rng.uniform(0.12, 0.20),           # m: opens when the spoon is this near
             opens=rng.uniform(0.2, 0.6),            # s until it starts to
             speed=rng.uniform(0.5, 0.9),            # s for the whole movement
             feels=rng.uniform(0.2, 0.6),            # s from the spoon resting in the mouth until it closes
             lips=rng.uniform(0.20, 0.35),           # N that one of the ten pads can press with
             bite=rng.uniform(0.4, 1.2))             # N of the jaw while the lips are closed on the spoon: people close the lips on it, they do not bite
    if kind == 'opens little':
        p['gap'] = rng.uniform(0.022, 0.028)
    elif kind == 'opens late':
        p['sees'], p['opens'] = rng.uniform(0.03, 0.05), rng.uniform(0.6, 1.5)
    elif kind == 'closes early':
        p['feels'] = 0.0
    elif kind == 'weak lips':
        p['lips'], p['bite'] = rng.uniform(0.05, 0.10), rng.uniform(0.2, 0.5)
    return p


def put_on(spec, mouth, prefix='human/', head='head'):
    """Replace the head of the gym's person in ``spec`` by ``mouth``'s."""
    z, G = data(), mujoco.mjtGeom
    body = spec.body(prefix + head)
    old = [g for g in body.geoms if g.type == G.mjGEOM_MESH]
    proto = next(g for g in old if g.contype)
    look = dict(rgba=proto.rgba, margin=proto.margin, gap=proto.gap, condim=proto.condim, contype=1, conaffinity=0)       # the pieces do not touch each other
    mass = body.mass, np.array(body.ipos), np.array(body.inertia), np.array(body.iquat), body.explicitinertial
    for g in old:
        spec.delete(g)
    v = mouth.vertices
    slide, turn = mujoco.mjtJoint.mjJNT_SLIDE, mujoco.mjtJoint.mjJNT_HINGE

    def moving(parent, name, place, kind, axis, reach, kg, armature, kp, kv):
        b = parent.add_body(name=prefix + name, pos=place, mass=kg, ipos=[0, 0, 0], inertia=[kg * 0.03 ** 2] * 3, explicitinertial=True, gravcomp=1.0)
        b.add_joint(name=prefix + 'j_' + name, type=kind, axis=axis, range=reach, limited=mujoco.mjtLimited.mjLIMITED_TRUE, armature=armature)
        a = spec.add_actuator(name=prefix + 'a_' + name, target=prefix + 'j_' + name, trntype=mujoco.mjtTrn.mjTRN_JOINT)
        a.set_to_position(kp=kp, kv=kv)
        a.forcelimited, a.forcerange = mujoco.mjtLimited.mjLIMITED_TRUE, [-1, 1]
        return b

    jaw = moving(body, 'jaw', mouth.axis, turn, [1, 0, 0], [0, 1.4 * mouth.full], JAW_KG, JAW_INERTIA, JAW_KP, JAW_KV)
    cheek = body.add_body(name=prefix + 'cheek', pos=mouth.axis, mass=0.05, ipos=[0, 0, 0], inertia=[0.05 * 0.03 ** 2] * 3, explicitinertial=True, gravcomp=1.0)
    cheek.add_joint(name=prefix + 'j_cheek', type=turn, axis=[1, 0, 0], armature=JAW_INERTIA / 2)
    half = spec.add_equality(name=prefix + 'half', type=mujoco.mjtEq.mjEQ_JOINT, objtype=mujoco.mjtObj.mjOBJ_JOINT,
                             name1=prefix + 'j_cheek', name2=prefix + 'j_jaw')
    half.data[:5] = [0, 0.5, 0, 0, 0]
    bodies = {HEAD: (body, np.zeros(3)), CHEEK: (cheek, mouth.axis), JAW: (jaw, mouth.axis)}

    tongue = jaw.add_body(name=prefix + 'tongue', pos=[0, 0, 0], mass=0.02, ipos=[0, -0.05, 0], inertia=[2e-5] * 3, explicitinertial=True, gravcomp=1.0)
    tongue.add_joint(name=prefix + 'j_tongue', type=slide, axis=[0, 0, 1], range=[-TONGUE_MM / 1000, 0], limited=mujoco.mjtLimited.mjLIMITED_TRUE,
                     stiffness=TONGUE_GIVES, damping=TONGUE_KV, armature=TONGUE_KG)
    lips = {'upper lip': [], 'lower lip': []}
    for i, p in enumerate(z['pieces']):
        q = v[p['ids']]
        parent, place = bodies[p['body']] if p['what'] != 'tongue' else (tongue, mouth.axis)
        if p['what'] in lips:
            up = p['what'] == 'upper lip'
            name = '%s_%d' % ('upper' if up else 'lower', len(lips[p['what']]))
            place = q.mean(0)
            parent = moving(parent, name, place - bodies[p['body']][1], slide, [0, 0, -1.0 if up else 1.0], [-0.001, LIP_MM / 1000], 0.01, LIP_KG, LIP_KP, LIP_KV)
            for k, axis in (('x', [1.0, 0, 0]), ('y', [0, 1.0, 0])):
                parent.add_joint(name=prefix + 'j_%s_%s' % (name, k), type=slide, axis=axis, range=[-LIP_GIVES_MM / 1000, LIP_GIVES_MM / 1000],
                                 limited=mujoco.mjtLimited.mjLIMITED_TRUE, stiffness=LIP_GIVES, damping=LIP_GIVES_KV, armature=LIP_KG)
            lips[p['what']].append((prefix + name, place))
            q = np.vstack([q, q + [0, 0.002, 0.007 if up else -0.007]])         # goes on behind the skin, so that no gap opens
        elif p['thick']:
            q = np.vstack([q, q - p['thick'] * mouth.normals[p['ids']]])
        spec.add_mesh(name='mouth_part_%d' % i, uservert=(q - place).ravel())
        parent.add_geom(name=prefix + 'mouth_%s_%d' % (p['what'].replace(' ', '_'), i), type=G.mjGEOM_MESH, meshname='mouth_part_%d' % i, group=3, **look)

    # what is seen: skins that follow the bodies
    names = [prefix + head, prefix + 'jaw'] + [n for k in ('upper lip', 'lower lip') for n, _ in lips[k]]
    place = np.array([np.zeros(3), mouth.axis] + [p for k in ('upper lip', 'lower lip') for _, p in lips[k]])
    w = np.zeros((len(names), len(v)))
    w[1], w[0] = z['with_jaw'], 1 - z['with_jaw']
    is_skin = np.zeros(len(v), bool)
    is_skin[np.unique(z['triangles'][z['kind'] == 0])] = True
    for k, first, base in (('upper lip', 2, 0), ('lower lip', 2 + LIP_PARTS, 1)):
        up = k == 'upper lip'
        edge = v[z['inner_lips']]
        height = np.interp(v[:, 0], np.sort(edge[:, 0]), edge[np.argsort(edge[:, 0]), 2])
        away = (v[:, 2] - height) * (1 if up else -1)
        soft = np.clip(1.3 - away / 0.013, 0, 1) * np.clip(1.25 - np.abs(v[:, 0] - mouth.mouth[0]) / 0.028, 0, 1) * is_skin * (np.abs(v[:, 1] - mouth.mouth[1]) < 0.02)
        soft *= (z['with_jaw'] < 0.5) if up else (z['with_jaw'] >= 0.5)
        share = np.exp(-0.5 * ((v[:, 0][None] - np.array([p[0] for _, p in lips[k]])[:, None]) / 0.006) ** 2)
        share /= np.maximum(share.sum(0), 1e-12)
        w[first:first + LIP_PARTS] = soft * share
        w[:2] *= 1 - soft
    red = np.zeros(len(v), bool)
    red[z['lips']] = True
    colours = dict(skin=proto.rgba, lips=[0.72, 0.38, 0.36, 1], lining=[0.45, 0.12, 0.12, 1], gums=[0.72, 0.30, 0.30, 1], teeth=[0.95, 0.93, 0.86, 1], eyes=[0.93, 0.93, 0.93, 1], iris=[0.16, 0.10, 0.07, 1])
    t = z['triangles']
    lip_tri = (z['kind'] == 0) & red[t].all(1)
    for name, colour in colours.items():
        mine = t[lip_tri] if name == 'lips' else t[(z['kind'] == z['kinds'].tolist().index(name)) & ~lip_tri]
        used, local = np.unique(mine, return_inverse=True)
        s = spec.add_skin(name='person_' + name, rgba=colour, group=1)
        s.vert, s.face = v[used].ravel(), local.astype(np.int32).ravel()
        s.bodyname, s.bindpos, s.bindquat = names, place.ravel(), np.tile([1.0, 0, 0, 0], len(names))
        s.vertid = [np.arange(len(used), dtype=np.int32) for _ in names]
        s.vertweight = [np.maximum(w[b, used], 1e-9 if b < 1 else 0).astype(np.float32) for b in range(len(names))]
    if mouth.hair is not None:
        hv, ht = mouth.hair
        spec.add_mesh(name='face_hair', uservert=hv.ravel(), userface=ht.ravel().astype(np.int32), inertia=mujoco.mjtMeshInertia.mjMESH_INERTIA_SHELL)
        body.add_geom(name=prefix + 'head_hair', type=G.mjGEOM_MESH, meshname='face_hair', contype=0, conaffinity=0, group=1, rgba=[*mouth.hair_colour, 1])
    body.mass, body.ipos, body.inertia, body.iquat, body.explicitinertial = mass
    for mine in names + [prefix + 'cheek', prefix + 'tongue']:
        for other in ('neck', 'chest', 'right_pecs', 'left_pecs'):
            if (mine, other) != (prefix + head, 'neck'):
                spec.add_exclude(name=mine + '-' + other, bodyname1=mine, bodyname2=prefix + other)
    # the gym's neck is a post that goes up into the mouth: spoon and food must not meet it there
    for b in [b.name for b in spec.bodies if b.name.startswith(('tool/', 'particle/'))]:
        spec.add_exclude(name='neck-' + b, bodyname1=b, bodyname2=prefix + 'neck')
    return lips


SOFT = ('corner', 'face', 'head_', 'lining', 'tongue')     # about 0.6 N per mm against a spoon of the gym's 1 kg; lips move themselves


def finalize(model):
    """Contacts of teeth, lips, spoon and food as stiff as the physics step allows: the gym's usual ones let a thin spoon
    sink several millimetres into a lip. Cheeks and tongue give way. Food meets everything stiffly, it weighs only 1 g."""
    stiff = (2 * model.opt.timestep, 1.0)
    for g in range(model.ngeom):
        n = model.geom(g).name
        if not (model.geom_contype[g] or model.geom_conaffinity[g]):
            continue
        if n.startswith('particle/'):
            model.geom_priority[g], model.geom_solref[g] = 3, stiff
        elif 'mouth_' in n:
            soft = n.split('mouth_')[1].startswith(SOFT)
            model.geom_priority[g], model.geom_solref[g] = 2, contact.SOLREF if soft else stiff
        elif n.startswith('tool/'):
            model.geom_priority[g], model.geom_solref[g] = 1, stiff
    if os.environ.get('MOUTH_FRICTION') == 'true':               # card 399: friction that holds what is pressed (card 381); card 374 ran without it
        model.opt.cone, model.opt.impratio = mujoco.mjtCone.mjCONE_ELLIPTIC, 100


class Eater:
    """Drives jaw and lips once per control step, from what this person sees and feels of the spoon."""

    def __init__(self, sim, mouth, way, head_id, prefix='human/'):
        m = sim.model
        name = lambda kind, n: mujoco.mj_name2id(m, kind, prefix + n)
        J, A = mujoco.mjtObj.mjOBJ_JOINT, mujoco.mjtObj.mjOBJ_ACTUATOR
        self.sim, self.mouth, self.way, self.head = sim, mouth, way, head_id
        self.jaw_q, self.jaw_v, self.jaw_a = m.jnt_qposadr[name(J, 'j_jaw')], m.jnt_dofadr[name(J, 'j_jaw')], name(A, 'a_jaw')
        pads = ['%s_%d' % (s, i) for s in ('upper', 'lower') for i in range(LIP_PARTS)]
        self.lip_q = np.array([m.jnt_qposadr[name(J, 'j_' + n)] for n in pads])
        self.lip_a = np.array([name(A, 'a_' + n) for n in pads])
        self.angle = 2 * np.arcsin(way['gap'] / 2 / mouth.reach)               # how far the jaw turns for this gap
        self.state, self.since, self.target, self.felt = 'waits', 0.0, 0.0, None
        self.deep, self.sinks = 0.0, 1.0
        self.log = []
        self.force(1.0, way['bite'])

    def force(self, open_n, close_n):
        m, r = self.sim.model, self.mouth.reach
        m.actuator_forcerange[self.jaw_a] = [-close_n * r, 6.0 * r]
        m.actuator_forcerange[self.lip_a] = [-1.0, self.way['lips']]

    def local(self, p):
        d = self.sim.data
        return d.xmat[self.head].reshape(3, 3).T @ (np.asarray(p) - d.xpos[self.head])

    def step(self, tip, dt):
        """``tip``: the front end of the spoon (world)."""
        w, now = self.way, self.sim.data.time
        p = self.local(tip) - self.mouth.mouth
        deep = p[1]                                                            # m behind the lips' inner edge
        near = np.linalg.norm(p)
        self.sinks += ((deep - self.deep) / dt - self.sinks) * min(1.0, dt / 0.3)     # m/s that the spoon goes in or out, as felt over 0.3 s
        self.deep = deep
        go = lambda s: (setattr(self, 'state', s), setattr(self, 'since', now), self.log.append((round(now, 2), s)))
        if self.state == 'waits' and near < w['sees']:
            go('sees it')
        if self.state == 'sees it' and now - self.since > w['opens']:
            go('open')
        if self.state == 'open' and self.target >= self.angle - 1e-6 or self.state == 'open' and deep > 0.012:
            rests = deep > 0.012 and (abs(self.sinks) < 0.012 or w['kind'] == 'closes early')
            self.felt = (self.felt or now) if rests else None
            if self.felt is not None and now - self.felt >= w['feels']:
                go('closed')
        want = self.angle if self.state == 'open' else 0.0
        d = self.sim.data
        rate = self.angle / w['speed'] * dt
        if self.state == 'closed' and (self.target < d.qpos[self.jaw_q] - 0.01 or (d.ctrl[self.lip_a] - d.qpos[self.lip_q]).max() > 0.002 and now - self.since > 0.15):
            rate *= 0.25                                                       # feels the spoon between the lips: gently now
        self.target += np.clip(want - self.target, -rate, rate)
        d.ctrl[self.jaw_a] = self.target
        half = max(0.0, d.qpos[self.jaw_q]) * self.mouth.reach / 2
        d.ctrl[self.lip_a] = min(half, LIP_MM / 1000) if self.state == 'closed' else 0.0

    def inside(self, positions):
        """Which of these points (world) are in the mouth, behind the lips."""
        p = np.array([self.local(q) for q in positions]).reshape(-1, 3) - self.mouth.mouth
        return (p[:, 1] > 0.003) & (p[:, 1] < 0.105) & (np.abs(p[:, 0]) < 0.036) & (p[:, 2] > -0.045) & (p[:, 2] < 0.032)
