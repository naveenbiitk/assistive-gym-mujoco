"""Human drive arrays are instance state; mock the owner, not the property alias."""
from unittest.mock import patch

import gymnasium as gym
import numpy as np
import pytest

import assistive_mujoco  # noqa: F401


@pytest.mark.parametrize(('alias', 'field'), [
    ('human_actuators', 'actuators'),
    ('human_target_angles', 'target_angles'),
    ('tremors', 'tremors'),
])
def test_temporary_human_drive_override(alias, field):
    env = gym.make('assistive_mujoco/ScratchItchJaco-v0')
    try:
        env.reset(seed=0)
        e = env.unwrapped
        e.impairment = 'tremor'
        human = e.human
        original = getattr(human, field)
        alternate = original[::-1].copy() if field == 'actuators' else original + .05
        action = np.zeros(env.action_space.shape)
        with patch.object(human, field, alternate):
            env.step(action)
            assert getattr(e, alias) is alternate
            sign = 1 if e.iteration % 2 == 0 else -1
            np.testing.assert_allclose(e.sim.data.ctrl[human.actuators],
                                       human.target_angles + sign * human.tremors)
        assert getattr(e, alias) is original
        env.step(action)
        sign = 1 if e.iteration % 2 == 0 else -1
        np.testing.assert_allclose(e.sim.data.ctrl[human.actuators],
                                   human.target_angles + sign * human.tremors)
    finally:
        env.close()
