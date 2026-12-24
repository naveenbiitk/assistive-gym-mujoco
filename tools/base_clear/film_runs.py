"""Records the same towel runs before and after for tools/film.py: python -m tools.base_clear.film_runs 545453 "lower legs" after2 cut2   (writes runs/film/bed_<way>)"""
import os
import sys

import numpy as np

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from film import Take                                            # noqa: E402

from tools.thick_bodies.run import scene_of                      # noqa: E402

if __name__ == '__main__':
    os.makedirs('runs/film', exist_ok=True)
    person, target, *ways = sys.argv[1:]
    for way in ways:
        run, s, p, _ = scene_of('towel', target, 'real', '|' + way.replace('old', ''), int(person))
        t, n = Take(), [0]
        frames = {'old': 'Before', 'after2': 'Before', 'bed2': 'In the bed', 'cut2': 'After'}

        def watch(s, phase, end=''):
            n[0] += 1
            if n[0] % 5 and not end:
                return
            d, hit = s.sim.data, s.peak['robot_person']
            focus = np.vstack([d.geom_xpos[list(s.human.geoms)], [b.tip() for b in s.bases], [[-1.1, 0.0, 0.1], [0.8, 0.0, 0.1], [-0.15, 0.3, 1.2]]])
            bad = hit > 10
            t.add(s.sim.model, d, focus, frames.get(way, way) + (': robot presses the legs' if bad else end or ': towel on its way'), 'bad' if bad else 'good' if end else 'plain',
                  'robot on the person: most %.0f N   %.0f s' % (hit, n[0] / 10))
        try:
            r = s.run(watch)
            ok = run.good(dict(r, error='', target_min=r['cover_min']), force=10.0)
            watch(s, 'end', ': towel in place, %.0f %%' % (100 * r['cover_min']) if ok else ': not good')
            print(way, ok, r['cover_min'], r['robot_person_n'], r['cloth_n'])
        except RuntimeError as x:
            print(way, x)
        t.save('runs/film/bed_' + way)
