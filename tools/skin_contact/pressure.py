"""Row "Pressure" of the first paper's locked plan (hub card #531), with the paper's contact ``arm, shared``, each cloth on its own mesh, step and response time.

    ASSISTIVE_FRICTION=true python -m tools.skin_contact.pressure OUT.jsonl [flat|slide|held|double|arm]

flat     the cloth lies on a level body under 1 kPa: depth 0.24 to 0.36 mm
slide    the same, every point carried along at one speed: friction force over upright force, within 10 % of the cloth's friction
held     the same, but held at one edge alone and drawn: the cloth stretches and lets go as it likes. The load is a ``weight`` lying on it, or a bare ``force``. A force of 1 kPa on cloth of 3 Pa of weight
         throws every point that loses touch for a step hundreds of times harder than gravity, and the cloth hops; that is kept as a warning
double   a body that is there twice, or a second time a little deeper inside: the force at a fixed depth over that of one body, within 10 % of 1
arm      the person's own arm (envs/human_creation.py, measured wrist), cloth pressed on at the wrist and the elbow to a fixed depth. ``over_once``: the force over what it is when every point of the cloth
         counts only the shape that presses it most (every shape is pressed alone for that). ``over_plain``: with every shape of the arm there twice, over the arm as it is
"""
import json
import math
import os
import sys
from multiprocessing import Pool

os.environ.setdefault('OMP_NUM_THREADS', '1')

import mujoco                                                              # noqa: E402
import numpy as np                                                         # noqa: E402

from tools.skin_contact import plain, spots                                # noqa: E402

KIND = 'arm, shared'
SETUP = {'sleeve': (2, 0.00125), 'bib': (1, 0.0025), 'blanket': (1, 0.005), 'towel': (1, 0.005)}       # mesh, step (s): section 2 of the plan
SPHERE, CAPSULE = int(mujoco.mjtGeom.mjGEOM_SPHERE), int(mujoco.mjtGeom.mjGEOM_CAPSULE)


def part(name):
    """The physics step as a part of plain.py's own."""
    return SETUP[name][1] / plain.CLOTHS[name]['dt']


def forces(p):
    """(force along the way x, upright force, sum of the contacts' forces) on the body, N."""
    d, f, out = p.d, np.zeros(6), np.zeros(3)
    for i in range(d.ncon):
        if d.contact.efc_address[i] >= 0:
            mujoco.mj_contactForce(p.m, d, i, f)
            w = d.contact.frame[i].reshape(3, 3).T @ f[:3]
            out += w[0], w[2], f[0]
    return out


def flat(name, load=1.0):
    p, r = plain.lying(name, SETUP[name][0], KIND, part(name), load, 'flat')
    return dict(depth_mm=r['depth_mm'] * load, trembles=r['trembles'], ok=bool(0.24 <= r['depth_mm'] * load <= 0.36), response_s=float(p.m.flex_solref[0, 0]), step_s=p.m.opt.timestep)


def loaded(p, load):
    w = lambda k: np.r_[0.5, np.ones(k - 1), 0.5]                                                        # noqa: E731
    return -1000 * load * p.a * p.b * np.outer(w(p.nx), w(p.ny)).ravel()


def slide(name, load, speed):
    c, n = plain.CLOTHS[name], SETUP[name][0]
    p = plain.Piece(name, 6, 6, n, KIND, lambda x, y: (x - 0.5, y, c['radius'] - 1e-4), plain.LEVEL, part(name))
    m, d = p.m, p.d
    x0, F, T, N = d.qpos.copy(), loaded(p, load), 0.6, []
    m.dof_armature[p.dof[:, :2]] = 1e4                                     # carried along whatever pulls; up and down it is free
    m.body_simple[:] = m.dof_simplenum[:] = 0                              # or MuJoCo takes the first point's inertia from before
    m.opt.tolerance = 0
    for i in range(round(T / m.opt.timestep)):
        t = i * m.opt.timestep
        d.xfrc_applied[p.v, 2] = F * min(1, t / 0.2)
        d.qpos[p.dof[:, 0]], d.qvel[p.dof[:, 0]] = x0[p.dof[:, 0]] + speed * t, speed
        d.qpos[p.dof[:, 1]], d.qvel[p.dof[:, 1]] = x0[p.dof[:, 1]], 0
        p.step()
        if t > T - 0.2:
            N.append(forces(p))
    N = np.array(N)
    mu = -N[:, 0].mean() / N[:, 1].mean()
    return dict(friction=mu, asked=c['mu'], carries=N[:, 1].mean() / -F.sum(), over=mu / c['mu'], ok=bool(abs(mu / c['mu'] - 1) <= 0.1))


