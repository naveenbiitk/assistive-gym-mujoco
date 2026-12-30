"""Why does the person's hand rise in the second before the pull, and does it cost anything? (card 370)

    python -m tools.dressing_path.rising_hand cause --people 446000-446019 --out ROWS.csv          # joints, targets, torques and contacts at the start of that second and its end
    python -m tools.dressing_path.rising_hand without --people 446000-446019                       # the same with one contact switched off
    python -m tools.dressing_path.rising_hand cost --gap GAP.csv --runs ROWS.csv [ROWS2.csv]       # room when the pull begins (no_start gap) beside what the runs gave

The scene is the one of card 368 (``|thick=1|climb=0.04``), only the set-up, no pull.
"""
import argparse
import csv
import os
from collections import Counter

os.environ.setdefault('OMP_NUM_THREADS', '1')

import mujoco                                                                                            # noqa: E402
import numpy as np                                                                                       # noqa: E402

from tools.tuned_script import run as script                                                             # noqa: E402

FIELDS = ('robot', 'cond', 'person', 'gender', 'kind', 'hand_up_mm', 'joint', 'joint_deg', 'target_minus_start_deg', 'overlap_mm', 'between', 'servo', 'gravity', 'constraint', 'spring', 'others_deg',
          'cloth_n', 'robot_n', 'chest_arm_end_n')
CONDS = ('nominal', 'small', 'large', 'posture+', 'posture-', 'elbow bends mid-pull', '1.1 times thicker', '1.2 times thicker', '1.3 times thicker', '1.4 times thicker', '1.5 times thicker',
         '1.6 times thicker', '1.8 times thicker', '2 times thicker')


def name(m, body):
    return m.body(body).name.split('/')[-1]


def second(robot, cond, person, off='', rest=False):
    """One person's second before the pull: a row of FIELDS, or None without a starting posture. ``off``: 'chest' or 'robot', its contacts are switched off for that second."""
    u, s = script.env_of(robot, cond).unwrapped, {}
    script.free_arm(u, rest)
    script.see_person(u, person)
    script.other_mount(u, dict((k, float(v)) for k, v in (x.split('=') for x in (script.for_thickness(u) + '|climb=0.04').strip('|').split('|'))))
    m, d, h, hang = u.sim.model, u.sim.data, u.human, u._hang_sleeve
    hand = next(g for g in u.human_geoms if name(m, m.geom_bodyid[g]) == 'left_hand')

    def force(a, b):
        z, f = np.zeros(6), 0.0
        for i in range(d.ncon):
            g = [int(x) for x in d.contact[i].geom]
            if min(g) >= 0 and {name(m, m.geom_bodyid[x]) for x in g} == {a, b}:
                mujoco.mj_contactForce(m, d, i, z)
                f += z[0]
        return f

    def one_second(strength):
        mujoco.mj_forward(m, d)
        mine = set(map(int, u.human_geoms))
        s['touch'] = sorted((round(1000 * d.contact[i].dist, 1), *sorted(name(m, m.geom_bodyid[int(g)]) for g in d.contact[i].geom))
                            for i in range(d.ncon) if min(d.contact[i].geom) >= 0 and mine & set(map(int, d.contact[i].geom)))
        v, own = h.dofadr, d.qfrc_gravcomp[h.dofadr].copy()
        s['torque'] = d.qfrc_actuator[v].copy(), own - d.qfrc_bias[v], d.qfrc_constraint[v].copy(), d.qfrc_passive[v] - own
        s['q'], s['hand'], s['target'] = d.qpos[h.qadr].copy(), d.geom_xpos[hand].copy(), d.ctrl[h.actuators].copy()
        G = [g for g in range(m.ngeom) if (off == 'chest' and name(m, m.geom_bodyid[g]) == 'chest') or (off == 'robot' and g in set(u.robot_geoms))]
        m.geom_contype[G] = m.geom_conaffinity[G] = 0
        hang(strength)
    old = m.geom_contype.copy(), m.geom_conaffinity.copy()
    u._hang_sleeve = one_second
    try:
        u.reset(seed=person)
    except script_errors():
        return None
    finally:
        del u._hang_sleeve
        m.geom_contype[:], m.geom_conaffinity[:] = old
        script.free_arm(u, False)
    turned, t = np.degrees(d.qpos[h.qadr] - s['q']), s['touch'][:1]
    k = int(np.argmax(abs(turned)))
    return (robot, cond, person, u.gender, u.impairment, round(1000 * (d.geom_xpos[hand] - s['hand'])[2], 1), name_of(m, h.joint_ids[k]), round(turned[k], 2), round(np.degrees(s['target'] - s['q'])[k], 3),
            t[0][0] if t else '', '+'.join(t[0][1:]) if t else '', *(round(x[k], 1) for x in s['torque']), round(np.abs(np.delete(turned, k)).max(), 2),
            round(u.cloth_force_newtons, 2), round(u.robot_force_newtons, 2), round(force('chest', 'left_upperarm'), 1))


