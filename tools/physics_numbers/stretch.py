"""How much our cloth stretches: a strip 20 cm wide and 80 cm long hangs from its upper edge without gravity, its lower edge is pulled.   python tools/physics_numbers/stretch.py"""
import mujoco
import numpy as np

CLOTHS = {'sleeve': (0.05, 0.146, '0.98 0.99', 0.01), 'bib': (0.05, 0.42, '0.9 0.95', 0.005), 'blanket': (0.1, 0.32, '0.9 0.95', 0.01), 'towel': (0.1, 0.45, '0.9 0.95', 0.01)}      # mesh m, kg/m2, limits of the edges, time step


def strain(mesh, density, limits, step, load, stiff=1.0, heavy=1.0, width=0.2, length=0.8):
    d = np.array(list(map(float, limits.split())))
    d = d / (d + (1 - d) / stiff)
    nx, ny = round(width / mesh) + 1, round(length / mesh) + 1
    m = mujoco.MjModel.from_xml_string('''<mujoco><option timestep="%g" gravity="0 0 0" cone="elliptic" impratio="100" integrator="implicitfast"/><worldbody>
      <flexcomp name="s" type="grid" dim="2" count="%d %d 1" spacing="%g %g 0.1" radius="0.004" mass="%g"><edge equality="true" damping="0.02" solref="0.02 1" solimp="%g %g 0.001 0.5 2"/>
      <contact selfcollide="none" contype="0" conaffinity="0"/><pin gridrange="0 0 %d 0"/></flexcomp></worldbody></mujoco>''' % (step, nx, ny, mesh, mesh, heavy * density * width * length, *d, nx - 1))
    x = mujoco.MjData(m)
    mujoco.mj_forward(m, x)
    y = lambda: x.flexvert_xpos.reshape(nx, ny, 3)[:, -1, 1].mean()                                     # noqa: E731
    first, low = y(), [int(m.flex_vertbodyid[i * ny + ny - 1]) for i in range(nx)]
    for k in range(round(4 / step)):
        for b in low:
            x.xfrc_applied[b, 1] = load / nx * min(1, k * step)
            x.xfrc_applied[b, :3] -= 0.02 * x.cvel[b, 3:]
        mujoco.mj_step(m, x)
    return 100 * (y() - first) / length


if __name__ == '__main__':
    print('stretch in % at', '2 N, 5 N on 20 cm; 5 N twice as stiff; 5 N double weight')
    for name, c in CLOTHS.items():
        print('%-8s' % name, *('%.2f' % v for v in (strain(*c, 2), strain(*c, 5), strain(*c, 5, stiff=2), strain(*c, 5, heavy=2))))
