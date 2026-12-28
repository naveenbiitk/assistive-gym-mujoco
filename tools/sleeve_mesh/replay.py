"""The same way of the hand on every mesh (hub card #518).

    python -m tools.sleeve_mesh.replay record DIR 0.0025 446000-446029 "way, by the elbow"         # a run of the method, the hand's way kept
    python -m tools.sleeve_mesh.replay again DIR 0.0025 446000-446009 "way, by the elbow" NAME      # the same way of the hand, whatever the cloth does

The mesh comes from ASSISTIVE_CLOTH_MESH, the contact from ASSISTIVE_CLOTH_SKIN. ``again``: the point that holds the sleeve goes the first run's way at every physics step, the robot stands still. (The same moves of the robot
don't do: with another step some robots start from another place.) Kept for every control step (0.1 s): the press at its end, where it presses (N on each part of the person, ring of the sleeve), how far
up the sleeve is, the sleeve's old points and the arm.
"""
import os
import sys

os.environ.setdefault('OMP_NUM_THREADS', '1')

import numpy as np                                                        # noqa: E402

from tools.compare import sizes, sleeve                                   # noqa: E402
from tools.compare.run import skin as friction                            # noqa: E402
from tools.sleeve_mesh import mesh, run                                   # noqa: E402,F401  (contact and mesh)

WAIT = float(os.environ.get('WAIT') or 0)                                 # s: the hand sets out so much later, and the sleeve, which swings from its start, meets the arm at another point of its swing
PARTS = ('upperarm', 'forearm', 'hand', 'other')


class Still:
    """The robot stands still; the hand's point goes the way that was kept."""

    def __init__(self, n):
        self.none = np.zeros(n, np.float32)

    def action(self):
        return self.none


def one(robot, cond, method, person, step, way=None):
    from assistive_mujoco.envs.agents.sleeve import Sleeve
    from assistive_mujoco.envs.dressing import DressingEnv
    from tools.dressing_path.ring import ring_up
    DressingEnv.EVERY_PHYSICS_STEP = True
    sizes.finer(step)
    friction('sleeve on')
    kept = {k: [] for k in ('way', 'force', 'up', 'at', 'ring', 'cloth', 'arm')}
    make, move, place = sleeve.method, Sleeve.move_anchor, Sleeve.place

    def move_kept(self, gripper):
        if way is not None:
            t = max(0.0, len(kept['way']) * float(step) - WAIT) / way[1]      # the way was kept at every physics step of the first run
            gripper = np.array([np.interp(t, np.arange(len(way[0])), way[0][:, i]) for i in range(3)])
        kept['way'].append(np.array(gripper))
        move(self, gripper)

    def place_kept(self, gripper):
        kept['way'].clear()
        place(self, gripper if way is None else way[0][0])

    def method_kept(name, u, *a):
        return make(name, u, *a) if way is None else Still(u.action_robot_len)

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
    sleeve.method, Sleeve.move_anchor, Sleeve.place = method_kept, move_kept, place_kept
    try:
        r = sleeve.episode((robot, cond, method, person), watch=watch)
    finally:
        sleeve.method, Sleeve.move_anchor, Sleeve.place = make, move, place
    return r, {k: np.array(v, np.float32) for k, v in kept.items()}


def job(a):
    what, where, step, person, method, name = a
    from tools.compare.run import ROBOTS, SIX
    robot, cond = ROBOTS[person % 5], SIX[person // 5 % 6]
    short = 'way' if method.startswith('way') else method.split('|')[0]
    file = '%s/%s_%s_%d.npz' % (where, short, name, person)
    if os.path.exists(file):
        return
    first = None if what == 'record' else np.load('%s/%s_first_%d.npz' % (where, short, person))
    r, k = one(robot, cond, method, person, step, None if first is None else (first['way'].astype(float), float(first['step'])))
    r['good'] = int(r['up'] >= 0.6 and r['cloth_n'] <= 10)
    np.savez_compressed(file, row=str(r), step=float(step), **k)
    print(name, person, {x: r.get(x) for x in ('good', 'up', 'peak_n', 'at', 'error')}, flush=True)


if __name__ == '__main__':
    from multiprocessing import get_context
    what, where, step, people, method, *name = sys.argv[1:]
    os.makedirs(where, exist_ok=True)
    lo, hi = map(int, people.split('-'))
    with get_context('spawn').Pool(int(os.environ.get('WORKERS', 1)), maxtasksperchild=1) as p:
        list(p.imap_unordered(job, [(what, where, step, x, method, name[0] if name else 'first') for x in range(lo, hi + 1)]))
