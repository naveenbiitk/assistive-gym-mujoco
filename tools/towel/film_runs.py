"""Records towel runs for tools/film.py: python -m tools.towel.film_runs <person> [target ...]   (writes runs/film/towel_<target>_<person>)"""
import os
import sys

import numpy as np

sys.path.append(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from film import Take                                            # noqa: E402

from .run import WAYS, good                                      # noqa: E402
from .scene import Lay, TARGETS, Way                             # noqa: E402


def record(seed, target, way='ours', every=3):
    w = dict(WAYS[way])
    w['length'] = w.pop('lengths', {}).get(target, Way.length)
    c, t, n = Lay(seed, target, Way(**w)), Take(), [0]
    head = c.sim.data.xpos[c.sim.model.body('human/head').id].copy()

    def add(state, end=''):
        part, d = c.area.look()[0], c.sim.data
        t.add(c.sim.model, d, np.vstack([d.flexvert_xpos.reshape(-1, 3), head[None], [b.tip() for b in c.bases]]), 'Towel over the ' + target + end, state,
              '%s covered %.0f %%   up to %.0f N   %.0f s' % (target, 100 * part, c.peak['cloth'], n[0] / 10))

    def watch(_, phase):
        n[0] += 1
        if n[0] % every == 0:
            add('plain')
    r = c.run(watch)
    ok = good(dict(r, target_min=r['cover_min'], error=''))
    add('good' if ok else 'bad', ': done' if ok else ': not good')
    os.makedirs('runs/film', exist_ok=True)
    t.save('runs/film/towel_%s_%d' % (target.replace(' ', '_'), seed))
    print(seed, target, ok, {k: round(float(r[k]), 3) for k in ('cover_min', 'cloth_n', 'head_max')})


if __name__ == '__main__':
    for x in sys.argv[2:] or TARGETS:
        record(int(sys.argv[1]), x)