def name_of(m, joint):
    return m.joint(joint).name.split('/')[-1]


def script_errors():
    from assistive_mujoco.envs.agents.robot import InitialPoseError
    return InitialPoseError


def table(R):
    for c in dict.fromkeys(r['cond'] for r in R):
        q = [r for r in R if r['cond'] == c]
        up, turn, end = (np.array([float(r[k]) for r in q]) for k in ('hand_up_mm', 'joint_deg', 'chest_arm_end_n'))
        print('%-22s %2d people | hand up mm: middle %.1f, %.1f to %.1f | touching at the start: %s | joint over half a degree: %s, middle %.1f | chest on arm at the end: middle %.0f N' % (
            c, len(q), np.median(up), up.min(), up.max(), dict(Counter(r['between'] for r in q if r['between'])), dict(Counter(r['joint'] for r, t in zip(q, turn) if abs(t) > 0.5)), np.median(turn), np.median(end)), flush=True)


def cost(a):
    from tools.dressing_path.thick import cause
    runs = {}
    for path in a.runs:
        with open(path) as f:
            for r in csv.DictReader(f):
                if r['way'].endswith(a.ends):
                    runs[r['person']] = r
    G = [g for g in csv.DictReader(open(a.gap)) if not g['error'] and g['person'] in runs]
    print('%d people with both' % len(G))
    for b in ('Panda', 'Jaco'):
        for lo, hi in ((-99, 20), (20, 35), (35, 50), (50, 75), (75, 999)):
            q = [runs[g['person']] for g in G if g['robot'] == b and lo <= float(g['pull_mm']) < hi]
            if q:
                c = Counter(cause(r) for r in q)
                early = sum(float(r['robot_n']) > 10 and float(r['at']) <= 5 for r in q)
                print('  %-5s room %3d to %3d mm: %3d people, good %3.0f %% (%d) | the robot\'s own arm %d, in the first half second %d | %s' % (b, max(lo, 0), hi, len(q), 100 * c['good'] / len(q), c['good'], c["robot's own arm"], early, dict(c)))


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('what', choices=('cause', 'without', 'cost'))
    a.add_argument('--people', default='446000-446019')
    a.add_argument('--conds', default='/'.join(CONDS))
    a.add_argument('--gap')
    a.add_argument('--runs', nargs='+')
    a.add_argument('--ends', default='|climb=0.04', help='cost: the way of the runs ends like this')
    a.add_argument('--out')
    a = a.parse_args()
    if a.what == 'cost':
        return cost(a)
    lo, hi = map(int, a.people.split('-'))
    people = [(('Panda', 'Jaco')[p % 2], p) for p in sorted(range(lo, hi + 1), key=lambda p: (p % 2, p))]
    if a.what == 'without':
        for what, kw in (('as it is', {}), ('no contact with the chest', {'off': 'chest'}), ('no contact with the robot', {'off': 'robot'}), ('shoulder opened before (rest=1)', {'rest': True})):
            print(what)
            table([dict(zip(FIELDS, r)) for r in (second(b, '1.6 times thicker', p, **kw) for b, p in people) if r])
        return
    with open(a.out, 'x', newline='') as f:
        w = csv.writer(f)
        w.writerow(FIELDS)
        for c in a.conds.split('/'):
            w.writerows(r for r in (second(b, c, p) for b, p in people) if r)
    table(list(csv.DictReader(open(a.out))))


if __name__ == '__main__':
    main()