def held(name, load, speed, how):
    c, n = plain.CLOTHS[name], SETUP[name][0]
    level = (plain.LEVEL[0], [5, 1, 0.5], *plain.LEVEL[2:])
    own = c['rho']
    if how == 'weight':
        c['rho'] = own + 1000 * load / 9.81
    try:
        p = plain.Piece(name, 3, 4, n, KIND, lambda x, y: (x, y, c['radius'] - 1e-4), level, part(name), tie=True, stiff=True)
    finally:
        c['rho'] = own
    full = loaded(p, load) * (how == 'force')
    for i in range(20):
        p.d.xfrc_applied[p.v, 2] = full * (i + 1) / 20
        p.go(0.01, calm=5)
    p.go(0.3, calm=5)
    length = p.nx * p.a
    seconds = (1.2 * length + 0.10) / speed                                # until the free edge has long followed
    p.go(seconds, move=lambda t: np.array([speed * t, 0, 0]))
    N = p.go(0.4, move=lambda t: np.array([speed * (seconds + t), 0, 0]), read=lambda: np.r_[forces(p), p.d.qvel[p.dof[p.grid[0], 0]].mean()])
    mu = -N[:, 0].mean() / N[:, 1].mean()
    now = p.d.xpos[p.v][:, 0].reshape(p.nx + 1, -1).mean(axis=1)
    return dict(friction=mu, asked=c['mu'], over=mu / c['mu'], free_edge_speed=N[:, 3].mean() / speed, highest_mm=float(1000 * p.d.xpos[p.v][:, 2].max()), longer=float((now[-1] - now[0]) / length), ok=bool(abs(mu / c['mu'] - 1) <= 0.1))


def pressed(name, shapes, P, seconds=0.1):
    """Cloth whose points stand still at P(x, y), pressed into the shapes: (sum of the contacts' forces, force of every point from every shape)."""
    nx, ny, at = P
    p = plain.Piece(name, nx, ny, SETUP[name][0], KIND, at, shapes, part(name))
    m, d = p.m, p.d
    m.opt.gravity[:], q = 0, d.qpos.copy()
    d.eq_active[:] = 0                                                     # bent round a body its threads are not as long as they were cut; here they must not pull
    m.dof_armature[:] = 1e4                                                # nothing pushes it off its way
    m.body_simple[:] = m.dof_simplenum[:] = 0                              # or MuJoCo takes the first point's inertia from before
    m.opt.tolerance = 0
    for i in range(round(max(seconds, 8 * m.flex_solref[0, 0]) / m.opt.timestep)):
        d.qpos[:], d.qvel[:] = q, 0
        p.step()
    _, T, a, stiff = p.known
    c, each = d.contact, np.zeros((m.ngeom, len(stiff)))
    k = np.flatnonzero(c.efc_address[:d.ncon] >= 0)
    if not len(k):
        return 0.0, each
    f, one = d.efc_force[c.efc_address[k]], c.vert[k].max(axis=1)
    V = T[np.maximum(c.elem[k].max(axis=1), 0)].copy()
    W = spots.weights(d.flexvert_xpos[a:a + len(stiff)], V, c.pos[k])
    V[one >= 0], W[one >= 0] = one[one >= 0, None], (1.0, 0.0, 0.0)
    np.add.at(each, (c.geom[k].max(axis=1)[:, None], V), W * f[:, None])
    return float(f.sum()), each


