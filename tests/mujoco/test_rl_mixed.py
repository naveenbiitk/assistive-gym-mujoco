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


def test_the_memory_holds_the_five_moments_before_and_starts_empty(monkeypatch, tmp_path):
    from assistive_mujoco.envs.agents.sleeve import Sleeve
    monkeypatch.setenv('ASSISTIVE_FRICTION', 'true')
    monkeypatch.setattr(Sleeve, 'FRICTION', Sleeve.FRICTION)
    monkeypatch.setenv('ASSISTIVE_RL_MIXED', '1')
    monkeypatch.setenv('ASSISTIVE_ARM', '')
    monkeypatch.setenv('ASSISTIVE_RL_MEMORY', '')
    assert rl.see() == 62
    monkeypatch.setenv('ASSISTIVE_RL_MEMORY', '1')
    assert rl.see() == 137
    now = lambda x: np.concatenate([x[9:18], x[48:51], x[52:55]])                                       # noqa: E731  the same 15 numbers among those of this moment
    env, rng = rl.SleeveOn(1), np.random.default_rng(0)
    w = dict(mean=np.zeros(137), std=np.ones(137), w0=rng.normal(size=(8, 137)), b0=np.zeros(8), w1=np.eye(8), b1=np.zeros(8), w2=rng.normal(size=(3, 8)), b2=np.zeros(3))
    np.savez(tmp_path / 'net.npz', **w)
    for person in range(2):
        seen = [env.reset()[0]]
        assert env.observation_space.shape == seen[0].shape == (137,)
        assert (seen[0][62:].reshape(5, 15) == now(seen[0])).all()                                      # nothing is left of the person before
        used = rl.Policy(str(tmp_path / 'net.npz'), env.u, env.first + 1000 * env.number + env.n - 1, env.way, env.robot)      # in use the network sees the same as while it learned
        for k in range(8):
            assert np.allclose(used.senses.see(), seen[-1], atol=1e-6)
            act = rng.uniform(-1, 1, 3)
            x, _, over, out, _ = env.step(act)
            used.senses.act, used.senses.force = env.senses.act, env.senses.force
            seen.append(x)
            assert not (over or out)
        for k in range(1, 9):
            assert (seen[k][62:].reshape(5, 15) == [now(seen[max(k - 1 - j, 0)]) for j in range(5)]).all()
        assert np.abs(np.diff([now(x) for x in seen], axis=0)).max(axis=0)[:12].min() > 0                  # these numbers do change
    env.forget()
