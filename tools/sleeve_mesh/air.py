"""Air for the sleeve (hub card #518). ASSISTIVE_AIR=1: every triangle that moves is held back along its own normal by the still air, half x density x C x area x speed^2, C = 1.2 (a flat plate across the
stream), 1.2 kg/m^3. In MuJoCo a flex moves as in a vacuum, so the sleeve, hung up level at the start, swings under the hand like a pendulum and doesn't stop.
ASSISTIVE_HANG=still: before the robot begins the sleeve comes to rest, 2 s under its whole weight with a brake on its points; today it falls for 1 s under half its weight and is in full swing when the robot begins.
ASSISTIVE_CHAIR=through: the sleeve goes through the wheelchair as if it weren't there; only to see what the armrest does.
ASSISTIVE_HANG=0.3: as today, but the robot begins 0.3 s later, at another moment of the swing.
"""
import os

import mujoco
import numpy as np

NAME, DENSITY, C = 'ASSISTIVE_AIR', 1.2, 1.2


def chosen():
    return float(os.environ.get(NAME) or 0)


def push(m, d, f=0, times=1.0):
    """The air's force on every point of the cloth (N), for its present speed."""
    a, n, e0, en = m.flex_vertadr[f], m.flex_vertnum[f], m.flex_elemdataadr[f], m.flex_elemnum[f]
    T = m.flex_elem[e0:e0 + 3 * en].reshape(-1, 3)
    body = m.flex_vertbodyid[a:a + n]
    dof = m.body_dofadr[body][:, None] + np.arange(3)
    x, v = d.flexvert_xpos[a:a + n], d.qvel[dof]
    N = np.cross(x[T[:, 1]] - x[T[:, 0]], x[T[:, 2]] - x[T[:, 0]])
    twice = np.linalg.norm(N, axis=1)                                     # twice the area
    N = N / np.maximum(twice, 1e-12)[:, None]
    s = np.einsum('ij,ij->i', v[T].mean(axis=1), N)
    F = -times * 0.5 * DENSITY * C * (twice / 2 * np.abs(s) * s)[:, None] * N
    out = np.zeros_like(v)
    for i in range(3):
        np.add.at(out, T[:, i], F / 3)
    return dof, out


def hang_still():
    """The start alone. The brake is off before the robot moves."""
    from assistive_mujoco.envs import dressing
    from assistive_mujoco.envs.agents.sleeve import Sleeve
    how = os.environ.get('ASSISTIVE_HANG', '')
    if how not in ('', '-', 'still'):
        dressing.SETTLE_TIME = 1.0 + float(how)
    if how != 'still' or getattr(Sleeve, 'hangs_still', None):
        return
    dressing.SETTLE_TIME, gravity = 2.0, Sleeve.set_gravity_scale

    def set_gravity_scale(self, scale):
        gravity(self, 1.0)
        m = self.sim.model
        dof = (m.body_dofadr[m.flex_vertbodyid[m.flex_vertadr[0]:m.flex_vertadr[0] + m.flex_vertnum[0]]][:, None] + np.arange(3)).ravel()
        m.dof_damping[dof] = BRAKE * m.body_mass[m.dof_bodyid[dof]] if scale < 1 else 0.0
    Sleeve.set_gravity_scale, Sleeve.hangs_still = set_gravity_scale, True


BRAKE = 8.0                                                                # 1/s, on every point's speed, only while the sleeve comes to rest


def install():
    from assistive_mujoco.core.sim import Simulator
    hang_still()
    if os.environ.get('ASSISTIVE_CHAIR') == 'through' and not getattr(Simulator, 'no_chair', None):
        start = Simulator.__init__

        def without_chair(self, model, *a, **k):
            for g in range(model.ngeom):
                if 'wheelchair' in (mujoco.mj_id2name(model, mujoco.mjtObj.mjOBJ_GEOM, g) or ''):
                    model.geom_contype[g] &= ~4                           # assistive_mujoco/envs/agents/sleeve.py: CLOTH_CONTACT_BIT
            start(self, model, *a, **k)
        Simulator.__init__, Simulator.no_chair = without_chair, True
    if not chosen() or getattr(Simulator, 'air', None):
        return
    step = Simulator.physics_step

    def with_air(self):
        if self.model.nflex:
            dof, F = push(self.model, self.data, times=chosen())
            self.data.qfrc_applied[dof] = F
        step(self)
    Simulator.physics_step, Simulator.air = with_air, True
