"""Records one person before and after card 441 for tools/film.py, from when the sleeve is on and the arm comes down: python tools/sleeve_off/stand_film.py 562286 runs/film

    python tools/film.py out.gif --take runs/film/stand_before --take runs/film/stand_after --view 140,-15
"""
import os
import sys

import numpy as np

sys.path[:0] = [os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), os.path.dirname(os.path.dirname(os.path.abspath(__file__)))]
from film import Take                                            # noqa: E402

from tools.compare.others import ARMS, OFF                       # noqa: E402
from tools.dressing_path.run import ROBOTS                       # noqa: E402
from tools.sleeve_off import run as off                          # noqa: E402

EVERY = 4

if __name__ == '__main__':
    person, folder = int(sys.argv[1]), sys.argv[2]
    os.makedirs(folder, exist_ok=True)
    for name in ('before', 'after'):
        os.environ['ASSISTIVE_STAND'] = 'fixed' if name == 'before' else ''
        t, n, most, usual = Take(), [0], [0.0], off.move_arm
        begun = []

        def moves(u, delta, share):
            if share > 0 and not begun:
                begun.append(n[0])
            usual(u, delta, share)

        def watch(u):
            n[0] += 1
            if not begun:
                return
            force = u.cloth_force_newtons + u.robot_force_newtons
            most[0], k = max(most[0], force), n[0] - begun[0]
            if k % EVERY or k > 330:                                    # before, the robot goes on trying until its steps are over
                return
            d, left = u.sim.data, off.rings(u)
            b = d.xpos[u.robot.base_id]
            focus = np.vstack([*(d.xpos[j] for j in (u.shoulder_id, u.elbow_id, u.wrist_id)), d.xpos[u.sim.model.body('human/head').id] + [0, 0, .1], b, b + [0.1, -0.1, 0.35], d.site_xpos[u.ee_site]])
            hard = most[0] > 10
            what = 'pressed too hard' if hard else 'the sleeve is off' if left == 0 else 'the arm comes down' if k < 35 else 'taking the sleeve off'
            t.add(u.sim.model, d, focus, ('Before: ' if name == 'before' else 'After: ') + what, 'bad' if hard else 'good' if left == 0 else 'plain', 'now %.0f N   most %.0f N   %.0f s' % (force, most[0], k / 10))
        off.move_arm = moves
        try:
            r = off.episode((ROBOTS[person % 5], 'nominal', ARMS[person // 5 % 4], OFF + '|wrong=0.02|slow=0.03', person), watch)
        finally:
            off.move_arm = usual
        t.save(os.path.join(folder, 'stand_' + name))
        print(name, off.good(r), r['off_n'], r['rings_left'], r.get('stand_moved'), len(t.rows))
