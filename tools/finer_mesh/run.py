"""The cotton gown on people, on finer meshes (hub card #508): ``tools/cotton_gown/run.py`` with more in a way.

    python -m tools.finer_mesh.run --ways 'robot=1|rule=1|mesh=2' --kind real --people 557040-557079 --out rows.csv       # goes on where it stopped

mesh: every triangle cut into so many times so many (1, the mesh of cards #425, #457, #492); firm: both ends of the cloth contacts' solimp (none: MuJoCo's usual 0.9 to 0.95); tol: the solver's tolerance (none: 1e-8); skin=arm: the contact of card #513, which gives way as measured arms do (draft PR 186; it wants half the step: fine=4); skin=shared: the same with card #518's repair (``tools/gown_final/shared.py``; its time constant is two physics steps, 0.005 s with fine=4, 0.01 s without); moist: the gown's friction on the person (none: 0.39; card #511).
"""
import argparse
import csv
import multiprocessing as mp
import os

import numpy as np

os.environ.setdefault('OMP_NUM_THREADS', '1')

from tools.cotton_gown.run import FIELDS as OLD, episode as old, people, settings, table      # noqa: E402

FIELDS = (*OLD, 'sinks_mm', 'deepest_mm')                                # how deep the cloth sinks into the person: by force, the mean over the run; at the deepest place ever (looked at ten times a second)


class Sinks:
    def __init__(self, watch=None):
        self.watch, self.weight, self.sum, self.most = watch, 0.0, 0.0, 0.0

    def __call__(self, t):
        d = t.d
        n, c = d.ncon, d.contact
        i = np.flatnonzero((c.flex[:n] >= 0).any(axis=1) & (t.counts.of[c.geom[:n]].max(axis=1) >= 0) & (c.efc_address[:n] >= 0))
        if len(i):
            f, deep = np.maximum(d.efc_force[c.efc_address[i]], 0), -1000 * c.dist[i]
            self.weight, self.sum, self.most = self.weight + f.sum(), self.sum + (f * deep).sum(), max(self.most, float(deep.max()))
        if self.watch:
            self.watch(t)

    def row(self):
        return dict(sinks_mm=round(self.sum / self.weight, 1) if self.weight else '', deepest_mm=round(self.most, 1))


def episode(job, watch=None):
    way, kind, person = job
    v, watch = settings(way), Sinks(watch)
    from tools.finer_mesh.mesh import use
    use(int(v.get('mesh', 1)), v.get('firm', 0.0), v.get('tol', 0.0), v.get('skin', ''), v.get('moist', 0.0))
    r = old(('|'.join(q for q in way.split('|') if q.split('=')[0] not in ('mesh', 'firm', 'tol', 'skin', 'moist')), kind, person), watch)
    return dict(r, way=way, **watch.row())


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--ways', default='')
    p.add_argument('--kind', default='real')
    p.add_argument('--people')
    p.add_argument('--out')
    p.add_argument('--workers', type=int, default=4)
    a = p.parse_args()
    os.environ.update(ASSISTIVE_FRICTION='true', ASSISTIVE_BODY='real')
    seen = set()
    if os.path.exists(a.out):
        with open(a.out) as f:
            seen = {(r['way'], r['kind'], int(r['person'])) for r in csv.DictReader(f)}
    jobs = [j for n in people(a.people) for w in a.ways.split(';') for j in [(w, a.kind, n)] if j not in seen]
    with open(a.out, 'a', newline='') as f, mp.get_context('spawn').Pool(a.workers, maxtasksperchild=1) as pool:
        out = csv.DictWriter(f, FIELDS)
        if f.tell() == 0:
            out.writeheader()
        for r in pool.imap_unordered(episode, jobs):
            out.writerow(r)
            f.flush()
    table([a.out])


if __name__ == '__main__':
    main()
