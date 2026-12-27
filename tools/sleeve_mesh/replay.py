"""The same way of the hand on every mesh (hub card #518).

    python -m tools.sleeve_mesh.replay record DIR 0.0025 446000-446029 "way, by the elbow"         # a run of the method, every move kept
    python -m tools.sleeve_mesh.replay again DIR 0.0025 446000-446009 "way, by the elbow" NAME      # the same moves, whatever the cloth does

The mesh comes from ASSISTIVE_CLOTH_MESH, the contact from ASSISTIVE_CLOTH_SKIN. The robot doesn't feel the cloth (its hand carries a point in the air), so the same moves are the same way. Kept for every
control step (0.1 s): the move, the hardest press since the last one, where it presses (N on each part of the person, ring of the sleeve), how far up the sleeve is, the sleeve's old points and the arm.
"""
import os
import sys

os.environ.setdefault('OMP_NUM_THREADS', '1')

import numpy as np                                                        # noqa: E402

from tools.compare import sizes, sleeve                                   # noqa: E402
from tools.compare.run import skin as friction                            # noqa: E402
from tools.sleeve_mesh import mesh, run                                   # noqa: E402,F401  (contact and mesh)

PARTS = ('upperarm', 'forearm', 'hand', 'other')


class Moves:
    def __init__(self, moves, n):
        self.moves, self.k, self.none = moves, -1, np.zeros(n, np.float32)

    def action(self):
        self.k += 1
        return self.moves[self.k] if self.k < len(self.moves) else self.none


def one(robot, cond, method, person, step, moves=None):
    from assistive_mujoco.envs.dressing import DressingEnv
    from tools.dressing_path.ring import ring_up
    DressingEnv.EVERY_PHYSICS_STEP = True
    sizes.finer(step)
    friction('sleeve on')
    kept = {k: [] for k in ('moves', 'force', 'up', 'at', 'ring', 'cloth', 'arm', 'hand', 'length')}
    make = sleeve.method

    def with_moves(name, u, *a):
        m = make(name, u, *a) if moves is None else Moves(moves, u.action_robot_len)
        act = m.action
        m.action = lambda: (kept['moves'].append(np.array(act(), np.float32)), kept['moves'][-1])[1]
        return m

    def watch(u):
        m, d, s = u.sim.model, u.sim.data, u.sleeve
        by, rings, x = np.zeros(4), np.zeros(s.N_ALONG), s.positions()
        for geom, point, force, _ in s.contacts(u.human.geoms):
            f, name = float(np.linalg.norm(force)), m.body(int(m.geom_bodyid[geom])).name
            by[next((i for i, p in enumerate(PARTS) if p in name.replace('_', '').replace('left', '').replace('right', '')), 3)] += f
            rings[int(np.argmin(np.linalg.norm(x - point, axis=1))) // s.N_AROUND] += f
        kept['force'].append(u.cloth_force_newtons)
        kept['up'].append(ring_up(u)[0])
        kept['at'].append(by)
        kept['ring'].append(rings)
        kept['cloth'].append(x)
        kept['arm'].append([d.xpos[i].copy() for i in (u.shoulder_id, u.elbow_id, u.wrist_id)])
        kept['hand'].append(d.mocap_pos[s.anchor_mocap].copy())
    sleeve.method = with_moves
    try:
        r = sleeve.episode((robot, cond, method, person), watch=watch)
    finally:
        sleeve.method = make
    return r, {k: np.array(v, np.float32) for k, v in kept.items() if len(v)}


def job(a):
    what, where, step, person, method, name = a
    from tools.compare.run import ROBOTS, SIX
    robot, cond = ROBOTS[person % 5], SIX[person // 5 % 6]
    short = 'way' if method.startswith('way') else method.split('|')[0]
    file = '%s/%s_%s_%d.npz' % (where, short, name, person)
    if os.path.exists(file):
        return
    moves = None if what == 'record' else np.load('%s/%s_first_%d.npz' % (where, short, person))['moves']
    r, k = one(robot, cond, method, person, step, moves)
    np.savez_compressed(file, row=str(r), **k)
    print(name, person, {x: r.get(x) for x in ('good', 'up', 'peak_n', 'at', 'error')}, flush=True)


if __name__ == '__main__':
    from multiprocessing import get_context
    what, where, step, people, method, *name = sys.argv[1:]
    os.makedirs(where, exist_ok=True)
    lo, hi = map(int, people.split('-'))
    with get_context('spawn').Pool(int(os.environ.get('WORKERS', 1)), maxtasksperchild=1) as p:
        list(p.imap_unordered(job, [(what, where, step, x, method, name[0] if name else 'first') for x in range(lo, hi + 1)]))
