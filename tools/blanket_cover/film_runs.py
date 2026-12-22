"""Records blanket-covering runs for tools/film.py: python -m tools.blanket_cover.film_runs <person> [way ...]   (writes runs/film/cover_<way>_<person>)"""
import os
import sys

import numpy as np

sys.path.append(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from film import Take                                            # noqa: E402

from .run import good, way_of                                    # noqa: E402
from .scene import Cover, Way                                    # noqa: E402

TITLES = {'dot': 'First version', 'ours': 'Our version'}


def record(seed, way, every=3):
    c, t, n = Cover(seed, Way(**way_of(way))), Take(), [0]
    head = c.sim.data.xpos[c.sim.model.body('human/head').id].copy()

    def add(state, end=''):
        c.area.look()
        body = float(c.area.last[c.area.body].mean())
        d = c.sim.data
        t.add(c.sim.model, d, np.vstack([d.flexvert_xpos.reshape(-1, 3), head[None], [b.tip() for b in c.bases]]), TITLES.get(way, way) + end, state,
              'covered %.0f %%   force up to %.0f N   %.0f s' % (100 * body, c.peak['cloth'], n[0] / 10))

    def watch(_, phase):
        n[0] += 1
        if n[0] % every == 0:
            add('plain')
    row = c.run(watch)
    ok = good(dict(row, error=''))
    add('good' if ok else 'bad', ': covered' if ok else ': too much bare')
    os.makedirs('runs/film', exist_ok=True)
    t.save('runs/film/cover_%s_%d' % (way, seed))
    print(seed, way, ok, {k: round(float(row[k]), 3) for k in ('cover_min', 'cloth_n', 'head_max')})


if __name__ == '__main__':
    for w in sys.argv[2:] or ('dot', 'ours'):
        record(int(sys.argv[1]), w)
