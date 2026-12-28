"""Does the hand hold the cloth alike on every mesh? The check of the row "Grip" in the first paper's locked plan (hub card #531).

    ASSISTIVE_FRICTION=true python -m tools.skin_contact.hold OUT.csv

A sleeve alone, no person and no gravity, in a process of its own for every mesh. Every hold a run can have: ``start`` the hand's in sleeve on, or the garment's in sleeve off; ``top``, ``cuff`` the edge that
the hand takes in sleeve off, three points of it; ``pinch`` one point of it. The mass of the held points; the force of every attachment with the hand 1 mm from them and everything at rest, in x, y and z; and,
as a second way, how far the held points give when they are pulled with 1 N together. ``free``: after letting go, how many attachments still act and what the points weigh against the cloth's others.

Needed, against today's mesh (1) with the same contact: mass within 1 %, stiffness within 10 %, the largest and the smallest force of one hold's attachments within 10 % of each other.
"""
import csv
import json
import os
import subprocess
import sys

import mujoco
import numpy as np

FIELDS = ('sleeve', 'width', 'contact', 'mesh', 'step', 'hold', 'points', 'mass_g', 'force_n', 'least_n', 'most_n', 'damping_ns_m', 'gives_n_mm', 'mass_ratio', 'stiffness_ratio', 'pulled_ratio', 'damping_ratio', 'spread', 'after', 'passed')


def sim_of(kind, width=1.0, step=None):
    """The sleeve alone as the environment's scenes have it, from the switches in the environment."""
    from assistive_mujoco.core import contact, scene
    from assistive_mujoco.core.sim import Simulator
    from assistive_mujoco.envs.agents.sleeve import Sleeve
    from tools.bent_elbows import bar
    from tools.skin_contact.meter import install
    from tools.sleeve_mesh import mesh
    from tools.sleeve_off.grip import TwoGripSleeve
    install()
    mesh.install()
    bar.install()
    base = Sleeve if kind == 'on' else TwoGripSleeve
    sleeve = type('S', (base,), dict(CUFF_RADIUS=base.CUFF_RADIUS * width, BASE_RADIUS=base.BASE_RADIUS * width))()
    dt = step or 0.0025 / mesh.chosen()
    s = scene.new_world(dt, (0, 0, 0), name='cloth')
    sleeve.add_to_scene(s, [])
    m = s.compile()
    contact.apply(m)
    sim = Simulator(m, dt, (0, 0, 0), 1)
    sim.reset()
    sleeve.bind(sim)
    sleeve.place(np.array([0.0, 0, 1]))
    sleeve.move_anchor(np.array([0.0, 0, 1]))
    sim.forward()
    return sim, sleeve


def ties(sim):
    """The attachments that act: {equality: cloth body}, and the mocap bodies they hang on."""
    m, d = sim.model, sim.data
    q = [e for e in range(m.neq) if m.eq_type[e] == mujoco.mjtEq.mjEQ_CONNECT and d.eq_active[e]]
    return {e: int(m.eq_obj1id[e]) for e in q}, sorted({int(m.body_mocapid[m.eq_obj2id[e]]) for e in q})


def force(sim, move=0.0, speed=0.0):
    """Every attachment's force (N) with the hand ``move`` m from its points and the points moving with ``speed`` m/s, when nothing speeds up; mean of x, y and z."""
    m, d = sim.model, sim.data
    held, hands = ties(sim)
    F = {e: 0.0 for e in held}
    keep = d.mocap_pos.copy(), d.qvel.copy()
    for axis in range(3):
        d.mocap_pos[hands, axis] += move
        d.qvel[:] = 0
        d.qvel[m.body_dofadr[list(held.values())] + axis] = speed
        mujoco.mj_forward(m, d)
        for e in held:
            r = (d.efc_type[:d.nefc] == mujoco.mjtConstraint.mjCNSTR_EQUALITY) & (d.efc_id[:d.nefc] == e)
            F[e] += float(np.linalg.norm((d.efc_D * d.efc_aref)[:d.nefc][r])) / 3
        d.mocap_pos[:], d.qvel[:] = keep
    mujoco.mj_forward(m, d)
    return F


def gives(sim, load=1.0, seconds=1.0):
    """N per mm: a slow, equal pull on all held points until they rest."""
    m, d = sim.model, sim.data
    b = np.array(list(ties(sim)[0].values()))
    q, v, x = d.qpos.copy(), d.qvel.copy(), d.xpos[b, 1].copy()
    d.xfrc_applied[b, 1] = load / len(b)
    for _ in range(round(seconds / m.opt.timestep)):
        sim.physics_step()
    by = float((d.xpos[b, 1] - x).mean())
    d.xfrc_applied[:], d.qpos[:], d.qvel[:] = 0, q, v
    sim.forward()
    return load / by / 1000


