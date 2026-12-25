"""Records the bib before and after for tools/film.py: python -m tools.moist_skin.film_runs 2014 moist "moist|higher"   (writes runs/film/bib_0, bib_1 ...)"""
import os
import sys

import numpy as np

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from film import Take                                            # noqa: E402

from tools.thick_bodies.run import scene_of                      # noqa: E402

if __name__ == '__main__':
    os.makedirs('runs/film', exist_ok=True)
    person, *ways = sys.argv[1:]
    for i, way in enumerate(ways):
        run, s, p, _ = scene_of('bib', '', 'usual', '|' + way, int(person))
        t, n, name = Take(), [0], 'After' if 'higher' in way else 'Before'
        does = {'hold': 'bib ready', 'carry': 'past the head', 'down': 'down behind the head', 'close': 'closing behind the neck', 'let go': 'let go'}

        def watch(s, phase, end='', state='plain'):
            n[0] += 1
            if n[0] % 3 and not end:
                return
            d = s.sim.data
            focus = np.vstack([d.geom_xpos[[g for g in s.human.geoms if d.geom_xpos[g][2] > 0.6]], [[-0.45, -0.3, 0.55], [0.45, -0.3, 0.55], [0, 0, 1.35]]])
            t.add(s.sim.model, d, focus, '%s: %s' % (name, end or does.get(phase, phase)), state, 'moist skin   bib on the person: %.1f N   %.0f s' % (s.now, n[0] / 10))
        r = dict(s.run(watch), error='')
        ok = run.good(r, force=10.0)
        for _ in range(12):
            watch(s, 'end', 'bib stays on' if ok else 'bib fell off' if r['cover_min'] < 0.5 else 'pressed too hard', 'good' if ok else 'bad')
        print(way, ok, r['cover_min'], r['cloth_n'], r['magnet'])
        t.save('runs/film/bib_%d' % i)
