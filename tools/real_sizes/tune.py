"""The simple path of card 390 gets the same chance on real body sizes as our scripts had: its own search, once more, with people of real sizes (card 423).

    ASSISTIVE_FRICTION=true python -m tools.real_sizes.tune --task blanket --out practice.csv        # goes on where it stopped

Same ranges, same stages, same used people and same number of runs as tools/classic/search.py; the first setting is card 390's best. The runs go through the one command (--sizes real,
--start today), so the rule is the one of the comparison.
"""
import argparse
import csv
import multiprocessing as mp
import os

os.environ.setdefault('OMP_NUM_THREADS', '1')

import numpy as np                                                                                       # noqa: E402

from tools.classic.search import STAGES, candidates, people_of, score                                    # noqa: E402
from tools.compare.others import ARMS                                                                    # noqa: E402
from tools.compare.run import FIELDS, LOCKED, ROBOTS, SIX, one                                           # noqa: E402


def job(task, name, p):
    if task == 'sleeve on':
        return ROBOTS[p % 5], SIX[p // 5 % 6], name, p
    if task == 'sleeve off':
        return task, ROBOTS[p % 5], ARMS[p // 5 % 4], name, p
    return task, '', ('chest', 'middle', 'lower legs')[p // 7 % 3] if task == 'towel' else '', name, p


def points(task, r):
    return score(dict(r, task=task, place=r['up'] or (9 if task == 'sleeve off' else 0), peak_n=r['peak_n'] or 99, good=int(r['good']))) if r['peak_n'] != '' else 0.0


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('--task', required=True)
    a.add_argument('--workers', type=int, default=4)
    a.add_argument('--out', required=True)
    a = a.parse_args()
    from tools.compare import sizes
    os.environ['ASSISTIVE_BODY'], os.environ['ASSISTIVE_START'] = 'real', 'today'
    sizes.choose(a.task, 'real')
    stages, done, new = STAGES[a.task], 0, not os.path.exists(a.out)
    C, S, R = candidates(a.task, 'follows', stages[0][0]), {}, [] if new else list(csv.DictReader(open(a.out)))
    old = {(r['method'], int(r['person'])): r for r in R}

    def take(r):
        if not r.get('start'):                                              # a sleeve that was not on cannot come off
            S.setdefault(r['method'].partition('|')[2], []).append(points(a.task, r))
    with open(a.out, 'a', newline='') as f, mp.get_context('spawn').Pool(a.workers, maxtasksperchild=12) as pool:
        w = csv.DictWriter(f, FIELDS, restval='', extrasaction='ignore')
        if new:
            w.writeheader()
        for n, more in stages:
            C = sorted(C, key=lambda c: -np.mean(S[c]) if c in S else 0)[:n]
            P = people_of(a.task, done + more)[done:]
            assert not set(P) & set(LOCKED)
            jobs = []
            for p in P:
                for c in C:
                    name = 'follows' + ('|' + c if c else '')
                    take(old[name, p]) if (name, p) in old else jobs.append(job(a.task, name, p))
            for r in pool.imap_unordered(one, jobs, chunksize=4):
                w.writerow(dict(r, task=a.task, sizes='real', body='real')), f.flush()
                take(r)
            done += more
            print('%s: %d settings, %d people so far' % (a.task, len(C), done))
            for c in sorted(C, key=lambda c: -np.mean(S[c]))[:4]:
                print('   score %.3f good %d of %d  %s' % (np.mean(S[c]), sum(s == 1 for s in S[c]), len(S[c]), c or 'as card 390 left it'), flush=True)
    print('BEST', a.task, max(C, key=lambda c: np.mean(S[c])) or 'as card 390 left it', 'runs', sum(m * n for m, n in stages))


if __name__ == '__main__':
    main()
