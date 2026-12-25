"""Records the sleeve coming off before and after the repair for tools/film.py: python -m tools.thick_bodies.film_runs 446000 1.6   (writes runs/film/off_before, off_after)

The robot is drawn half clear, because it stands in front of the sleeve.
"""
import os
import sys

import numpy as np

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from film import Take                                            # noqa: E402

from tools.sleeve_off.run import rings                           # noqa: E402
from tools.thick_bodies import off                               # noqa: E402

EVERY = 6

if __name__ == '__main__':
    os.makedirs('runs/film', exist_ok=True)
    person, body = int(sys.argv[1]), sys.argv[2]
    for name, way in (('before', 'new2|'), ('after', 'new2|after')):
        n = [0]
        r = off.episode((body, way, person), lambda u: n.__setitem__(0, n[0] + 1))      # once to know when the taking off starts
        start, t, n, peak = n[0] - r['off_steps'], Take(), [0], [0.0]

        def watch(u):
            n[0] += 1
            k = n[0] - start
            if k < 0:
                return
            force = u.cloth_force_newtons + u.robot_force_newtons
            peak[0] = max(peak[0], force)
            if k % EVERY:
                return
            d, left = u.sim.data, rings(u)
            focus = np.vstack([*(d.xpos[j] for j in (u.shoulder_id, u.elbow_id, u.wrist_id)), d.xpos[u.sim.model.body('human/head').id] + [0, 0, .1], d.site_xpos[u.ee_site], u.sleeve.positions().reshape(-1, 3)])
            hard = peak[0] > 10
            t.add(u.sim.model, d, focus, ('Before' if name == 'before' else 'After') + (': pressed too hard' if hard else ': the sleeve is off' if left == 0 else ': taking the sleeve off'), 'bad' if hard else 'good' if left == 0 else 'plain',
                  'now %.0f N   most %.0f N   %.0f s' % (force, peak[0], k / 10))
        r = off.episode((body, way, person), watch)
        m = t.model
        for k in range(m.ngeom):
            if m.body(m.geom_bodyid[k]).name.startswith('robot/'):
                m.geom_matid[k] = -1
                m.geom_rgba[k] = [0.35, 0.38, 0.45, 0.35 if m.geom_rgba[k, 3] > 0 else 0]
        t.save('runs/film/off_' + name)
        print(name, r['good'], r['off_n'], r['robot'], len(t.rows))
