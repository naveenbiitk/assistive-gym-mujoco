"""PPO that meets dry and moist skin and straighter arms while it learns (hub card #468)."""
import numpy as np

from tools.compare import rl


def test_the_mix_has_the_shares_it_names_and_is_the_same_again(monkeypatch):
    monkeypatch.setenv('ASSISTIVE_RL_MIXED', '')
    monkeypatch.setenv('ASSISTIVE_ARM', '')
    assert rl.mixed(3, 7) == (0.39, '')
    monkeypatch.setenv('ASSISTIVE_RL_MIXED', '1')
    got = [rl.mixed(i, k) for i in range(14) for k in range(150)]
    assert got == [rl.mixed(i, k) for i in range(14) for k in range(150)]
    f, straighter = np.array([g[0] for g in got]), np.array([g[1] == 'limits=0.5' for g in got])
    assert abs((f == 0.39).mean() - 0.4) < 0.03 and abs((f == rl.MOIST).mean() - 0.4) < 0.03 and f.min() == 0.39 and f.max() == rl.MOIST
    assert abs(straighter.mean() - 0.35) < 0.03 and abs(straighter[f == rl.MOIST].mean() - 0.35) < 0.05


def test_the_scene_has_the_skin_and_the_arm_that_were_drawn(monkeypatch):
    from assistive_mujoco.envs.agents.sleeve import Sleeve
    monkeypatch.setenv('ASSISTIVE_FRICTION', 'true')
    monkeypatch.setattr(Sleeve, 'FRICTION', Sleeve.FRICTION)
    monkeypatch.setenv('ASSISTIVE_RL_MIXED', '1')
    monkeypatch.setenv('ASSISTIVE_ARM', '')
    bends, first = {}, {}
    for k in range(40):                                                 # one block of each skin and arm
        first.setdefault(rl.mixed(1, k), k)
    for arm in ('', 'limits=0.5'):
        k = first[(rl.MOIST, arm)]
        env = rl.SleeveOn(1, n=12 * k)
        env.reset()
        d, u = env.u.sim.data, env.u
        s, e, w = (d.xpos[i] for i in (u.shoulder_id, u.elbow_id, u.wrist_id))
        assert env.friction == rl.MOIST == u.sim.model.flex_friction[u.sleeve.flex_id, 0] and env.cond[2] == arm
        bends[arm] = np.degrees(np.arccos((s - e) @ (w - e) / np.linalg.norm(s - e) / np.linalg.norm(w - e)))
        env.step(np.zeros(3))
    env.forget()
    assert bends['limits=0.5'] > 100 > 95 > bends['']
