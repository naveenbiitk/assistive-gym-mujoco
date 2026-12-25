"""PPO for sleeve on with larger errors and stiffer arms in training (card 449)."""
import numpy as np

from tools.compare import rl


def test_the_draws(monkeypatch):
    monkeypatch.delenv('ASSISTIVE_RL_WIDE', raising=False)
    assert rl.wide(470000) is None
    monkeypatch.setenv('ASSISTIVE_RL_WIDE', '1')
    D = [rl.wide(p) for p in range(470000, 472000)]
    off = np.array([d[0] for d in D])
    stiff = [float(d[1][7:]) for d in D if d[1]]
    assert D[5] == rl.wide(470005) and 0 <= off.min() and off.max() <= 0.06 and abs(off.mean() - 0.03) < 0.002
    assert 0.2 < len(stiff) / len(D) < 0.3 and 0.5 <= min(stiff) and max(stiff) <= 1


def test_a_run_has_its_error_and_its_arm(monkeypatch):
    monkeypatch.setenv('ASSISTIVE_FRICTION', 'true')
    monkeypatch.setenv('ASSISTIVE_RL_WIDE', '1')
    monkeypatch.setenv('ASSISTIVE_RL_SLOW', '0.03')
    monkeypatch.setenv('ASSISTIVE_ARM', '')
    p = next(p for p in range(470000, 470100) if rl.wide(p)[1])
    e = rl.SleeveOn(0, first=p)
    seen, _ = e.reset()
    assert np.isclose(np.linalg.norm(e.hand.t.wrong), rl.wide(p)[0]) and np.allclose(e.u.told_wrong, e.hand.t.wrong)
    assert e.u.impairment == 'limits' and len(seen) == 62
    assert np.isfinite(e.step(np.zeros(3))[0]).all()
