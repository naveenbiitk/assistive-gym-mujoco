"""Records the same person with today's and with the larger blanket for tools/film.py: python -m tools.larger_blanket.film_runs 541129 "" bath70   (writes runs/film/blanket_0, blanket_1 ...)
A way that begins with | is taken whole, with the title after a colon: "|dry|softer|bath70:Before" "|dry|softer|bath70|stays:After" (card 450; the picture then stops on what lies on the face)."""
import os
import sys

import numpy as np

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from film import Take                                            # noqa: E402

from tools.larger_blanket.run import SIZES, full                 # noqa: E402
from tools.thick_bodies.run import scene_of                      # noqa: E402

if __name__ == '__main__':
    os.makedirs('runs/film', exist_ok=True)
    person, *ways = sys.argv[1:]
    for i, way in enumerate(ways):
        whole, _, title = way.partition(':')
        run, s, p, _ = scene_of('blanket', '', 'real', full(whole) if way.startswith('|') else '|moist|softer' + ('|' + SIZES[way] if way else ''), int(person))
        t, n, name = Take(), [0], title or ('1.8 x 2.3 m, light' if way else 'Today: 1.3 x 1.8 m')

        def watch(s, phase, end='', state='plain'):
            n[0] += 1
            if n[0] % 5 and not end:
                return
            d = s.sim.data
            focus = np.vstack([d.geom_xpos[list(s.human.geoms)], [[-1.1, 0.2, 0.1], [0.85, 0.2, 0.1], [-0.11, 0.4, 1.25], [-0.11, -1.0, 0.6]]])
            t.add(s.sim.model, d, focus, '%s%s' % (name, end or ''), state, 'blanket on the person: %.1f N   %.0f s' % (s.now, n[0] / 10))
        r = dict(s.run(watch), error='')
        ok = run.good(r, force=10.0)
        for _ in range(12):
            face = max(r['head_after'], r['head_max'])
            watch(s, 'end', ': face free' if title and ok else ': on %.0f %% of the head' % (100 * face) if title else ': covers %.0f %%' % (100 * r['cover_min']) + ('' if ok else ', arms bare' if r['cover_min'] < 0.9 else ''), 'good' if ok else 'bad')
        print(way, ok, r['cover_min'], r['cloth_n'], flush=True)
        t.save('runs/film/blanket_%d' % i)
