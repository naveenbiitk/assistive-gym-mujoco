"""How much pull tips the robot, and which surface holds the cloth back (MATTRESS_RESULTS.md).

    python -m tools.blanket_cover.pull_check tip                               # one robot, pulled at the hand by a known, growing force
    python -m tools.blanket_cover.pull_check tip --published                   # the same with the published Stretch's weight and balance point
    python -m tools.blanket_cover.pull_check hold blanket '<way>' 3100,3104    # tray, mattress and body, at the moment of the largest pull before a robot tips
    python -m tools.blanket_cover.pull_check hold towel ours '4004:chest'
    python -m tools.blanket_cover.pull_check run <arguments of tools.blanket_cover.run>    # the task itself, with the published robot

True friction: run it through ``tools/friction/friction.py cone=1,impratio=100 tools.blanket_cover.pull_check ...``.
Published: 23 kg, balance point 8 cm behind the drive axle and midway between the wheels (Kemp et al., The Design of Stretch, arXiv 2109.10892, section III-D).
"""
import os
import sys

import mujoco
import numpy as np

from assistive_mujoco.envs.agents.stretch import ARM_SEGMENTS, Stretch
from tools.blanket_cover import run as blanket
from tools.blanket_cover import scene

BLANKET = 'real|width=1.3|inset=0.2|wrong=0.04' if 'wide' not in blanket.WAYS else 'wide|wrong=0.04|sees=0.01'
GROUPS = (('arms', ('upperarm', 'forearm', 'hand', 'pecs')), ('legs', ('thigh', 'shin', 'foot')), ('trunk', ('chest', 'waist', 'hips')), ('head', ('head', 'neck')))
finalize, one_run = Stretch.finalize, blanket.episode


def published(self, m):
    """23 kg in all: wheels 1 kg each, the links as they are, the base the rest, placed so that the raised robot balances where the published one does."""
    finalize(self, m)
    ids = [b for b in range(m.nbody) if m.body(b).name.startswith(self.prefix) and m.body_mass[b] > 0]
    base = m.body(self.n('base_link')).id

    def weigh(b, kg):
        m.body_inertia[b] *= kg / m.body_mass[b]
        m.body_mass[b] = kg
    for k in self.wheel_bodies:
        weigh(m.body(self.n(k)).id, 1.0)
    weigh(base, 23.0 - sum(m.body_mass[b] for b in ids if b != base))
    d = mujoco.MjData(m)
    for j, v in ((self.lift_joint, 1.075), *((a, 0.05) for a in ARM_SEGMENTS)):
        d.qpos[m.jnt_qposadr[m.joint(self.n(j)).id]] = v
    mujoco.mj_kinematics(m, d)
    mujoco.mj_comPos(m, d)
    rest = sum(m.body_mass[b] * (d.xmat[base].reshape(3, 3).T @ (d.xipos[b] - d.xpos[base])) for b in ids if b != base)
    m.body_ipos[base][:2] = ((23.0 * np.array([-0.003 - 0.08, 0.0, 0.0]) - rest) / m.body_mass[base])[:2]      # the axle is at x = -0.003
    mujoco.mj_setConst(m, mujoco.MjData(m))


if os.environ.get('STRETCH') == 'published':
    Stretch.finalize = published


def episode(job):
    """Stands in for the task's own function, so that every worker process loads this file and with it the published robot."""
    return one_run(job)


def lean(cover, robot):
    """Degrees forward (nose down) and to the left side up."""
    M = cover.sim.data.xmat[cover.sim.model.body(robot.n('base_link')).id].reshape(3, 3)
    return np.degrees(np.arctan2(-M[2, 0], M[2, 2])), np.degrees(np.arctan2(M[2, 1], M[2, 2]))


