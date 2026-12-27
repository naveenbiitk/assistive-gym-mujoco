"""Card #477's pull over a still arm on finer meshes and with firmer contacts (hub card #508).

    ASSISTIVE_FRICTION=true python -m tools.finer_mesh.pull OUT.csv ARMS 'WAY' ...

As ``tools/real_pull/run.py``, whose rows it writes, with more in a way: ``firm=0.999``, both ends of the contacts' solimp (MuJoCo's usual 0.9 to 0.95 without it), ``tol``, the solver's tolerance (1e-8), ``skin=arm``, card #513's contact, which gives way as measured arms do; ``fine=1`` cuts every
triangle in four, ``fine=2`` in sixteen. At the end of a row: how deep the cloth sinks into the arm at 0.50 m, by force (mm) and at the deepest place, and the solver's iterations.
"""
import csv
import os
import sys
import time
from multiprocessing import Pool

import mujoco
import numpy as np

from tools.real_pull.fixture import TRAVEL, Pull, at
from tools.real_pull.run import GRID, HEAD, person, way_of

OWN, MORE = ('firm=', 'tol=', 'skin='), ['sinks_mm', 'deepest_mm', 'iterations']


class Sinks:
    def __init__(self):
        self.rows, self.f = [], np.zeros(6)

    def __call__(self, p, phase, x):
        d = p.d
        if phase != 'pull' or not d.ncon:
            return
        n = []
        for i in range(d.ncon):
            mujoco.mj_contactForce(p.m, d, i, self.f)
            n.append(self.f[0])
        n, deep = np.array(n), -1000 * d.contact.dist[:d.ncon]
        self.rows.append((x, (n * deep).sum() / max(n.sum(), 1e-9), deep.max(), d.solver_niter[0]))

    def at(self, x):
        r = np.array(self.rows)
        k = abs(r[:, 0] - x) < 0.01
        return r[k, 1:].mean(axis=0) if k.any() else [np.nan] * 3


def one(job):
    way, n = job
    t, own = time.time(), dict(q.split('=') for q in way.split('|') if q.startswith(OWN))
    v = dict(person(n), **way_of('|'.join(q for q in way.split('|') if not q.startswith(OWN))))
    head, look = [way, n] + ['%.4f' % v[k] for k in ('forearm', 'thick', 'up', 'side')], Sinks()
    try:
        p = Pull(**v)
        if 'firm' in own:
            p.m.flex_solimp[:, :2] = float(own['firm'])
        p.m.opt.tolerance = float(own.get('tol', p.m.opt.tolerance))
        if 'skin' in own:
            from tools.skin_contact.skin import BODIES, like_skin
            like_skin(p.m, *BODIES[own['skin']])
        r = p.run(travel=float(os.environ.get('TRAVEL', TRAVEL)), look=look)
    except Exception as e:                                   # a run that breaks down is written down as such
        return head + ['nan'] * 3 + [repr(e)[:60]] + [''] * (len(HEAD) + len(MORE) - len(head) - 4)
    grid = [['%.3f' % at(r, x, c) for x in GRID] for c in (1, 2, 4)]
    return head + ['%.3f' % r[-1, 0], '%.2f' % r[-1, 1], '%.2f' % r[:, 1].max(), sum(p.sleeve), int(p.sleeve[0]), '%.3f' % p.weight, '%.0f' % (time.time() - t)] + sum(grid, []) + [' '.join('%.2f' % x for x in r[:, 1])] + ['%.1f' % x for x in look.at(0.50)]


def table(path):
    R = list(csv.DictReader(open(path)))
    for w in dict.fromkeys(r['way'] for r in R):
        v = [r for r in R if r['way'] == w]
        f = lambda k: np.array([float(r[k] or 'nan') for r in v])                                        # noqa: E731
        print('%-62s %2d arms; pull at .15 .20 .30 .40 .45 .50 .55: %s; through %d; press %.1f; sinks %.1f / %.1f mm; %.0f s' % (w, len(v), ' '.join('%.2f' % np.nanmedian(f('pull_%d' % k)) for k in (15, 20, 30, 40, 45, 50, 55)), sum(r['armhole'] == '1' for r in v), np.nanmedian(f('press_50')), np.nanmedian(f('sinks_mm')), np.nanmedian(f('deepest_mm')), np.median(f('seconds'))))


def main():
    if sys.argv[1] == '--table':
        return table(sys.argv[2])
    out, people, ways = sys.argv[1], sys.argv[2], sys.argv[3:]
    assert os.environ.get('ASSISTIVE_FRICTION') == 'true'
    a, b = (int(x) for x in people.split('-'))
    done = set()
    if os.path.exists(out):
        done = {(r['way'], int(r['arm'])) for r in csv.DictReader(open(out))}
    else:
        csv.writer(open(out, 'w', newline=''), lineterminator='\n').writerow(HEAD + MORE)
    jobs = [(w, n) for w in ways for n in range(a, b + 1) if (w, n) not in done]
    with Pool(int(os.environ.get('WORKERS', 4)), maxtasksperchild=4) as pool, open(out, 'a', newline='') as f:
        w = csv.writer(f, lineterminator='\n')
        for row in pool.imap_unordered(one, jobs, chunksize=1):
            w.writerow(row)
            f.flush()
    table(out)


if __name__ == '__main__':
    main()
