"""Chooses the numbers of one simple controller on used people, by halving (card 390).

    ASSISTIVE_FRICTION=true python -m tools.classic.search --task blanket --method follows --out results/practice_blanket_follows.csv

Many settings meet a few people, the best quarter meets more, the best two still more. The same rule for every method; never more than 300 runs. 'gives way' keeps the path chosen for 'follows' and
chooses only its spring, damper and dead zone.
"""
import argparse
import csv
import multiprocessing as mp
import os

os.environ.setdefault('OMP_NUM_THREADS', '1')

import numpy as np                                                                                       # noqa: E402

from tools.classic.numbers import numbers                                                                # noqa: E402
from tools.classic.run import BODY, FIELDS, one                                                          # noqa: E402

RANGE = {
    'sleeve on': dict(speed=(0.03, 0.10), front=(0.0, 0.06), past=(0.0, 0.18), higher=(-0.02, 0.08), end=(0.65, 1.15)),
    'sleeve off': dict(cuff=(0, 1), speed=(0.04, 0.15), over=(0.03, 0.10), high=(0.0, 0.08)),
    'blanket': dict(speed=(0.06, 0.20), taut=(0.0, 0.08), lay=(0.08, 0.35), spread=(0.0, 0.06), above=(0.05, 0.20), before=(-0.08, 0.10)),
    'towel': dict(speed=(0.06, 0.20), taut=(0.0, 0.10), lay=(0.08, 0.35), spread=(0.0, 0.06), above=(0.05, 0.20), before=(-0.08, 0.08), chin=(0.02, 0.10)),
    'bib': dict(speed=(0.06, 0.15), beside=(0.10, 0.18), high=(0.04, 0.12), behind=(0.06, 0.14), down=(0.0, 0.04)),
}
SOFT = dict(stiff=(40.0, 600.0), slow=(0.1, 1.0), dead=(0.0, 3.0))
STAGES = {'sleeve on': ((16, 10), (4, 15), (2, 20)), 'sleeve off': ((14, 10), (4, 14), (2, 20)), 'bib': ((12, 6), (4, 12), (2, 24)), 'blanket': ((12, 7), (4, 14), (2, 21)), 'towel': ((14, 7), (4, 14), (2, 21))}
SOFT_STAGES = {'sleeve on': ((8, 10), (3, 15), (2, 20)), 'sleeve off': ((8, 10), (3, 14), (2, 20)), 'bib': ((8, 6), (3, 12), (2, 24)), 'blanket': ((8, 7), (3, 14), (2, 21)), 'towel': ((8, 7), (3, 14), (2, 21))}      # three numbers only, on top of the path's runs


def people_of(task, n):
    """The first ``n`` used people of this task, in an order in which robots and postures come up evenly."""
    if task == 'sleeve on':
        return [446000 + 30 * (k // 30) + (6 * k) % 30 + k % 30 // 5 for k in range(n)]
    if task == 'towel':
        return [4000 + 21 * (k // 21) + 8 * k % 21 for k in range(n)]
    return [{'sleeve off': 421004, 'bib': 2000, 'blanket': 3100}[task] + k for k in range(n)]


def score(r):
    """1 for a good run; else up to 0.6 for cloth that is part of the way, less for force over the limit."""
    if int(r['good']) or r['peak_n'] in ('', None):
        return float(r['good'])
    far = 1 - float(r['place']) / 9 if r['task'] == 'sleeve off' else float(r['place']) / (0.6 if r['task'] == 'sleeve on' else 0.9)
    return 0.6 * float(np.clip(far, 0, 1)) * (not r['error']) - 0.4 * float(np.clip((float(r['peak_n']) - 10) / 20, 0, 1))


def candidates(task, method, n):
    """The first setting is the one written by hand; the others fill the ranges evenly."""
    R, rng = SOFT if method == 'gives way' else RANGE[task], np.random.default_rng([390, len(task), len(method)])
    X = np.array([(rng.permutation(n - 1) + rng.random(n - 1)) / (n - 1) for _ in R]).T
    out = ['']
    for x in X:
        v = {k: lo * (hi / lo) ** q if k in ('stiff', 'slow') else float(round(q)) if k == 'cuff' else lo + q * (hi - lo) for (k, (lo, hi)), q in zip(R.items(), x)}
        out.append('|'.join('%s=%.3g' % k for k in v.items()))
    return out


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('--task', required=True)
    a.add_argument('--method', required=True)
    a.add_argument('--workers', type=int, default=4)
    a.add_argument('--out', required=True)
    a = a.parse_args()
    os.environ['ASSISTIVE_BODY'], os.environ['ASSISTIVE_FRICTION'] = BODY[a.task], 'true'
    stages = (SOFT_STAGES if a.method == 'gives way' else STAGES)[a.task]
    C, S, done = candidates(a.task, a.method, stages[0][0]), {}, 0
    with open(a.out, 'x', newline='') as f, mp.get_context('spawn').Pool(a.workers, maxtasksperchild=12) as pool:
        w = csv.DictWriter(f, FIELDS, restval='', extrasaction='ignore')
        w.writeheader()
        for n, more in stages:
            C = sorted(C, key=lambda c: -np.mean(S[c]) if c in S else 0)[:n]
            P = people_of(a.task, done + more)[done:]
            jobs = sorted(((a.task, a.method + ('|' + c if c else ''), p) for c in C for p in P), key=lambda j: (j[2] % 5, j[2]) if a.task.startswith('sleeve') else j[2])
            for r in pool.imap_unordered(one, jobs, chunksize=2):
                w.writerow(r)
                f.flush()
                if int(r['counts']):
                    S.setdefault(r['method'].partition('|')[2], []).append(score(r))
            done += more
            print('%s, %s: %d settings, %d people so far' % (a.task, a.method, len(C), done))
            for c in sorted(C, key=lambda c: -np.mean(S[c]))[:5]:
                print('   score %.3f good %d of %d  %s' % (np.mean(S[c]), sum(s == 1 for s in S[c]), len(S[c]), c or 'by hand'), flush=True)
    best = max(C, key=lambda c: np.mean(S[c]))
    print('BEST', a.task, a.method, numbers(a.task, a.method, best), 'runs', sum(m * n for m, n in stages))


if __name__ == '__main__':
    main()
