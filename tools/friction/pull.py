"""The friction our sleeve cloth really has: a flat piece (same points, weight, thickness and contact numbers as envs/agents/sleeve.py, friction 0.39) is held at
its front edge while a table slides away under it at a steady speed. Friction = level contact force / upright contact force, middle of the second half.
``press``: the load on it, times its own weight."""
import mujoco, numpy as np
H, N, RHO, MU = 0.055, 5, 0.16 / 1.099, 0.39
def pull(setting, speed, press, dt=0.01, mu=MU):
    side = H * (N - 1); mass = RHO * side ** 2
    x = '''<mujoco><option timestep="%g" gravity="0 0 -9.81"/><worldbody><body name="table" pos="0 0 -.1" gravcomp="1"><joint name="slide" type="slide" axis="1 0 0"/><geom name="table" type="box" size="3 1 .1" mass="1e5" friction=".25"/></body>
<flexcomp name="c" type="grid" dim="2" count="%d %d 1" spacing="%g %g 1" pos="0 0 .006" radius=".005" mass="%g"><edge equality="true" solref=".02 1" solimp=".98 .99 .001 .5 2"/>
<contact selfcollide="none" condim="3" priority="1" friction="%g .005 .0001" solref=".02 1"/></flexcomp></worldbody></mujoco>''' % (dt, N, N, H, H, mass, mu)
    s = mujoco.MjSpec.from_string(x); m = s.compile(); d = mujoco.MjData(m); mujoco.mj_forward(m, d)
    v0 = d.flexvert_xpos.copy(); front = np.flatnonzero(v0[:, 0] > v0[:, 0].max() - 1e-6)
    s = mujoco.MjSpec.from_string(x); names = [m.body(b).name for b in m.flex_vertbodyid]
    for i in front:
        e = s.add_equality(name='hold%d' % i, type=mujoco.mjtEq.mjEQ_CONNECT, objtype=mujoco.mjtObj.mjOBJ_BODY, name1=names[i], name2='world'); e.solref, e.solimp = [.02, 1], [.98, .99, .001, .5, 2]
    m = s.compile(); d = mujoco.MjData(m); body = m.flex_vertbodyid; each = mass / N ** 2
    for q in filter(None, setting.split(',')):
        n, v = q.split('='); setattr(m.opt, dict(noslip='noslip_iterations', cone='cone', impratio='impratio')[n], float(v) if n == 'impratio' else int(v))
    j = m.joint('slide').dofadr[0]; got, f = [], np.zeros(6)
    d.xfrc_applied[body, 2] = -(press - 1) * each * 9.81
    for k in range(int(3.0 / dt)):
        d.qvel[j] = -speed
        mujoco.mj_step(m, d)
        t = n = 0.0
        for c in range(d.ncon):
            mujoco.mj_contactForce(m, d, c, f); w = d.contact[c].frame.reshape(3, 3).T @ f[:3]; t += w[0]; n += w[2]
        if d.time > 1.5 and abs(n) > 1e-9: got.append((abs(t / n), abs(n)))
    return np.median([g[0] for g in got]), np.median([g[1] for g in got]) / (press * mass * 9.81), 1000 * abs(d.flexvert_xpos[:, 0] - v0[:, 0]).max()
if __name__ == '__main__':
    import sys
    if sys.argv[1:] == ['dt']:
        for dt in (0.01, 0.005, 0.0025):
            for q in ('', 'cone=1,impratio=100'):
                print('time step %g s, load 25 x, %-20s' % (dt, q or 'as before'), '  '.join('%g m/s: %.2f' % (v, pull(q, v, 25, dt)[0]) for v in (0.01, 0.03, 0.10, 0.20)), flush=True)
        raise SystemExit
    print('friction asked: %.2f. In brackets: upright force as a share of the load; how far the cloth was dragged along, mm' % MU)
    for press in (1, 10, 25, 100):
        for s in ('', 'noslip=10', 'cone=1', 'cone=1,impratio=10', 'cone=1,impratio=100'):
            print('load %3d x its weight  %-20s' % (press, s or 'as before'), '  '.join('%g m/s: %.2f (%.2f, %.0f)' % (v, *pull(s, v, press)) for v in (0.01, 0.03, 0.10, 0.20)), flush=True)
