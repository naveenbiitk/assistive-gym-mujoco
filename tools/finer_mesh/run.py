"""The cotton gown on people, on finer meshes (hub card #508): ``tools/cotton_gown/run.py`` with two more numbers in a way.

    python -m tools.finer_mesh.run --ways 'robot=1|rule=1|mesh=2' --kind real --people 557040-557079 --out rows.csv       # goes on where it stopped

mesh: every triangle cut into so many times so many (1, the mesh of cards #425, #457, #492); firm: both ends of the cloth contacts' solimp (none: MuJoCo's usual 0.9 to 0.95).
"""
import argparse
import csv
import multiprocessing as mp
import os

os.environ.setdefault('OMP_NUM_THREADS', '1')

from tools.cotton_gown.run import FIELDS, episode as old, people, settings, table      # noqa: E402


def episode(job, watch=None):
    way, kind, person = job
    v = settings(way)
    from tools.finer_mesh.mesh import use
    use(int(v.get('mesh', 1)), v.get('firm', 0.0))
    r = old(('|'.join(q for q in way.split('|') if q.split('=')[0] not in ('mesh', 'firm')), kind, person), watch)
    return dict(r, way=way)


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
