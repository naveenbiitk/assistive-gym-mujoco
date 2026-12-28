"""Where the sleeve presses while it comes off: one line for every half second of the pull (card 432).

    ASSISTIVE_FRICTION=true python -m tools.moist_skin.off_trace "script|slow=0.03" 585018 --friction 0.65

felt: what the hand feels in the fabric (N). cuff: the cuff's points from the elbow along the forearm, nearest and furthest (cm). rings: the force (N) by ring of the sleeve, from the shoulder end to the cuff.
"""
import argparse
import os

os.environ.setdefault('OMP_NUM_THREADS', '1')

import numpy as np                                                                                       # noqa: E402


def trace(name, person, friction, step=''):
    os.environ.update(ASSISTIVE_MORE='|friction=%s' % friction if friction else '', ASSISTIVE_STEP=step, ASSISTIVE_START='')
    from assistive_mujoco.envs.dressing import DressingEnv
    from tools.compare import others, run, sizes
    from tools.dressing_path.run import ROBOTS
    from tools.sleeve_off import run as off
    DressingEnv.EVERY_PHYSICS_STEP = True
    sizes.finer(step or None)
    run.skin('sleeve off')
    log, inside, ready = [], [False], off.ready

    def then(*a, **k):
        t = ready(*a, **k)
        inside[0] = t
        return t
    off.ready = then

    def watch(u):
        if not inside[0]:
            return
        s, e, w, tip = off.arm_line(u)
        p, rings, parts = u.sleeve.positions(), np.zeros(u.sleeve.N_ALONG), {}
        for g, point, f, _ in u.sleeve.contacts(u.human_geoms):
            n = np.linalg.norm(f)
            rings[int(np.argmin(np.linalg.norm(p - point, axis=1))) // u.sleeve.N_AROUND] += n
            b = u.sim.model.body(u.sim.model.geom_bodyid[g]).name.split('/')[-1]
            parts[b] = parts.get(b, 0.0) + n
        c = 100 * (p[-u.sleeve.N_AROUND:] - e) @ (tip - e) / np.linalg.norm(tip - e)
        log.append((inside[0].phase, u.cloth_force_newtons, u.sleeve.pull(), c.min(), c.max(), off.rings(u), rings, parts))
    job = ('sleeve off', ROBOTS[person % 5], others.ARMS[person // 5 % 4], name, person)
    task, robot, cond, _, _ = job
    r = off.episode((robot, 'nominal', cond, others.split(task, name)[2], person), watch)
    off.ready = ready
    print('== %s %d %s %s friction %s: good %s, rings left %s, most %s N %s' % (name, person, robot, cond, friction or 'as it is', off.good(r), r.get('rings_left'), r.get('off_n'), r['error']))
    for i in range(0, len(log), 5):
        i = max(range(i, min(i + 5, len(log))), key=lambda k: log[k][1])
        ph, n, felt, a, b, left, rings, parts = log[i]
        if ph != 'reach':
            print('%5.1f s %-5s %5.1f N felt %4.1f cuff %4.0f to %4.0f rings on %d | %s %s' % (i / 10, ph, n, felt, a, b, left, np.round(rings, 1), ', '.join('%s %.1f' % kv for kv in sorted(parts.items(), key=lambda kv: -kv[1]) if kv[1] > 0.3)))


if __name__ == '__main__':
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('ways')
    a.add_argument('people')
    a.add_argument('--friction', default='')
    a.add_argument('--step', default='')
    a = a.parse_args()
    for q in map(int, a.people.split(',')):
        for w in a.ways.split(';'):
            trace(w, q, a.friction, a.step)
