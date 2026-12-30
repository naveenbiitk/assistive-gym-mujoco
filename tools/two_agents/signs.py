"""Can anybody see early enough that a run goes wrong? Today's robot on the people of room.py, everything seen exactly (card 314).

    python -m tools.two_agents.signs --people 305000-305063 --workers 8
"""
import argparse
import multiprocessing as mp

import numpy as np

from tools.ask_pose.ask import PLAN
from tools.two_agents import room

STEPS = (80, 100, 120, 130, 140, 160, 200)


def one(p):
    seen, real = [], room.Mover.measure

    def spy(self):
        real(self)
        u = self.u
        d, wrist = u.sim.data, u.sim.data.xpos[u.wrist_id]
        arm = d.xpos[u.elbow_id] - wrist
        cuff = np.concatenate(u.sleeve.triangle_points()).mean(axis=0) - wrist
        on = lambda x: float(np.dot(x, arm) / np.dot(arm, arm))                       # noqa: E731    0 at the wrist, 1 at the elbow
        seen.append((float(u.robot_force_newtons + u.cloth_force_newtons), on(cuff), on(d.site_xpos[u.ee_site] - wrist)))
    room.Mover.measure = spy
    try:
        row = dict(zip(room.FIELDS, room.scene((p, [0], room.WAYS))[0]))
    finally:
        room.Mover.measure = real
    return row, np.array(seen)[-PLAN:]                                                # the waiting for a raised arm comes before the plan


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('--people', required=True)
    a.add_argument('--workers', type=int, default=8)
    a = a.parse_args()
    lo, hi = map(int, a.people.split('-'))
    with mp.Pool(a.workers) as pool:
        D = pool.map(one, range(lo, hi + 1), chunksize=2)
    kind = ['too hard' if room.hard(r) else 'good' if room.goal(r) else 'missed' for r, _ in D]
    G = {k: [(float(r['limit_n']), x) for (r, x), q in zip(D, kind) if q == k] for k in ('good', 'too hard', 'missed')}
    print({k: len(v) for k, v in G.items()}, '| missed: sleeve at 0 on the upper arm in', sum(float(r['up_end']) == 0 for (r, _), q in zip(D, kind) if q == 'missed'))
    signs = {'highest force so far, part of the limit': lambda l, x, t: x[:t, 0].max() / l, 'cuff behind on the forearm': lambda l, x, t: -x[t - 1, 1], 'gripper ahead of the cuff': lambda l, x, t: x[t - 1, 2] - x[t - 1, 1]}
    print('Chance that a run that fails looks worse than one that succeeds (0.5: no information) after', STEPS, 'of', PLAN, 'steps')
    for k in ('too hard', 'missed'):
        for n, f in signs.items():
            bad, good = (np.array([[f(l, x, t) for t in STEPS] for l, x in G[q]]) for q in (k, 'good'))
            print('%-9s %-41s' % (k, n), ' '.join('%.2f' % np.mean((bad[:, None, i] > good[None, :, i]) + 0.5 * (bad[:, None, i] == good[None, :, i])) for i in range(len(STEPS))))
    first = lambda x, v: int(np.argmax(x[:, 0] > v))                                  # noqa: E731
    for part in (0.25, 0.5):
        print('alarm at %.2f of the limit: rings in' % part, {k: '%d of %d' % (sum((x[:, 0] > part * l).any() for l, x in v), len(v)) for k, v in G.items()}, '| seconds before the limit:', sorted(round(0.1 * (first(x, l) - first(x, part * l)), 1) for l, x in G['too hard']))


if __name__ == '__main__':
    main()
