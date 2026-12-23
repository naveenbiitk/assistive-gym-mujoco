"""Records bib runs for tools/film.py: python -m tools.bib_place.film_runs <person> [way ...]   (writes runs/film/bib_<way>_<person>)"""
import os
import sys

import numpy as np

sys.path.append(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from film import Take                                            # noqa: E402

from .run import good, way_of                                    # noqa: E402
from .scene import Bib, Way                                      # noqa: E402

TITLES = {'dot': 'First version', 'ours': 'Our version', 'ours|density=0.42|friction=0.45': 'Straps laid over the shoulders', 'shut|straps=0.2': 'Closed behind the neck'}


def record(seed, way, every=2):
    c, t, n = Bib(seed, Way(**way_of(way))), Take(), [0]
    d = c.sim.data
    body = np.vstack([d.xpos[c.sim.model.body('human/' + k).id] for k in ('head', 'neck', 'chest', 'waist')] + [d.xpos[c.sim.model.body('human/head').id] + [0, 0, 0.12]])

    def add(state, end=''):
        t.add(c.sim.model, d, np.vstack([body, d.flexvert_xpos.reshape(-1, 3), c.clips()]), TITLES.get(way, way) + end, state,
              'chest covered %.0f %%   force up to %.0f N   %.0f s' % (100 * c.view.look()[0], c.peak['cloth'], n[0] / 10))

    def watch(_, phase):
        n[0] += 1
        if n[0] % every == 0:
            add('plain')
    try:
        row = c.run(watch)
        ok = good(dict(row, error=''))
    except RuntimeError as x:
        row, ok = {}, False
        print(x)
    add('good' if ok else 'bad', ': on' if ok else ': not on')
    os.makedirs('runs/film', exist_ok=True)
    t.save('runs/film/bib_%s_%d' % (way.replace('|', '_'), seed))
    print(seed, way, ok, {k: round(float(row[k]), 3) for k in ('cover_min', 'cloth_n', 'neck_n') if k in row})


if __name__ == '__main__':
    for w in sys.argv[2:] or ('dot', 'ours'):
        record(int(sys.argv[1]), w)
