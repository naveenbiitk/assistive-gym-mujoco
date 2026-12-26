"""Sleeve off through the network's hand (hub card #455): the script gets the sleeve off, what is written down has the network's shape, and everything it took over is given back."""
import numpy as np

from tools.compare import copying_off, rl_off
from tools.compare.others import OFF
from tools.sleeve_off import run as off


def test_the_script_takes_the_sleeve_off_through_the_networks_hand():
    env, toward, S, A = rl_off.SleeveOff(1), off.toward, [], []
    env.make(570001)
    u, most = env.u, [0.0]
    u.told_wrong, env.teacher.phase = None, 'pull'

    def go(joints):
        most[0] = max(most[0], u.step(np.clip(joints, -1, 1))[4]['largest_forces_newtons'][0])
    copying_off.drive(u, env.teacher, go, env.robot, OFF, book=(S, A))
    S, A = np.array(S), np.array(A)
    assert off.rings(u) == 0 and most[0] <= 10 and len(S) < copying_off.STEPS
    assert S.shape[1] == rl_off.SEES and A.shape[1] == copying_off.DOES and np.abs(np.delete(A, 3, 1)).max() <= 1
    assert set(np.unique(A[:, 3])) == {copying_off.LET_GO, copying_off.OPEN, 1.0}
    far = np.linalg.norm(A[:, 4:7], axis=1) * copying_off.FAR_AWAY        # where the fingers close: once for the shoulder end, once for the cuff, known from the first moment on
    assert far.min() > 0.05 and far.max() < 0.12 and len(np.unique(A[:, 4:7], axis=0)) == 2
    assert off.toward is toward and not {'hold', 'release', 'let_go', 'within'} & set(vars(u.sleeve))


def test_half_way_between_two_orders_the_fingers_change():
    assert (copying_off.OPEN + 1) / 2 == 0 and abs((copying_off.LET_GO + 1) / 2 - rl_off.OPENS) < 1e-9


def test_the_moments_close_to_a_grip_say_the_same():
    """A run made up of a hand that comes down, closes, pulls and lets go: no moment outside the last 1.5 cm changes, and the place told is the same point in the room."""
    n, hand = 40, np.zeros((40, 3))
    hand[:20, 2] = np.linspace(0.19, 0.0, 20)                           # 1 cm in each step, closes at 19
    hand[20:, 0] = 0.01 * np.arange(20)                                 # pulls, lets go at 39
    S, A = np.zeros((n, rl_off.SEES)), np.zeros((n, copying_off.DOES))
    S[:, :9] = np.tile(np.array([0.3, 0.2, 0.1]) - hand, 3)
    S[20:, copying_off.HOLDS] = 1
    A[:, 3] = [-1.0] * 19 + [1.0] * 20 + [copying_off.LET_GO]
    A[:, 4:7] = [0.0, 0.0, -0.8]
    B = copying_off.clearer(S, A)
    assert list(B[:20, 3]) == [-1.0] * 18 + [1.0] * 2 and list(B[20:, 3]) == [1.0] * 18 + [copying_off.LET_GO] * 2
    assert list(copying_off.clearer(S, A, 0.005)[:20, 3]) == [-1.0] * 19 + [1.0]
    edge = hand[:20] + copying_off.FAR_AWAY * B[:20, 4:7]
    assert np.allclose(edge[18:], [0, 0, -0.08]) and (B[:, :3] == A[:, :3]).all() and (B[20:, 4:] == A[20:, 4:]).all()
    assert copying_off.changes(S, B, B) == dict(closes=(1, 1, 0.0), opens=(1, 1, 0.0)) and copying_off.changes(S, B, -np.ones_like(B))['closes'][0] == 0


def test_diffusion_policy_plans_anew_after_eight_orders(tmp_path):
    from tools.compare.diffusion import PAIR
    from tools.diffusion.learn import train
    rng = np.random.default_rng(0)
    runs = [(PAIR, i, rng.normal(size=(30, rl_off.SEES)).astype(np.float32), rng.uniform(-1, 1, (30, copying_off.DOES)).astype(np.float32)) for i in range(4)]
    net = train(runs, 'diffusion', says='plan', steps=5, width=16, depth=1, size=16, log=lambda *a, **k: None)
    net.save(tmp_path / 'net.npz')
    x, again = runs[0][2][0], np.random.default_rng([393, 7])
    first, second = (net.plans(PAIR, x[None], again)[0] for _ in range(2))
    says = copying_off.plans(str(tmp_path / 'net.npz'), 7)()
    np.testing.assert_allclose([says(x) for _ in range(10)], np.concatenate([first[:8], second[:2]]), atol=1e-6)
    held = np.array(x)                                                  # with grips=1 also when the fingers have closed (card 470)
    x[copying_off.HOLDS], held[copying_off.HOLDS], again = 0, 1, np.random.default_rng([393, 7])
    first, second = net.plans(PAIR, x[None], again)[0], net.plans(PAIR, held[None], again)[0]
    says = copying_off.plans(str(tmp_path / 'net.npz'), 7, grips=True)()
    np.testing.assert_allclose([says(x) for _ in range(3)] + [says(held) for _ in range(8)], np.concatenate([first[:3], second[:8]]), atol=1e-6)


def test_the_hand_goes_on_when_the_arm_seems_to_be_out(monkeypatch):
    """Card 455: with ``further`` the last order is carried out until the arm has seemed to be out for a second, and the fingers stay as they are."""
    class Sees:
        def __init__(self, *a):
            self.on, self.k, self.act, self.force = 2, 0, None, 0.0

        def see(self):
            self.on = 0 if self.k >= 3 else 2
            return np.zeros(rl_off.SEES)

    class Hand:
        held = [1]

        def __init__(self, *a):
            pass

        def joints(self, a):
            return np.array(a[:4])
    monkeypatch.setattr(rl_off, 'Senses', Sees)
    monkeypatch.setattr(copying_off, 'Fingers', Hand)
    monkeypatch.setattr(copying_off, 'copied', lambda path: lambda: lambda x: np.full(copying_off.DOES, 0.5))
    u, t = type('u', (), dict(action_robot_len=4, cloth_force_newtons=0.0)), type('t', (), {})()
    for name, last in (('copy=x|further=1', [0.5, 0.5, 0.5, 0]), ('copy=x', [0, 0, 0, 0])):
        went = []
        copying_off.undress(name)(u, t, went.append, 'PR2')
        assert len(went) == 13 and all(list(a) == [0.5] * 4 for a in went[:3]) and all(list(a) == last for a in went[3:])
