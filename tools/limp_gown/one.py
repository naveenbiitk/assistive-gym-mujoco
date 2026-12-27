"""python -m tools.limp_gown.one person way [record.npz] : one run, talking (way: a=1|b=2). The record holds ten states a second and what pressed the person; tools/limp_gown/look.py draws them."""
import os
import sys
import time

import mujoco
import numpy as np

from tools.cotton_gown.run import settings
from tools.gown.scene import up_the_arm
from tools.limp_arm.scene import draw
from tools.limp_gown.dress import ThreeHands, Tools



def touching(h):
    """[(N, part of the person, by what)], the hardest first, without the hold on the hand."""
    m, d, f, L = h.m, h.d, np.zeros(6), {}
    for i in range(d.ncon):
        c = d.contact[i]
        g = [int(k) for k in c.geom if k >= 0]
        mine = [k for k in g if h.is_person[k]]
        if not mine or len(mine) == len(g) == 2:
            continue
        other = 'cloth' if max(c.flex) >= 0 else m.geom([k for k in g if k not in mine][0]).name.split('/')[-1]
        if other.startswith('slim') and h.is_hand[mine[0]]:
            continue
        mujoco.mj_contactForce(m, d, i, f)
        k = m.geom(mine[0]).name.split('/')[-1], other
        L[k] = L.get(k, 0.0) + float(np.linalg.norm(f[:3]))
    return sorted(((round(v, 1), *k) for k, v in L.items() if v > 0.3), reverse=True)


if __name__ == '__main__':
    n, way = int(sys.argv[1]), settings(sys.argv[2] if len(sys.argv) > 2 else '')
    t0, last = time.time(), [0, 0]
    states, press = [], []

    def say(h):
        if not hasattr(h, 't'):
            return
        if h.d.time >= last[1]:
            last[1] = h.d.time + 0.1
            if len(sys.argv) > 3:
                states.append(np.concatenate([[h.d.time], h.d.qpos]).astype(np.float32))
                press.append(repr(touching(h)))
                if len(states) % 50 == 0:
                    np.savez(sys.argv[3], states=np.array(states), press=np.array(press))
                if len(states) == 1:
                    mujoco.mj_saveModel(h.m, sys.argv[3].replace('.npz', '.mjb'), None)
        if h.d.time >= last[0]:
            last[0] = h.d.time + 0.5
            t = h.t
            print('%5.1f s wall %4.0f %-22s all %5.1f cloth %5.1f robot %5.1f hold %5.1f pull %.2f raised %3.0f | at %s up %.2f %.2f tips %.0f hoop %s' % (h.d.time, time.time() - t0, h.stage, h.now['all'], h.now['cloth'], h.now['robot'], h.now['hold'], h.now['traction'] / h.arm_weight, h.now['raised'] * 57.3,
                  {k[0]: round(v, 2) for k, v in getattr(t, 'at', {}).items()}, up_the_arm(t.env, 'left', 'armhole'), up_the_arm(t.env, 'right', 'armhole'), 1000 * t.tips_apart, h.d.xpos[t.g.hoop['left']].round(2)), 'tools %.1f %.1f' % (t.g.pull('left'), t.g.pull('right')) + (' shift %s %s drawn %s %s' % tuple(np.round(x, 2) for x in (100 * t.shift['left'], 100 * t.shift['right'], t.drawn('left'), t.drawn('right'))) if hasattr(t, 'at') else '') if t.phase != 'hang' and not t.gone else '', touching(h)[:4], flush=True)
    say.light = None
    if len(sys.argv) > 4:                                    # from the moment before ``where`` (relax, over, leave) on, each of the ways a=1|b=2;... goes on by itself, in a process of its own
        where, more = sys.argv[4].split(':')
        old = getattr(Tools, where)

        def forked(self):
            for i, w in enumerate(more.split(';')):
                if os.fork() == 0:
                    sys.argv[3] = sys.argv[3].replace('.npz', '_%d.npz' % i)
                    os.dup2(os.open(sys.argv[3].replace('.npz', '.txt'), os.O_WRONLY | os.O_CREAT | os.O_TRUNC), 1)
                    print(w, flush=True)
                    self.v.update(settings(w))
                    mujoco.mj_saveModel(self.m, sys.argv[3].replace('.npz', '.mjb'), None)
                    return old(self)
            while True:
                try:
                    os.wait()
                except ChildProcessError:
                    os._exit(0)
        setattr(Tools, where, forked)
    who = draw(n)
    print(who, flush=True)
    if way.pop('robot', 0):
        from tools.limp_gown.robots import Arms as Way
    else:
        Way = ThreeHands
    h = Way(who, say, **way).run()
    print(h.row(), time.time() - t0)
    if len(sys.argv) > 3:
        np.savez_compressed(sys.argv[3], states=np.array(states), press=np.array(press))
