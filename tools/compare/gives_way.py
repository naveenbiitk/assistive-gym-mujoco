"""An arm that gives way when the cloth pulls at it (card 451).

In the dressing scene the person's arm is held by motors so firm that 13 N at the wrist move it by 0.00 cm. Here the shoulder and the elbow are springs with damping instead,
as strong as measured in people; the arm rests where it rests in the usual scene, its weight is held up, and nothing else in the scene changes.

    python -m tools.compare.run --task "sleeve on" --step 0.005 --more arm=gives=held --methods "way;script" --people 446000-446099 --out rows.csv
    python -m tools.compare.gives_way                                                                                   # how far the wrist goes under 5 and 10 N

Where the numbers come from (Nm/rad at the shoulder, Nm/rad at the elbow):
- relaxed 10, 1.1. Shoulder: 10.3 on average at 90 degrees of flexion, muscles under 1.4 % of their strength, 40 healthy adults (Hwang et al. 2023, doi 10.36227/techrxiv.24585783, table I).
  Elbow: 0.40 to 1.8, 19 people, arm wholly relaxed (Wiegner and Watts 1986, J Neurol Neurosurg Psychiatry, abstract); 1.1 is the middle.
- held 40, 20. The hand of people who hold their arm against 10 N, shoulder raised 70 degrees, elbow bent 90 degrees, gives 1 cm for about 2.6 N across its firm direction (165 to 455 N/m,
  8 people, small shakes; Krutky et al. 2013, PMC3569138, table 1). 40 and 20 give about the same at the hand of this scene. Elbow stiffness of 0 to 40 at no elbow torque: Franklin and Milner 2003.
- weak 20, 5: between the two, not measured.
Damping: a tenth of the spring's number (Nms/rad), as 3.0 at 30.9 (Chang et al., shoulder at rest, par.nsf.gov 10583643).
The weight of the arm is held up in all three; a limp arm that falls is another task (cards 405, 442).
"""
import os

import mujoco
import numpy as np

KINDS = {'relaxed': (10.0, 1.1), 'weak': (20.0, 5.0), 'held': (40.0, 20.0)}
_CHANGED = []                                                           # (model, what it had before)
_LED = []                                                               # the scenes whose person moves the arm by themself while it gives way


def restore():
    """The scenes are used again for other people: every arm starts as the usual one."""
    while _CHANGED:
        m, j, dof, had = _CHANGED.pop()
        m.jnt_stiffness[j], m.dof_damping[dof], m.qpos_spring[m.jnt_qposadr[j]] = had
    while _LED:
        _LED.pop().__dict__.pop('update_human_targets', None)


def let(u, kind):
    """From now on the arm of the person in this scene gives way. Call it after the scene has started."""
    m, d, h = u.sim.model, u.sim.data, u.human
    shoulder, elbow = KINDS[kind]
    j = np.asarray(h.joint_ids)
    names = [m.joint(int(k)).name.split('/')[-1] for k in j]
    use = np.array(['shoulder' in n or 'elbow' in n for n in names])    # the shoulder blade, the turn of the forearm and the wrist stay as they are
    j, dof = j[use], m.jnt_dofadr[j[use]]
    k = np.array([elbow if 'elbow' in n else shoulder for n, y in zip(names, use) if y])
    _CHANGED.append((m, j, dof, (m.jnt_stiffness[j].copy(), m.dof_damping[dof].copy(), m.qpos_spring[m.jnt_qposadr[j]].copy())))
    mujoco.mj_forward(m, d)
    weight = d.qfrc_bias[dof] - d.qfrc_gravcomp[dof]                    # what holds the arm where it is
    m.jnt_stiffness[j], m.dof_damping[dof] = k, k / 10
    m.qpos_spring[m.jnt_qposadr[j]] = d.qpos[m.jnt_qposadr[j]] + weight / k
    rate, force = u.human_servo_settings(u.human_draws['strength'])
    ids = np.asarray(u.human_actuators)
    u.set_servo_gains(ids, rate, np.where(use, 0.0, force))
    d.qvel[dof] = 0.0
    at, ctrl, rest, spare = m.jnt_qposadr[j], ids[use], d.qpos[m.jnt_qposadr[j]].copy(), mujoco.MjData(m)
    first, usual = np.asarray(h.target_angles)[use].copy(), u.update_human_targets

    def led():
        """A person who moves the arm by themself (the elbow that bends mid-pull) moves the place where the springs rest; what holds the weight there is worked out again."""
        usual()
        moved = d.ctrl[ctrl] - first
        if np.abs(moved).max() < 1e-9:
            return
        spare.qpos[:] = d.qpos
        spare.qpos[at] = rest + moved
        mujoco.mj_forward(m, spare)
        m.qpos_spring[at] = rest + moved + (spare.qfrc_bias[dof] - spare.qfrc_gravcomp[dof]) / k
    u.update_human_targets = led
    _LED.append(u)


def push(u, newtons, seconds=2.0):
    """How far (cm) the wrist goes when this force pulls at it, along the forearm to the elbow, across it, and down."""
    m, d, w = u.sim.model, u.sim.data, u.wrist_id
    keep, out = (d.qpos.copy(), d.qvel.copy()), []
    along = d.xpos[u.elbow_id] - d.xpos[w]
    along /= np.linalg.norm(along)
    across = np.cross(along, [0, 0, 1.0])
    for way in (along, across / np.linalg.norm(across), np.array([0, 0, -1.0])):
        d.qpos[:], d.qvel[:] = keep
        mujoco.mj_forward(m, d)
        at = d.xpos[w].copy()
        d.xfrc_applied[w, :3] = newtons * way
        for _ in range(int(seconds / u.control_dt)):
            u.sim.step()
        out.append(100 * float(np.linalg.norm(d.xpos[w] - at)))
        d.xfrc_applied[w] = 0
    d.qpos[:], d.qvel[:] = keep
    mujoco.mj_forward(m, d)
    return out


def main():
    from tools.compare import sizes, sleeve
    os.environ['ASSISTIVE_ARM'] = 'healthy=1'
    sizes.finer('0.005')
    for kind in ('', 'held', 'weak', 'relaxed'):
        os.environ['ASSISTIVE_GIVES'] = kind
        for person in (446000, 446031):
            env, _, _ = sleeve.start('Jaco', 'posture-', person)
            u = env.unwrapped
            print('%-8s person %d: left alone %.2f cm; 5 N along, across, down %s; 10 N %s cm' % (kind or 'usual', person, push(u, 0)[0], *(' '.join('%.1f' % x for x in push(u, n)) for n in (5, 10))), flush=True)


if __name__ == '__main__':
    main()
