"""Records the scripts' runs that the learned methods copy (hub card 393). Goes on where it stopped.

    export ASSISTIVE_FRICTION=true ASSISTIVE_BODY=real        # for the sleeve without ASSISTIVE_BODY
    python tools/friction/friction.py cone=1,impratio=100 tools.diffusion.record --task towel --out DIR --people 460000-460899 --workers 4

One file for 30 people: what the robots sense and what the script orders in every step, the same as in tools/compare. In every second block of runs the script is pushed off its way by noise
and says how it comes back (the numbers of tools/compare/learn.py and two_hands.py). Bad runs are kept in the count and marked; nobody learns from them.
"""
import argparse
import multiprocessing as mp
import os
import time
from pathlib import Path

os.environ.setdefault('OMP_NUM_THREADS', '1')

import numpy as np                                                                                       # noqa: E402

TOWEL = ('towel chest', 'towel middle', 'towel lower legs')


def one(job):
    if job['pair'].startswith('towel'):
        from tools.compare.two_hands import rollout
        r = rollout(job)
        return dict(r, A=r.get('Y'), good=int(r['good']))
    from tools.compare.learn import ok, rollout
    r = rollout(job)
    A = np.concatenate([r['P'], r['H'][:, 3:4]], 1) if 'P' in r else None        # what the script wants of the hand before its own arm goes aside, and how far the hand is behind (dm)
    return dict(r, A=A, good=int(ok(r)))


def several(jobs):
    return [one(j) for j in jobs]


def jobs_of(task, people):
    if task == 'towel':
        return [[dict(pair=t, person=p, teach=True, hold=4, noise=0.08 if p % 2 else 0.0)] for p in people for t in TOWEL]
    from tools.compare.learn import by_scene, people as each
    return by_scene([dict(j, noise=0.15 if (j['person'] // 30) % 2 else 0.0) for p in people for j in each(p, 1, teach=True, beta=1.0)], 4)


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('--task', choices=('towel', 'sleeve on'), required=True)
    a.add_argument('--out', required=True)
    a.add_argument('--people', required=True)
    a.add_argument('--workers', type=int, default=4)
    a = a.parse_args()
    lo, hi = map(int, a.people.split('-'))
    assert hi < 500000, 'only used people'
    Path(a.out).mkdir(parents=True, exist_ok=True)
    with mp.get_context('spawn').Pool(a.workers, maxtasksperchild=40) as pool:
        for first in range(lo, hi + 1, 30):
            f = Path(a.out, 'runs_%d.npz' % first)
            if f.exists():
                continue
            t, people = time.time(), range(first, min(first + 30, hi + 1))
            rows = sorted((r for some in pool.imap_unordered(several, jobs_of(a.task, people)) for r in some), key=lambda r: (r['person'], r['pair']))
            keep = {'pair': np.array([r['pair'] for r in rows]), 'person': np.array([r['person'] for r in rows]), 'good': np.array([r['good'] for r in rows]), 'error': np.array([r['error'] for r in rows])}
            for i, r in enumerate(rows):
                if r['good']:
                    keep['X_%d' % i], keep['A_%d' % i] = r['X'], r['A']
            np.savez(str(f) + '.part.npz', **keep)
            os.replace(str(f) + '.part.npz', f)
            print('%d: good %d of %d, errors %d, %.0f s' % (first, keep['good'].sum(), len(rows), sum(bool(r['error']) for r in rows), time.time() - t), flush=True)


if __name__ == '__main__':
    main()