def row(sim, name):
    held, _ = ties(sim)
    F, B = force(sim, move=1e-3), force(sim, speed=0.01)
    return dict(hold=name, points=len(held), mass_g=1000 * sim.model.body_mass[list(held.values())].sum(), force_n=sum(F.values()), least_n=min(F.values()), most_n=max(F.values()), damping_ns_m=100 * sum(B.values()), gives_n_mm=gives(sim), after='')


def child(kind, width):
    sim, s = sim_of(kind, width)
    m, d = sim.model, sim.data
    out = [row(sim, 'start')]
    if kind == 'off':
        built = m.body_mass.copy()
        inside = built[s.body_of[s.N_AROUND * s.RING]]
        s.release()
        gone = not ties(sim)[0] and np.allclose(m.body_mass[s.bodies], inside, rtol=1e-9)
        out[0]['after'] = 'free' if gone else 'NOT free'
        for name, edge, pinch in (('top', 'top', False), ('cuff', 'cuff', False), ('pinch', 'cuff', True)):
            s.hold(s.points(edge, (0, 0, 1), pinch), d.xpos[s.body_of[0]].copy())
            sim.forward()
            r = row(sim, name)
            s.let_go()
            fine = getattr(s, 'new', np.zeros(0, int))
            ok = not ties(sim)[0] and np.allclose(m.body_mass[[*s.body_of, *fine]], inside, rtol=1e-9)
            r['after'] = 'free' if ok else 'NOT free'
            out.append(r)
        s.hold(s.points('cuff', (0, 0, 1)), d.xpos[s.body_of[0]].copy())   # a run may end with the cloth in the hand
        s.bind(sim)
        s.hold_again()
        if not np.array_equal(m.body_mass, built):
            out[0]['after'] = 'NOT as built'
    print(json.dumps(out))


def measure(kind, mesh, contact='arm, shared', width=1.0):
    env = {k: v for k, v in os.environ.items() if k not in ('ASSISTIVE_GRIP', 'ASSISTIVE_GRAB', 'ASSISTIVE_CLOTH_MESH', 'ASSISTIVE_CLOTH_SKIN')}
    env.update(ASSISTIVE_FRICTION='true', ASSISTIVE_CLOTH_MESH=str(mesh), ASSISTIVE_CLOTH_SKIN=contact, OMP_NUM_THREADS='1')
    if mesh > 1:
        env['ASSISTIVE_GRIP' if kind == 'on' else 'ASSISTIVE_GRAB'] = 'bar'
    r = subprocess.run([sys.executable, '-W', 'ignore', '-m', 'tools.skin_contact.hold', '--child', kind, str(width)], env=env, capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError(r.stderr[-2000:])
    return json.loads(r.stdout.splitlines()[-1])


def compare(kind, contact='arm, shared', width=1.0):
    """The rows for both meshes, the finer one judged by the plan's numbers."""
    a, b = (measure(kind, n, contact, width) for n in (1, 2))
    out = []
    for n, rows in ((1, a), (2, b)):
        for old, r in zip(a, rows):
            r.update(sleeve=kind, width=width, contact=contact, mesh=n, step=0.0025 / n, mass_ratio=r['mass_g'] / old['mass_g'], stiffness_ratio=r['force_n'] / old['force_n'], pulled_ratio=r['gives_n_mm'] / old['gives_n_mm'],
                     damping_ratio=r['damping_ns_m'] / old['damping_ns_m'], spread=r['most_n'] / r['least_n'] - 1)
            good = abs(r['mass_ratio'] - 1) <= 0.01 and abs(r['stiffness_ratio'] - 1) <= 0.10 and abs(r['pulled_ratio'] - 1) <= 0.10 and r['spread'] <= 0.10 and not r['after'].startswith('NOT')
            r['passed'] = 'yes' if good else 'NO'
            out.append(r)
    return out


def main():
    with open(sys.argv[1], 'w', newline='') as f:
        w = csv.DictWriter(f, FIELDS)
        w.writeheader()
        for kind in ('on', 'off'):
            for width in (1.0, 1.4):                                       # the usual sleeve and a wide one for thick arms
                for r in compare(kind, width=width):
                    r = {k: float('%.4g' % v) if isinstance(v, float) else v for k, v in r.items()}
                    w.writerow(r)
                    print(' '.join('%s=%s' % (k, r[k]) for k in FIELDS if k not in ('contact', 'step')), flush=True)


if __name__ == '__main__':
    if sys.argv[1] == '--child':
        child(sys.argv[2], float(sys.argv[3]))
    else:
        main()
