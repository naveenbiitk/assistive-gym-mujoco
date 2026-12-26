"""Where the sleeve presses while it goes on: one line for every half second, or with --short one line a run (card 432).

    ASSISTIVE_FRICTION=true python -m tools.moist_skin.sleeve_trace "way;ideal way" 562220 --friction 0.65 --step 0.005 [--short]

hand: the hand from the elbow, in cm: along the forearm, square to it towards the shoulder, out of the arm's plane. rings: the force (N) by ring of the sleeve, from the opening to the cuff.
along: the sum of the cloth's force along the part of the arm it lies on, positive towards the shoulder (N).
"""
import argparse
import os

os.environ.setdefault('OMP_NUM_THREADS', '1')

import numpy as np                                                                                       # noqa: E402


def trace(name, person, friction, step, short):
    os.environ.update(ASSISTIVE_MORE='|friction=%s' % friction if friction else '', ASSISTIVE_STEP=step)
    from tools.compare import run, sizes, sleeve
    from tools.compare.by_way import frame
    from tools.dressing_path.ring import ring_up
    sizes.finer(step)
    run.skin('sleeve on')
    log, seen = [], {}

    def watch(u):
        d, s = u.sim.data, u.sleeve
        S, E, W = (d.xpos[i] for i in (u.shoulder_id, u.elbow_id, u.wrist_id))
        ee = d.site_xpos[u.ee_site]
        seen.setdefault('out', np.array([0, 0, 1.0]) + 0.2 * (ee - E) / np.linalg.norm(ee - E))
        M = frame(S, E, W, seen['out'])
        seen['out'] = M[:, 2]
        p, rings, parts, along = s.positions(), np.zeros(s.N_ALONG), {}, 0.0
        for g, point, f, _ in s.contacts(u.human_geoms):
            n = np.linalg.norm(f)
            rings[int(np.argmin(np.linalg.norm(p - point, axis=1))) // s.N_AROUND] += n
            b = u.sim.model.body(u.sim.model.geom_bodyid[g]).name.split('/')[-1]
            parts[b] = parts.get(b, 0.0) + n
            axis = (S - E) if 'shoulder' in b or 'chest' in b or 'pecs' in b else (E - W)
            along += float(f @ axis / np.linalg.norm(axis))
        log.append((100 * M.T @ (ee - E), ring_up(u)[0], u.cloth_force_newtons, rings, parts, along))
    r = sleeve.episode((*scene(person), name, person), watch)
    print('== %s %d %s %s friction %s: good %d, up %s, most %s N %s' % (name, person, r['robot'], r['cond'], friction or 'as it is', r['good'], r['up'], r['peak_n'], r['error']))
    for i in ([int(np.argmax([x[2] for x in log])), len(log) - 1] if short and log else range(0, len(log), 5)):
        h, up, n, rings, parts, along = log[i]
        print('%5.1f s up %4.2f %5.1f N along %5.1f hand %s rings %s %s' % (i / 10, up, n, along, np.round(h).astype(int), np.round(rings, 1), ', '.join('%s %.1f' % kv for kv in sorted(parts.items(), key=lambda kv: -kv[1]) if kv[1] > 0.3)))
    return r


def scene(person):
    from tools.dressing_path.run import ROBOTS, SIX
    return ROBOTS[person % 5], SIX[person // 5 % 6]


if __name__ == '__main__':
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('ways')
    a.add_argument('people')
    a.add_argument('--friction', default='')
    a.add_argument('--step', default='0.005')
    a.add_argument('--short', action='store_true')
    a = a.parse_args()
    for q in map(int, a.people.split(',')):
        for w in a.ways.split(';'):
            trace(w, q, a.friction, a.step, a.short)
