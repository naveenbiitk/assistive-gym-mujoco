"""Random search for the bib's shape and the hands' path on practice people: a way that does badly on the first people is dropped early.

    python -m tools.bib_place.search --ways 300 --people 0,4,1,7,2,5,3,9 --workers 10 --out search.csv
"""
import argparse
import csv
import multiprocessing as mp
import os

os.environ.setdefault('OMP_NUM_THREADS', '1')

import numpy as np                                                                                       # noqa: E402

from tools.bib_place.run import episode, good, people_of                                                 # noqa: E402


def draw(rng):
    pick = lambda *a: a[int(rng.integers(len(a)))]                                                       # noqa: E731
    w = dict(width=pick(0.3, 0.4, 0.5), panel=pick(0.4, 0.45), straps=pick(0.3, 0.35, 0.4, 0.45, 0.5, 0.55), neck=pick(0.075, 0.1), mass=None, weights=pick(0.06, 0.1, 0.15, 0.2, 0.3), inner=pick(0, 1),
             above=round(rng.uniform(0.03, 0.1), 3), behind=round(rng.uniform(0.15, 0.42), 3), apart=round(rng.uniform(0.09, 0.18), 3), lower=round(rng.uniform(-0.15, 0.05), 3), collar=pick(None, 0.0, 0.03, 0.06),
             speed=pick(0.1, 0.15), rod=pick((0.2, 0.13), (0.2, 0.18)))
    if w['neck'] + 0.05 * (1 + w['inner']) > w['width'] / 2 + 0.01:
        return draw(rng)
    return w


def worth(job):
    k, way, people = job
    name, rows = 'dot|' + '|'.join('%s=%r' % i for i in way.items()), []
    for n, p in enumerate(people):
        rows.append(episode((p, name)))
        got = [0.0 if r['error'] else r['cover_min'] for r in rows]
        if n in (0, 1) and max(got) < 0.5 or n >= 2 and np.mean(got) < 0.6:
            break
    n = len(rows)
    ok = [r for r in rows if not r['error']]
    return dict(way=name, people=n, good=sum(map(good, rows)), cover=round(sum(got) / len(people), 3), stopped=n - len(ok), neck=sum(r['neck_n'] > 0.1 for r in ok), over12=sum(r['cloth_n'] > 12 for r in ok), covers=' '.join('%.2f' % g for g in got))


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('--ways', type=int, default=100)
    a.add_argument('--people', default='0,4,1,7,2,5,3,9')
    a.add_argument('--seed', type=int, default=0)
    a.add_argument('--workers', type=int, default=1)
    a.add_argument('--out', required=True)
    a = a.parse_args()
    rng, people = np.random.default_rng([3230, a.seed]), people_of(a.people)
    jobs = [(k, draw(rng), people) for k in range(a.ways)]
    with open(a.out, 'x', newline='') as f, mp.get_context('spawn').Pool(a.workers, maxtasksperchild=10) as pool:
        w = None
        for r in pool.imap_unordered(worth, jobs):
            w = w or csv.DictWriter(f, r)
            if f.tell() == 0:
                w.writeheader()
            w.writerow(r)
            f.flush()


if __name__ == '__main__':
    main()
