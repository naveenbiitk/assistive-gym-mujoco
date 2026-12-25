"""Where and when a robot touches the person, and how far the person reaches out over the bed (card 424).

    export ASSISTIVE_FRICTION=true ASSISTIVE_BODY=real
    python -m tools.base_clear.why "lower legs" real "|after2" 545453
"""
import sys

import mujoco
import numpy as np

from tools.thick_bodies.run import scene_of


def reach(s):
    """How far the person, and the bed, reach to the person's left and right from the bed's middle line, and how low the lowest part beyond the bed hangs."""
    from tools.blanket_cover.scene import CENTRE
    m, d = s.sim.model, s.sim.data
    out = {}
    for name, geoms in (('person', list(s.human.geoms)), ('bed', s.bed_geoms), ('base 1', [g for g in s.robot_geoms[0]]), ('base 2', s.robot_geoms[1])):
        lo, hi = 9.0, -9.0
        for g in geoms:
            if name.startswith('base') and 'base_link' not in m.body(int(m.geom_bodyid[g])).name:
                continue
            c, h, R = m.geom_aabb[g, :3], m.geom_aabb[g, 3:], d.geom_xmat[g].reshape(3, 3)
            at, half = d.geom_xpos[g] + R @ c, np.abs(R) @ h
            lo, hi = min(lo, at[0] - half[0]), max(hi, at[0] + half[0])
        out[name] = (round(float(lo - CENTRE), 3), round(float(hi - CENTRE), 3))
    return out


def main(target, name, way, seed, task='towel'):
    run, s, p, trunk = scene_of(task, target, name, way, int(seed))
    m, d = s.sim.model, s.sim.data
    print(seed, target, way, p.pose, p.gender, 'trunk %.2f' % trunk, 'bed down %.2f' % s.low, reach(s))
    part = lambda g: m.body(int(m.geom_bodyid[g])).name                                                  # noqa: E731
    H, robots = set(s.human.geoms), set(s.robot_geoms[0]) | set(s.robot_geoms[1])
    deep = {}
    for c in d.contact[:d.ncon]:
        a, b = (int(g) for g in c.geom)
        if a >= 0 and b >= 0 and (a in H or b in H) and c.dist < -0.01:
            k = tuple(sorted((part(a), part(b))))
            deep[k] = min(deep.get(k, 0), round(float(c.dist), 3))
    print('  deeper than 1 cm at the start:', deep)
    seen, feel = {}, s.sim.on_substep

    def look():
        feel()
        f = s.forces
        for i in range(d.ncon):
            a, b = (int(g) for g in d.contact.geom[i])
            if (a in H and b in robots) or (b in H and a in robots):
                k = (part(a), part(b)) if a in H else (part(b), part(a))
                n = float(f.normal[i])
                if n > seen.get(k, (0,))[0]:
                    seen[k] = (round(n, 1), len(steps), [round(float(v), 2) for v in d.contact.pos[i]])
    steps = []
    s.sim.on_substep = look
    try:
        r = s.run(lambda s, phase: steps.append((phase, [b.robot.base_pose()[0][:2].round(2).tolist() for b in s.bases])))
        print('  covered %.2f, cloth %.1f N, robot on person %.0f N, robots %.0f N' % (r['cover_min'], r['cloth_n'], r['robot_person_n'], r['robots_n']))
    except Exception as x:                                                                               # noqa: BLE001
        print('  stopped:', x)
    for k, v in sorted(seen.items(), key=lambda q: q[1][1])[:12]:
        print('  ', k, 'N %.0f at step %d (%s) of %d, at %s, bases %s' % (v[0], v[1], steps[min(v[1], len(steps) - 1)][0], len(steps), v[2], steps[min(v[1], len(steps) - 1)][1]))


if __name__ == '__main__':
    main(*sys.argv[1:])
