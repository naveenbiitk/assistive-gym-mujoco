"""Records the sleeve before and after the repair for tools/film.py: python -m tools.thick_arms.film_runs 446001 "1.6 times thicker"   (writes runs/film/before, runs/film/after)

The robot is drawn half clear, because it stands in front of the sleeve.
"""
import os
import sys

import numpy as np

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from film import Take                                            # noqa: E402

from tools.dressing_path.ring import ring_up                     # noqa: E402
from tools.other_people import run as R                          # noqa: E402
from tools.thick_arms import why                                 # noqa: E402

if __name__ == '__main__':
    os.makedirs('runs/film', exist_ok=True)
    person, group = int(sys.argv[1]), sys.argv[2]
    for name, way in (('before', 'as it is'), ('after', 'repaired')):
        t = Take()
        why.with_rule(way)

        def watch(u, n, peak):
            if n % 4 or not 40 <= n <= 240:
                return
            d, up = u.sim.data, ring_up(u)[0]
            focus = np.vstack([u.sleeve.positions().reshape(-1, 3), *(d.xpos[k] for k in (u.shoulder_id, u.elbow_id, u.wrist_id)), d.xpos[u.sim.model.body('human/head').id] + [0, 0, .1], d.site_xpos[u.ee_site]])
            ok, last = up >= 0.6 and peak <= 10, n == 240
            t.add(u.sim.model, d, focus, ('Before' if name == 'before' else 'After') + (': the sleeve is up' if ok else ': stuck at the elbow' if last else ': arm ' + group), 'good' if ok else 'bad' if last else 'plain',
                  'sleeve %s   %.0f N   %.0f s' % ('%.0f %% up' % (100 * up) if up > 0 else 'below the elbow', peak, n / 10))
        r = R.episode(('sleeve on', group, person, ''), watch)
        m = t.model
        for k in range(m.ngeom):
            if m.body(m.geom_bodyid[k]).name.startswith('robot/'):
                m.geom_matid[k] = -1
                m.geom_rgba[k] = [0.35, 0.38, 0.45, 0.35 if m.geom_rgba[k, 3] > 0 else 0]
        t.save('runs/film/' + name)
        print(name, r['good'], r['share'], r['peak_n'], r['robot'], len(t.rows))
