"""Sleeve on: the foot of a robot on the wheelchair stays out of the way of the arm if the person bends it further (card 505).

The start looks whether the base is free of the arm as the person sits there (``fit``, card 353). Some people then bend the elbow while the sleeve goes on; the hand comes 7 cm down and 8 cm inwards and lands on the
Jaco's first link, which turns about its own axis: no joint takes it away, and the hand stayed pressed with up to 97 N under every method (card 499).

``clear`` looks at the arm once more as it would be with shoulder and elbow bent 15 degrees further than they are now, whoever sits there, and moves the base only where less than 3 cm would be left, by the smallest
move that leaves 5 cm: card 441's check (tools/sleeve_off/stand.py) with its numbers. It belongs to the scene and is the same for every method. Everybody else starts exactly as before. The robot takes the person to be
2 cm from where they are. On with ``ASSISTIVE_ARM=clear=1``, or ``clear=1`` in the text of the start.
"""
import mujoco
import numpy as np

from tools.sleeve_off import stand

BENDS = {'shoulder_x': 15.0, 'elbow': -15.0}                            # degrees; as far as the moving person of tools/generalization/motion.py bends. The robot is not told who will
FREE = 0.03                                                             # m between the foot itself and the wheelchair, whose front wheel stands under it


def foot(u):
    """The parts that the arm can come down on and that no joint takes away: the foot and the first link. The gym's Jaco has a foot that nothing can touch; what is seen of it counts here."""
    m, r = u.sim.model, u.robot
    first = {b for b in range(m.nbody) if m.body_rootid[b] == m.body_rootid[r.base_id] and _joints(m, b) <= 1}
    solid = [g for g in r.geoms if m.geom_bodyid[g] in first and (m.geom_contype[g] or m.geom_conaffinity[g])]
    stands = {b for b in first if _joints(m, b) == 0}
    seen = [g for g in range(m.ngeom) if m.geom_bodyid[g] in stands and m.geom_type[g] == mujoco.mjtGeom.mjGEOM_MESH]
    return sorted({*solid, *seen}), seen


def _joints(m, b):
    n = 0
    while b:
        n, b = n + m.body_jntnum[b], m.body_parentid[b]
    return n


def clear(env, person, options, more):
    """Moves the mount in ``more`` (m, as ``tuned_script.run.other_mount`` takes it) where the arm needs it. ``u.base_row`` says what was found and done (cm).
    ``clear=2`` is the control and no way to stand: the base goes as far, for the same people, but where the least room is left."""
    from tools.tuned_script.run import other_mount, see_person
    u = env.unwrapped
    u.base_row = {}
    if u.robot.placement != 'wheelchair':
        return
    see_person(env, person, options)
    arm, wrong, (G, seen) = stand.postures(u, BENDS), stand.told(person), foot(u)
    first = now = stand.room(u, arm, wrong, foot=G)
    far, way = 0.0, ''
    if first < stand.LEAST:
        way = 'none found'
        for f, w in stand.places(u, arm, wrong, foot=G):
            out, back, up = f * np.array(stand.WAYS[w])
            if beside(u, seen, (out, back, up)) >= FREE:
                if more['clear'] == 2:
                    w = min(stand.WAYS, key=lambda k: stand.room(u, arm, wrong, f * np.array(stand.WAYS[k]), foot=G))
                    out, back, up = f * np.array(stand.WAYS[w])
                far, way = f, w
                more.update(out=more.get('out', 0.0) + out, front=more.get('front', 0.0) - back, down=more.get('down', 0.0) - up)
                other_mount(u, more)
                now = stand.room(u, arm, wrong, (out, back, up), foot=G)
                break
    u.base_row = dict(base_room=round(100 * first, 1), base_moved=round(100 * far, 1), base_way=way, base_after=round(100 * now, 1))


def beside(u, seen, move=(0.0, 0.0, 0.0), most=0.1):
    """How far the foot itself, moved, is from the wheelchair and the legs (m)."""
    m, d, seg = u.sim.model, u.sim.data, np.zeros(6)
    others = [g for g in u.furniture_geoms if m.geom_contype[g]] + [g for g in u.human_geoms if (m.geom_contype[g] or m.geom_conaffinity[g]) and m.body(m.geom_bodyid[g]).name.split('_')[-1] in ('thigh', 'shin', 'foot')]
    there, least = d.geom_xpos[seen].copy(), most
    d.geom_xpos[seen] = there + np.asarray(move)
    for g in seen:
        least = min([least, *(mujoco.mj_geomDistance(m, d, int(g), int(o), most, seg) for o in others)])
    d.geom_xpos[seen] = there
    return float(least)
