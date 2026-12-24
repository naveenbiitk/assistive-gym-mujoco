"""The method of card 391: before every half second the robot asks its network what each of eight moves would do, and takes one.

Name in the one command: ``foresee=FILE.npz|risk=0.2|gain=0.002`` (all but the file may be left out).
``risk``: the script's own move, unless its foretold chance to press over 10 N in the next second is higher than this; then the move with the best way of those below it, or the least risky.
``least`` beside a network: a move with which the robot's links would come closer than this counts as risky as well. ``foresee=joints|least=0.02``: no network, only where the robot's own arm would go (``by_joints``), the small controller to compare with.
``grow``: it dares more the longer it has stood still: the allowed risk rises by this much for every 10 s, up to 0.5; else it can wait for ever where waiting changes nothing.
``gain`` (m): another move has to bring the sleeve this much further than the script's own.
"""
import numpy as np

from tools.dressing_path.run import ROBOTS
from tools.foresee.look import choose
from tools.foresee.moves import EVERY, FAR, MOVES, Joints, Senses, mover
from tools.foresee.net import Many, with_move

_NETS = {}


def by_joints(q, least):
    """The small controller without a network: the script's own move, unless with it the robot's links would come closer to the person than ``least`` (m); then, of the moves that go on
    along the path and keep that distance, the one with the most room; else one that goes further aside (``far=1``); else it waits, or takes the move with the most room."""
    r = q[:, 0]
    if r[0] >= least:
        return 0
    on = [m for m in (1, 2, 3, 4, 7) if r[m] >= least] or [m for m in range(8, len(r)) if r[m] >= least]
    return max(on, key=lambda m: r[m]) if on else 5 if r[5] >= least else int(np.argmax(r))


class Foresee:
    def __init__(self, name, u, way, person):
        path, *more = name.split('|')
        v = dict(risk=0.2, gain=0.002, grow=0.0, least=0.01, far=0)
        self.asked = [m.split('=')[0] for m in more]
        v.update((k, float(x)) for k, x in (m.split('=') for m in more))
        if path != 'joints' and path not in _NETS:
            _NETS[path] = Many.load(path)
        self.net, self.v, self.u, self.t = _NETS.get(path), v, u, mover(u, way, person)
        self.eyes, self.n, self.took, self.act = Senses(u, self.t, ROBOTS), 0, [], None
        self.eyes.see()
        self.arm = Joints(u, self.t)

    def action(self):
        t, v = self.t, self.v
        if t.thread is None:
            if self.n % EVERY == 0 and not (self.u.iteration > 60 and not np.any(self.act)):
                q = self.arm.room(range(len(MOVES + FAR) if v['far'] else len(MOVES)))
                if self.net is None:
                    t.move = by_joints(q, v['least'])
                else:
                    says, dares = self.net(with_move(self.eyes.now(), q)), max(v['risk'], min(0.5, v['risk'] + v['grow'] * max(t.held, 0) / 100))
                    risk = says['over'][:, 1] + (q[:, 0] < v['least'] if 'least' in self.asked else 0)
                    t.move = choose(risk, says['way'], dares, True, v['gain'])
                self.took.append(t.move)
            self.n += 1
        self.act = t.action()
        return self.act

    def felt(self, info):
        self.eyes.see()
