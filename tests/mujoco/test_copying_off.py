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
    copying_off.drive(u, env.teacher, go, env.robot, OFF, keep=lambda x, a: (S.append(x), A.append(a)))
    S, A = np.array(S), np.array(A)
    assert off.rings(u) == 0 and most[0] <= 10 and len(S) < copying_off.STEPS
    assert S.shape[1] == rl_off.SEES and A.shape[1] == rl_off.DOES and np.abs(A[:, :3]).max() <= 1
    assert set(np.unique(A[:, 3])) == {copying_off.LET_GO, copying_off.OPEN, 1.0}
    assert off.toward is toward and not {'hold', 'release', 'let_go'} & set(vars(u.sleeve))


def test_half_way_between_two_orders_the_fingers_change():
    assert (copying_off.OPEN + 1) / 2 == 0 and abs((copying_off.LET_GO + 1) / 2 - rl_off.OPENS) < 1e-9
