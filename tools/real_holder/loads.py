"""What the holder asks of a robot (hub card #420): the pull of the cloth and the press of the person on it, as force and torque at the finger tips; how far and how fast the last joint turns.

    python -m tools.real_holder.loads 'wrist,front=75' 446000-446009
"""
import os
import sys

import mujoco
import numpy as np


def load(u):
    """Force (N) and torque (N m, about the finger tips, in the holder's axes) on the holder."""
    m, d, s = u.sim.model, u.sim.data, u.sleeve
    p, R = s.holder.pose()
    F, T = np.zeros(3), np.zeros(3)
    eq = {mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_EQUALITY, s.n('hold%d' % k)): q for k, q in zip(s.held, s.holder.points)}
    rows = np.flatnonzero(d.efc_type[:d.nefc] == mujoco.mjtConstraint.mjCNSTR_EQUALITY)
    for e, q in eq.items():
        f = -d.efc_force[rows[d.efc_id[rows] == e]][:3]                  # the row pushes the cloth's point; the holder gets the opposite
        if len(f) == 3:
            F, T = F + f, T + np.cross(R @ q, f)
    own, f6 = set(s.holder.geoms), np.zeros(6)
    for i in range(d.ncon):
        c = d.contact[i]
        if int(c.geom1) in own or int(c.geom2) in own:
            mujoco.mj_contactForce(m, d, i, f6)
            f = c.frame.reshape(3, 3).T @ f6[:3] * (1 if int(c.geom2) in own else -1)
            F, T = F + f, T + np.cross(c.pos - p, f)
    return F, R.T @ T


def main():
    from tools.real_holder import run
    name, (a, b) = sys.argv[1], sys.argv[2].split('-')
    os.environ.update(ASSISTIVE_FRICTION='true', ASSISTIVE_SLEEVE=run.sleeve_of(name))
    print('person robot good | most force N | most torque N m: about the stem, all | last joint: turned deg, fastest deg/s | hand m/s')
    for p in range(int(a), int(b) + 1):
        F, T, q, x = [], [], [], []

        def watch(u, t):
            f, tau = load(u)
            F.append(np.linalg.norm(f)), T.append((abs(tau[0]), np.linalg.norm(tau))), q.append(u.sim.data.qpos[u.robot_qadr[-1]]), x.append(u.sim.data.site_xpos[u.ee_site].copy())
        r = run.episode(name, p, '', watch)
        print(p, r['robot'], r['good'], '| %.1f | %.2f %.2f | %.0f %.0f | %.2f' % (max(F), *np.max(T, axis=0), np.degrees(np.ptp(q)), np.degrees(np.abs(np.diff(q)).max() / 0.1), np.linalg.norm(np.diff(x, axis=0), axis=1).max() / 0.1), flush=True)


if __name__ == '__main__':
    main()