def tip():
    c = scene.Cover(3100, scene.Way(**blanket.way_of(BLANKET)))
    m, d, b = c.sim.model, c.sim.data, c.bases[0]
    r, base, hand = b.robot, m.body(b.robot.n('base_link')).id, m.body(b.robot.n(b.robot.end_effector_body)).id
    d.eq_active[c.grips] = False
    start, home = (d.qpos.copy(), d.qvel.copy()), b.tip()
    ids = [i for i in range(m.nbody) if m.body(i).name.startswith('robot/')]
    com = (m.body_mass[ids, None] * d.xipos[ids]).sum(axis=0) / m.body_mass[ids].sum()
    print('weight %.1f kg, balance point %.3f m behind the drive axle' % (m.body_mass[ids].sum(), -0.003 - (d.xmat[base].reshape(3, 3).T @ (com - d.xpos[base]))[0]))
    for z in (1.10, 0.95):
        for name, way in dict(forward=(1, 0, 0), backward=(-1, 0, 0), arm_side=(0, -1, 0), away=(0, 1, 0)).items():
            d.qpos[:], d.qvel[:], d.xfrc_applied[:], d.time = *start, 0.0, 0.0
            c.sim.forward()
            goal = np.array([home[0], home[1], z])
            for _ in range(40):
                b.command(goal, 0.0)
                c.sim.step()
            axes, force = d.xmat[base].reshape(3, 3).copy(), 0.0
            while force < 70 and max(map(abs, lean(c, r))) < 5:
                force += 0.1                                             # 1 N per second
                d.xfrc_applied[hand, :3] = force * axes @ np.array(way, float)
                b.command(goal, 0.0)
                c.sim.step()
            print('hand at %.2f m, pulled %-8s: %s, hand moved %.2f m' % (z, name, 'tips at %.1f N' % force if force < 70 else 'does not tip up to 70 N', np.linalg.norm(b.tip()[:2] - goal[:2])), flush=True)


def surfaces(c):
    """The force along the bed with which each surface holds the cloth back, N."""
    m, d, out, f = c.sim.model, c.sim.data, dict.fromkeys(('tray', 'mattress', 'legs', 'trunk', 'arms', 'head'), 0.0), np.zeros(6)
    for i in range(d.ncon):
        k = d.contact[i]
        if max(k.flex) < 0 or k.efc_address < 0:
            continue
        g = int(max(k.geom))
        body = m.body(int(m.geom_bodyid[g])).name
        name = 'tray' if m.geom(g).name == 'tray' else 'mattress' if body.startswith('furniture') else next(a for a, p in GROUPS if any(body.endswith(q) for q in p))
        mujoco.mj_contactForce(m, d, i, f)
        out[name] -= (1 if k.flex[1] >= 0 else -1) * float((k.frame.reshape(3, 3).T @ f[:3])[1])
    return out


def hold(task, way, people):
    print('person,target,step,hand_y,pull_1,pull_2,tray,mattress,legs,trunk,arms,head,tipped')
    for one in people.split(','):
        p, target = (one.split(':') + [''])[:2]
        best, tilt, n = [0.0, None], [0.0], [0]

        def watch(c, phase):
            n[0] += 1
            tilt[0] = max(tilt[0], *(abs(lean(c, r)[0]) for r in c.robots))
            if phase not in ('carry', 'back') or tilt[0] > 3:
                return
            d = c.sim.data
            pull = [-float(d.efc_force[:d.ne][(d.efc_type[:d.ne] == 0) & (d.efc_id[:d.ne] == e)][1]) for e in c.grips]
            if sum(pull) > best[0]:
                best[:] = sum(pull), (n[0], np.mean([b.tip()[1] for b in c.bases]), *pull, *surfaces(c).values())
        if task == 'towel':
            from tools.towel.run import episode
            episode((int(p), target, way), watch)
        else:
            blanket.episode((int(p), way), watch)
        print('%s,%s,%d,%.2f,%.1f,%.1f,%.1f,%.1f,%.1f,%.1f,%.1f,%.1f,%d' % (p, target, *best[1], tilt[0] > 10), flush=True)


def main():
    what, *rest = sys.argv[1:]
    if '--published' in rest or what == 'run':
        os.environ['STRETCH'], Stretch.finalize = 'published', published
    if what == 'tip':
        tip()
    elif what == 'hold':
        hold(*rest[:3])
    else:
        sys.argv[1:], blanket.episode = rest, episode
        blanket.main()


if __name__ == '__main__':
    main()
