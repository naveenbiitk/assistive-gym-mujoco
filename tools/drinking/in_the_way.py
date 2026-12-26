"""Which piece of the cup's wall is in the way of the face? (practice people, geometry only, no physics)

For every person the cup is laid on the lower lip and tilted from 75 degrees to where the water runs out. Every
piece of the wall that would have to be inside the head on the way is counted.
"""
import argparse
import numpy as np
import mujoco
from scipy.spatial import ConvexHull
from tools.drinking.ideal import IdealHandEnv
from tools.drinking.way import cup_axes, face, flat
from tools.drinking.cups import RIM_HEIGHT


def head_planes(env):
    m, out = env.sim.model, []
    for g in env.human_geoms:
        if m.geom_bodyid[g] == env.head_id and m.geom_type[g] == mujoco.mjtGeom.mjGEOM_MESH:
            i = m.geom_dataid[g]
            v = m.mesh_vert[m.mesh_vertadr[i]:m.mesh_vertadr[i] + m.mesh_vertnum[i]]
            R = np.zeros(9); mujoco.mju_quat2Mat(R, m.geom_quat[g])
            out.append(ConvexHull(v @ R.reshape(3, 3).T + m.geom_pos[g]).equations)
    return out


ANGLE = np.radians(np.arange(-180, 180, 10))       # round the cup: 0 is the pouring lip, 180 the nose's side
HEIGHT = np.arange(0.005, 0.126, 0.01)


def wall(shape):
    a, y = np.meshgrid(ANGLE, HEIGHT, indexing='ij')
    r = np.interp(y, [0, 0.02, 0.06, 0.11, 0.125], [0.034, 0.036, 0.040, 0.045, 0.047])
    return a, y, r


def blocked(env, out, low, end):
    a, y, r = wall(None)
    mouth, normal, up = face(env)
    heading = -flat(normal)
    lip = mouth + out * normal - low * up
    R = env.sim.data.xmat[env.head_id].reshape(3, 3); p = env.sim.data.xpos[env.head_id]
    planes, hit = head_planes(env), np.zeros(a.shape, bool)
    for tilt in np.radians(np.arange(75, end + 1, 5)):
        axis, lipward = cup_axes(heading, tilt)
        side = np.cross(axis, lipward)
        base = lip - 0.047 * lipward - 0.1255 * axis
        x = base + y[..., None] * axis + r[..., None] * (np.cos(a)[..., None] * lipward + np.sin(a)[..., None] * side)
        local = (x - p) @ R
        for e in planes:
            hit |= (local @ e[:, :3].T + e[:, 3] < -0.002).all(-1)
    return hit


if __name__ == '__main__':
    q = argparse.ArgumentParser()
    q.add_argument('--n', type=int, default=60); q.add_argument('--first', type=int, default=600000)
    q.add_argument('--end', type=float, default=105); q.add_argument('--out', default=0.0, type=float); q.add_argument('--low', default=0.01, type=float)
    a = q.parse_args()
    env = IdealHandEnv(); maps = []; nod = []
    for s in range(a.first, a.first + a.n):
        env.reset(seed=s); maps.append(blocked(env, a.out, a.low, a.end)); nod.append(np.degrees(np.arcsin(-face(env)[1][2])))
    maps, nod = np.array(maps), np.array(nod)
    print('looking down by (deg): people, blocked anywhere')
    for lo, hi in [(-40, -10), (-10, 10), (10, 20), (20, 40)]:
        k = (nod >= lo) & (nod < hi); print(lo, hi, k.sum(), maps[k].any((1, 2)).sum())
    print('share of people (%) blocked, rows: degrees round the cup from the nose side; columns: cm below the rim')
    print('      ' + ' '.join('%4.1f' % (100 * (RIM_HEIGHT - h)) for h in HEIGHT[::-1]))
    for off in range(0, 181, 10):
        i = [np.argmin(abs(np.degrees(ANGLE) - v)) for v in {(180 - off + 180) % 360 - 180, (off - 180 + 180) % 360 - 180}]
        print('%4d  ' % off + ' '.join('%4.0f' % v for v in 100 * maps[:, i].any(1).mean(0)[::-1]))
