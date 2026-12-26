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
    edge = hand[:20] + copying_off.FAR_AWAY * B[:20, 4:7]
    assert np.allclose(edge[18:], [0, 0, -0.08]) and (B[:, :3] == A[:, :3]).all() and (B[20:, 4:] == A[20:, 4:]).all()
    assert copying_off.changes(S, B, B) == dict(closes=(1, 1, 0.0), opens=(1, 1, 0.0)) and copying_off.changes(S, B, -np.ones_like(B))['closes'][0] == 0
