"""Records sleeve-on runs for tools/film.py: python -m tools.other_people.film_runs 516004 usual "1.6 times thicker"   (writes runs/film/on_0, on_1 ...)"""
import os
import sys

import numpy as np

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from film import Take                                            # noqa: E402

from tools.dressing_path.ring import ring_up                     # noqa: E402
from tools.other_people import run as R                          # noqa: E402

if __name__ == '__main__':
    os.makedirs('runs/film', exist_ok=True)
    person, groups = int(sys.argv[1]), sys.argv[2:]
    for i, g in enumerate(groups):
        t = Take()

        def watch(u, n, peak):
            if n % 4 or n > 220:
                return
            d, up = u.sim.data, ring_up(u)[0]
            focus = np.vstack([u.sleeve.positions().reshape(-1, 3), *(d.xpos[k] for k in (u.shoulder_id, u.elbow_id, u.wrist_id)), d.xpos[u.sim.model.body('human/head').id] + [0, 0, .1]])
            ok, last = up >= 0.6 and peak <= 10, n == 220
            t.add(u.sim.model, d, focus, ('Usual arm' if g == 'usual' else 'Arm ' + g) + (': sleeve is up' if ok else ': stuck at the elbow' if last else ''), 'good' if ok else 'bad' if last else 'plain',
                  'sleeve %s   %.0f N   %.0f s' % ('%.0f %% up' % (100 * up) if up > 0 else 'below the elbow', peak, n / 10))
        r = R.episode(('sleeve on', g, person, ''), watch)
        m = t.model                                             # the robot is not drawn, it hides the sleeve
        for k in range(m.ngeom):
            if m.body(m.geom_bodyid[k]).name.startswith('robot/'):
                m.geom_matid[k], m.geom_rgba[k, 3] = -1, 0.0
        t.save('runs/film/on_%d' % i)
        print(g, r['good'], r['share'], r['peak_n'], len(t.rows))