def double(name, body, deep, inside, turned=0.0):
    """``inside`` (m): how much deeper than the first the second shape's surface lies. ``turned``: the cloth is moved round the body by this part of its square."""
    c, R = plain.CLOTHS[name], 0.05
    if body == 'level':
        one = plain.LEVEL
        two = (one[0], one[1], [0, 0, -0.5 - inside], one[3])
        P = 4, 4, lambda x, y: (x, y, c['radius'] - deep)
    else:
        turn = np.zeros(4)
        mujoco.mju_quatZ2Vec(turn, np.array([0.0, 1.0, 0.0]))
        one, two = ((mujoco.mjtGeom.mjGEOM_CAPSULE, [R - q, 1.0, 0], [0, 0, 0], turn) for q in (0, inside))
        r, nx = R + c['radius'] - deep, max(2, round(math.radians(120) * R / c['along']))
        half = (nx / 2 + turned) * c['along']
        P = nx, 4, lambda x, y: (r * math.sin((x - half) / R), y, r * math.cos((x - half) / R))
    a, b, other = (pressed(name, q, P)[0] for q in ([one], [one, two], [two]))
    return dict(one_n=a, both_n=b, second_alone_n=other, over=b / a, ok=bool(abs(b / a - 1) <= 0.1))


def arm(thick, bend):
    """The left arm of our usual man with a measured wrist: [(type, size, middle, quat)] of upper arm, forearm and hand, and the places and directions of elbow and wrist."""
    from assistive_mujoco.envs.human_creation import BodySize, human_spec
    m = human_spec('male', BodySize(wrist='measured', radius_scale=thick, shape='tubes')).compile()
    d = mujoco.MjData(m)
    names = {m.joint(j).name: j for j in range(m.njnt)}
    elbow = [j for n, j in names.items() if 'left' in n and 'elbow' in n] or [j for j in range(m.njnt) if m.body(m.jnt_bodyid[j]).name == 'left_forearm']
    j = elbow[0]
    lo, hi = m.jnt_range[j]
    d.qpos[m.jnt_qposadr[j]] = math.copysign(math.radians(bend), lo if abs(lo) > abs(hi) else hi)
    mujoco.mj_forward(m, d)
    out = []
    for n in ('left_upperarm', 'left_forearm', 'left_hand'):
        g = m.geom(n).id
        q = np.zeros(4)
        mujoco.mju_mat2Quat(q, d.geom_xmat[g])
        out.append((m.geom_type[g], m.geom_size[g].copy(), d.geom_xpos[g].copy(), q))
    return out


def distance(shapes, x):
    """Of the point x from the surface of all shapes together (inside: less than 0)."""
    out = []
    for kind, size, pos, quat in shapes:
        M = np.zeros(9)
        mujoco.mju_quat2Mat(M, quat)
        u = M.reshape(3, 3)[:, 2]
        t = np.clip((x - pos) @ u, -size[1], size[1]) if kind == CAPSULE else 0.0
        out.append(np.linalg.norm(x - pos - t * u) - size[0])
    return min(out)


def ends(shape, near):
    """The middle of a capsule's end that is nearer to the point, and the direction from there into the capsule."""
    M = np.zeros(9)
    mujoco.mju_quat2Mat(M, shape[3])
    u = M.reshape(3, 3)[:, 2]
    e = min((shape[2] + s * shape[1][1] * u for s in (-1, 1)), key=lambda x: np.linalg.norm(x - near))
    return e, (shape[2] - e) / np.linalg.norm(shape[2] - e)


