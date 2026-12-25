"""One run step by step (card 396): python -m tools.other_people.trace "sleeve on" "1.6 times thicker" 446002 [way=|easy=0.03]

Sleeves: every second, how far the sleeve is, the force of the cloth by part of the arm, how round the narrow end is. Bed and bib: every second, cover, force by part of the body, pull on the hands.
``way`` adds to the script's own text, to ask what would have helped (used people only).
"""
import sys
from collections import Counter

import numpy as np

from tools.other_people import run as R


def part(m, g):
    return m.body(int(m.geom_bodyid[g])).name.split('/')[-1].replace('left_', '').replace('right_', '')


def sleeve(u, *_):
    S, m = sleeve, u.sim.model
    S.n += 1
    F = Counter()
    for g, _, f, _ in u.sleeve.contacts(u.human_geoms):
        F[part(m, g)] += float(np.linalg.norm(f))
    S.peak = max(S.peak, sum(F.values()))
    if S.n % 10 == 0:
        from tools.dressing_path.ring import ring_up
        from tools.sleeve_off.run import rings
        p = u.sleeve.positions().reshape(-1, 3)
        cuff = p[-u.sleeve.N_AROUND:]
        round_ = np.linalg.norm(cuff - np.roll(cuff, 1, axis=0), axis=1).sum()
        e, w = u.sim.data.xpos[u.elbow_id], u.sim.data.xpos[u.wrist_id]
        along = (w - e) / np.linalg.norm(w - e)
        print('%4.0f s  up %5.2f  rings on %d  shoulder end %+4.0f cm, cuff %+4.0f cm along the forearm from the elbow | cuff %2.0f cm round | cloth %4.1f N: %s | own arm %.1f N' % (
            S.n / 10, ring_up(u)[0], rings(u), 100 * (p[:u.sleeve.N_AROUND].mean(axis=0) - e) @ along, 100 * (cuff.mean(axis=0) - e) @ along, 100 * round_, sum(F.values()), ', '.join('%s %.1f' % kv for kv in F.most_common(4)), u.robot_force_newtons), flush=True)


sleeve.n, sleeve.peak = 0, 0.0


def bed(c, phase):
    S, f, m = bed, c.forces, c.sim.model
    S.n += 1
    f.read()                                                            # the contacts of now: the step's last ones have moved on
    on = f.geom.max(axis=1, initial=-1)
    F = Counter()
    for k in np.flatnonzero(f.flex & f.is_in['person'][on]):
        F[part(m, on[k])] += float(f.size[k])
    if S.n % 10 == 0 or phase != S.phase:
        view = getattr(c, 'area', None) or c.view
        a = view.look()
        print('%4.0f s  %-9s covered %3.0f %%, head or face %2.0f %% | cloth %4.1f N (most %4.1f): %s | pull on the hands %.1f N | hands at %s cm' % (
            S.n / 10, phase, 100 * a[0], 100 * a[1], sum(F.values()), c.peak['cloth'], ', '.join('%s %.1f' % kv for kv in F.most_common(5)), c.pulls().max() if hasattr(c, 'pulls') else f.grip(c.grips), '; '.join('%.0f %.0f %.0f' % tuple(100 * b.tip()) for b in c.bases)), flush=True)
        S.phase = phase


bed.n, bed.phase = 0, ''


def main():
    task, group, person, *more = sys.argv[1:]
    target = ''
    for x in more:
        k, v = x.split('=', 1)
        if k == 'target':
            target = v
        elif k == 'way':
            from tools.compare import others
            from tools.compare import sleeve as on
            assert not 516000 <= int(person) <= 516999, 'a changed script only on used people'
            if task == 'sleeve on':
                on.OURS += v
            else:
                others.TASKS[task]['methods']['script'] += v
                others.OFF += v if task == 'sleeve off' else ''
    r = R.episode((task, group, int(person), target), sleeve if 'sleeve' in task else bed)
    print({k: v for k, v in r.items() if v != ''})


if __name__ == '__main__':
    main()
