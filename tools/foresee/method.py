"""The method of card 391: before every half second the robot asks its network what each of eight moves would do, and takes one.

Name in the one command: ``foresee=FILE.npz|risk=0.2|gain=0.002`` (all but the file may be left out).
``risk``: the script's own move, unless its foretold chance to press over 10 N in the next second is higher than this; then the move with the best way of those below it, or the least risky.
``grow``: it dares more the longer it has stood still: the allowed risk rises by this much for every 10 s, up to 0.5; else it can wait for ever where waiting changes nothing.
``gain`` (m): another move has to bring the sleeve this much further than the script's own.
"""
import numpy as np

from tools.dressing_path.run import ROBOTS
from tools.foresee.look import choose
from tools.foresee.moves import EVERY, MOVES, Joints, Senses, mover
from tools.foresee.net import Many, with_move

_NETS = {}


class Foresee:
    def __init__(self, name, u, way, person):
        path, *more = name.split('|')
        v = dict(risk=0.2, gain=0.002, grow=0.0)
        v.update((k, float(x)) for k, x in (m.split('=') for m in more))
        if path not in _NETS:
            _NETS[path] = Many.load(path)
        self.net, self.v, self.u, self.t = _NETS[path], v, u, mover(u, way, person)
        self.eyes, self.n, self.took, self.act = Senses(u, self.t, ROBOTS), 0, [], None
        self.eyes.see()
        self.arm = Joints(u, self.t)

    def action(self):
        t, v = self.t, self.v
        if t.thread is None:
            if self.n % EVERY == 0 and not (self.u.iteration > 60 and not np.any(self.act)):
                says = self.net(with_move(self.eyes.now(), self.arm.room(range(len(MOVES)))))
                dares = max(v['risk'], min(0.5, v['risk'] + v['grow'] * max(t.held, 0) / 100))
                t.move = choose(says['over'][:, 1], says['way'], dares, True, v['gain'])
                self.took.append(t.move)
            self.n += 1
        self.act = t.action()
        return self.act

    def felt(self, info):
        self.eyes.see()