def on_arm(name, what, joint, thick, bend, side, deep, off=0.0):
    upper, fore, hand = shapes = arm(thick, bend)
    if joint == 'wrist':
        c, into = ends(fore, hand[2])
        along = -into                                                      # from the elbow to the hand
        c = (c + hand[2]) / 2
        out = np.cross(along, [0.3, 0.5, 0.8])
    else:
        c, to_hand = ends(fore, ends(upper, fore[2])[0])
        to_shoulder = ends(upper, fore[2])[1]
        along = to_hand - to_shoulder
        out = -(to_hand + to_shoulder)                                     # the outside of the bend
        if np.linalg.norm(out) < 0.05:
            out = np.cross(along, [0.3, 0.5, 0.8])
    along /= np.linalg.norm(along)
    out -= (out @ along) * along
    out = out / np.linalg.norm(out) * (1 if side == 'outer' else -1)
    cross, cloth = np.cross(out, along), plain.CLOTHS[name]
    r = 0.045 * thick
    nx = 2 if what == 'edge' else max(2, round(0.12 / cloth['along']))
    ny = max(2, round(math.radians(130) * r / cloth['across']))
    half_x, half_y = nx * cloth['along'] / 2, ny * cloth['across'] / 2

    def at(x, y):
        turn = (y - half_y) / r
        v = math.cos(turn) * out + math.sin(turn) * cross
        s = off + (x if what == 'edge' else x - half_x)
        up = cloth['radius'] - deep + (1.2 * x if what == 'edge' else 0.0)
        o, t = c + s * along, 0.30                                         # from outside inwards until it is as deep as wanted
        for _ in range(200):
            h = distance(shapes, o + t * v) - up
            t -= h
            if abs(h) < 1e-7 or t < -0.15:
                break
        return tuple(o + max(t, -0.15) * v)
    P = nx, ny, at
    both, each = pressed(name, shapes, P)
    alone = np.array([pressed(name, [s], P)[1].sum(axis=0) for s in shapes])
    twice = pressed(name, shapes + shapes, P)[0]
    once = alone.max(axis=0).sum()
    ok = both is not None and (not once or abs(both / once - 1) <= 0.1) and (not both or abs(twice / both - 1) <= 0.1)
    return dict(ok=bool(ok), force_n=both, once_n=once, all_n=alone.sum(), twice_n=twice, over_once=both / once if once else None, over_plain=twice / both if both else None)


def one(job):
    test, *a = job
    try:
        r = globals()[test if test != 'arm' else 'on_arm'](*a)
    except Exception as e:                                                 # said in the row, and counted as failed
        r = dict(error=repr(e), ok=False)
    return dict(test=test, job=a, **{k: float('%.5g' % v) if isinstance(v, float) else v for k, v in r.items()})


def jobs():
    J = [('flat', c, q) for c in SETUP for q in (1.0,)]
    J += [('slide', c, q, v) for c in SETUP for q in (0.2, 1.0, 5.0) for v in (0.05, 0.2)]
    J += [('held', c, q, v, how) for how in ('weight', 'force') for c in SETUP for q in (0.2, 1.0) for v in (0.05, 0.2)]
    J += [('double', c, b, deep, i) for c in SETUP for b in ('level', 'round') for deep in (0.0003, 0.003) for i in (0.0, 0.0001, 0.0005, 0.001, 0.002)]
    for c in SETUP:
        for thick in (1.0, 1.4):
            for joint, bend, side in (('wrist', 0, 'outer'), ('wrist', 0, 'inner'), ('elbow', 0, 'outer'), ('elbow', 45, 'outer'), ('elbow', 90, 'outer'), ('elbow', 45, 'inner'), ('elbow', 90, 'inner')):
                J += [('arm', c, 'sheet', joint, thick, bend, side, deep) for deep in (0.0003, 0.003)]
                J += [('arm', c, 'edge', joint, thick, bend, side, 0.005, off) for off in (-0.04, -0.02, 0.0, 0.02, 0.04)]
    return J


def main():
    assert os.environ.get('ASSISTIVE_FRICTION') == 'true'
    J = [j for j in jobs() if len(sys.argv) < 3 or j[0] in sys.argv[2:]]
    bad = 0
    with open(sys.argv[1], 'a') as f, Pool(3) as pool:
        for r in pool.imap(one, J):
            f.write(json.dumps(r) + '\n')
            f.flush()
            bad += not r.get('ok', True)
            print(r, flush=True)
    print(len(J), 'rows,', bad, 'not ok')


if __name__ == '__main__':
    main()
