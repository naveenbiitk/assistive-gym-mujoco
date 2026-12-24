"""Does the person lie in the bed? After the coming to rest that every bed scene here starts with: how far the person moved, what hangs over the edge, what lies on the floor (card 424).

    [IN_BED=1] ASSISTIVE_BODY=real python -m tools.base_clear.lies --people 545410-545479 --bodies "usual;real;1.6 shaped"
"""
import argparse
import csv
import multiprocessing as mp
import os
import time

os.environ.setdefault('OMP_NUM_THREADS', '1')

import mujoco                                                                                            # noqa: E402
import numpy as np                                                                                       # noqa: E402

FIELDS = ('body', 'person', 'pose', 'gender', 'waist_cm', 'start_depth', 'moved', 'rolled', 'com_out', 'left', 'right', 'lowest', 'lowest_part', 'out_share', 'weight_low', 'seconds')
EDGE = 0.52                                                               # half the width of the mattress
IN_BED = os.environ.get('IN_BED') == '1'


def one(job):
    from assistive_mujoco.envs.human_setups import BedSettler
    from tools.blanket_cover import scene as bed
    from tools.thick_bodies.run import of_body
    from tools.thick_bodies.sizes import waist
    name, seed = job
    p = bed.person(seed)
    more, trunk = of_body(name, seed, p)
    kw = {k: eval(v) for k, v in (q.split('=') for q in more.split('|') if q)}                           # noqa: S307  (our own text)
    w = bed.Way(**kw)
    p = bed.resized(p, w)
    size = bed.size_of(p, w)
    s = BedSettler(p.gender, size)
    t0 = time.time()
    r = bed.settle(p, size, IN_BED)
    took = time.time() - t0
    m, d = s.model, s.sim.data

    def put(pos, quat, q):
        s.sim.reset()
        for n, v in q.items():
            d.qpos[m.jnt_qposadr[s.hinge_ids[s.hinge_names.index(n)]]] = v
        d.qpos[s.free_qadr:s.free_qadr + 7] = [*pos, *quat]
        mujoco.mj_forward(m, d)
    want = np.zeros(4)
    from assistive_mujoco.core.transforms import quat_from_euler
    mujoco.mju_mulQuat(want, quat_from_euler([0, np.radians(p.roll), 0]), quat_from_euler([-np.pi / 2, 0, 0]))
    start = np.array([bed.CENTRE + p.place[0], 0.2 + p.place[1], 1.06])
    q0 = dict.fromkeys(s.hinge_names, 0.0)
    q0.update({'j_' + k: np.radians(v) for k, v in p.angles})
    put(start, want, q0)
    depth = min([float(c.dist) for c in d.contact[:d.ncon]] or [0.0])
    put(r['root_pos'], r['root_quat'], r['q'])
    e = np.zeros(3)
    mujoco.mju_subQuat(e, want, np.array(r['root_quat']))
    H = [b for b in range(1, m.nbody) if m.body(b).name.startswith('human/')]
    mass = m.body_mass[H]
    com = (mass[:, None] * d.xipos[H]).sum(0) / mass.sum()
    G = [g for g in range(m.ngeom) if m.geom_bodyid[g] in H and (m.geom_contype[g] or m.geom_conaffinity[g])]
    lo, hi, low = [], [], []
    for g in G:
        c, h, R = m.geom_aabb[g, :3], m.geom_aabb[g, 3:], d.geom_xmat[g].reshape(3, 3)
        at, half = d.geom_xpos[g] + R @ c, np.abs(R) @ h
        lo.append(at[0] - half[0]), hi.append(at[0] + half[0]), low.append(at[2] - half[2])
    k = int(np.argmin(low))
    out = np.abs(d.xipos[H][:, 0] - bed.BED_MIDDLE) > EDGE
    return dict(body=name, person=seed, pose=p.pose, gender=p.gender, waist_cm=round(waist(trunk, p.gender), 1), start_depth=round(depth, 3), moved=round(float(np.linalg.norm(r['root_pos'] - start)), 3), rolled=round(float(np.degrees(np.linalg.norm(e))), 1),
                com_out=round(float(abs(com[0] - bed.BED_MIDDLE)), 3), left=round(float(min(lo)) - bed.BED_MIDDLE, 3), right=round(float(max(hi)) - bed.BED_MIDDLE, 3), lowest=round(float(min(low)), 3), lowest_part=m.body(int(m.geom_bodyid[G[k]])).name.split('/')[-1],
                out_share=round(float(mass[out].sum() / mass.sum()), 3), weight_low=round(float(mass[d.xipos[H][:, 2] < 0.65].sum() / mass.sum()), 3), seconds=round(took, 1))


def main():
    from tools.blanket_cover.run import people_of
    a = argparse.ArgumentParser()
    a.add_argument('--people')
    a.add_argument('--bodies', default='usual;real')
    a.add_argument('--out')
    a.add_argument('--show', action='store_true')
    a = a.parse_args()
    with mp.get_context('spawn').Pool(4) as pool:
        rows = pool.map(one, [(b, p) for b in a.bodies.split(';') for p in people_of(a.people)], chunksize=2)
    with open(a.out, 'w', newline='') as f:
        w = csv.DictWriter(f, FIELDS)
        w.writeheader()
        w.writerows(rows)
    for b in a.bodies.split(';'):
        v = [r for r in rows if r['body'] == b]
        print('%-12s %d people: rolled over 30 deg %d, more than 3 %% of the weight below the mattress %d, middle of the weight over 25 cm from the bed\'s middle %d, some part more than 25 cm over the edge %d' % (
            b, len(v), sum(r['rolled'] > 30 for r in v), sum(r['weight_low'] > 0.03 for r in v), sum(r['com_out'] > 0.25 for r in v), sum(max(-r['left'], r['right']) > EDGE + 0.25 for r in v)))
        for r in v:
            if a.show and (r['weight_low'] > 0.03 or r['com_out'] > 0.25 or r['rolled'] > 30):
                print('    ', {k: r[k] for k in FIELDS[1:]})


if __name__ == '__main__':
    main()
