"""Card #189 item 4: ScratchItchJaco with one contact change, registered as its own env ids.

Card #189's M1 and M2 found the port and the original code agree in free space and part at the first contact, where
the port makes about twice the force on the person for the same motions. Card #81 records why the port cannot match
Bullet there: Bullet catches a contact before the bodies touch (speculative contact), MuJoCo only once they overlap,
so at a 0.02 s physics step the tool goes up to v x 0.02 s into the person before the contact acts. Two ways to cut
that overlap, each its own env id (config key ``env_module: card189_variants``):

* ``Card189/ScratchItchJaco-margin<mm>-v0``: the tool's geoms get a contact margin of <mm> mm, so the contact with
  the person acts from that distance, before the surfaces touch (MuJoCo's nearest thing to a speculative contact).
* ``Card189/ScratchItchJaco-dt<ms>-v0``: physics step of <ms> ms with the substeps scaled so a control step stays
  0.1 s, so the overlap before the contact acts is smaller.

Nothing else changes: same reward, observations, reset, servos (their gains are per time step) and horizon.
"""
import gymnasium as gym
from gymnasium.envs.registration import register, registry

import assistive_mujoco  # noqa: F401  (registers the base env)
from assistive_mujoco.envs.scratch_itch_envs import ScratchItchJacoEnv

CONTROL_STEP = 0.1
MARGINS_MM = (1, 2, 3, 5)
STEPS_MS = (10, 5)


class ScratchItchJacoMargin(ScratchItchJacoEnv):
    """The tool's geoms (``self.tool_geoms``) get ``tool_margin`` m of contact margin, set after every reset (the
    model of each simulator, cached per human, is compiled without it)."""

    def __init__(self, tool_margin=0.0, **kwargs):
        super().__init__(**kwargs)
        self.tool_margin = float(tool_margin)

    def reset(self, *, seed=None, options=None):
        obs, info = super().reset(seed=seed, options=options)
        m = self.sim.model
        changed = False
        for g in self.tool_geoms:
            if m.geom_margin[g] != self.tool_margin:
                m.geom_margin[g] = self.tool_margin
                m.geom_gap[g] = 0.0
                changed = True
        if changed:
            self.sim.forward()
            obs = self._get_obs()
        return obs, info


def _register():
    spec = gym.spec('assistive_mujoco/ScratchItchJaco-v0')
    for mm in MARGINS_MM:
        env_id = 'Card189/ScratchItchJaco-margin%d-v0' % mm
        if env_id not in registry:
            register(id=env_id, entry_point=ScratchItchJacoMargin, max_episode_steps=spec.max_episode_steps,
                     kwargs={'tool_margin': mm / 1000.0})
    for ms in STEPS_MS:
        env_id = 'Card189/ScratchItchJaco-dt%d-v0' % ms
        if env_id not in registry:
            dt = ms / 1000.0
            register(id=env_id, entry_point=spec.entry_point, max_episode_steps=spec.max_episode_steps,
                     kwargs={'time_step': dt, 'n_substeps': int(round(CONTROL_STEP / dt))})


_register()
