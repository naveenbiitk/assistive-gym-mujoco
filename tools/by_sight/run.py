"""Sleeve and blanket: told exactly, told 2 cm wrong, or seen by the robot's own camera, on the same people (card 394).

    MUJOCO_GL=egl ASSISTIVE_FRICTION=true python tools/friction/friction.py cone=1,impratio=100 tools.by_sight.run --task "sleeve on" --people 446000-446029 --workers 4 --out rows.csv
    python -m tools.by_sight.run --summarize rows.csv

For the blanket put ASSISTIVE_BODY=real before it. A file that exists is gone on with: only the missing runs are made.
"""
import argparse
import csv
import multiprocessing as mp
import os

os.environ.setdefault('OMP_NUM_THREADS', '1')

import numpy as np                                                                                       # noqa: E402

from tools.compare.run import FIELDS as COMMON, LOCKED, sign                                             # noqa: E402

TASKS = {'sleeve on': 'tools.by_sight.sleeve', 'blanket': 'tools.by_sight.blanket'}
WAYS = {'sleeve on': 'script, exact arm;script;camera;camera, one look', 'blanket': 'script, exact;script;camera'}


def fields(task):
    import importlib
    return (*COMMON, *importlib.import_module(TASKS[task]).FIELDS)


def several(jobs):
    import importlib
    return [dict(importlib.import_module(TASKS[t]).episode(j), task=t) for t, j in jobs]


def jobs_of(task, ways, people):
    from tools.dressing_path.run import ROBOTS, SIX
    return [[(task, (ROBOTS[p % 5], SIX[p // 5 % 6], w, p) if task == 'sleeve on' else ('', '', w, p)) for w in ways] for p in people]


def num(r, k):
    return float(r[k]) if r.get(k) not in (None, '', 'nan') else np.nan


def summarize(path):
    with open(path) as f:
        R = list(csv.DictReader(f))
    for task in dict.fromkeys(r['task'] for r in R):
        T = [r for r in R if r['task'] == task]
        G = {(r['method'], r['person']): r for r in T}
        ways = list(dict.fromkeys(r['method'] for r in T))
        ways = sorted(ways, key=lambda w: (WAYS[task].split(';') + ways).index(w))
        print('%s, body: %s' % (task, ', '.join(sorted({r['body'] for r in T}))))
        for w in ways:
            S = [r for r in T if r['method'] == w]
            n, F = sum(int(r['good']) for r in S), np.array([num(r, 'peak_n') for r in S if not r['error']])
            F = F if len(F) else np.zeros(1)
            print('  %-24s good %3.0f %% (%d of %d) | highest force median %.1f, 90 %% %.1f, most %.1f N, over 10 N %d | errors %d' % (
                w, 100 * n / len(S), n, len(S), np.median(F), np.quantile(F, 0.9), F.max(), (F > 10).sum(), sum(bool(r['error']) for r in S)), end='')
            for o in ways[:ways.index(w)]:
                P = [r['person'] for r in S if (o, r['person']) in G]
                b, c = (sum(int(G[x, p]['good']) > int(G[y, p]['good']) for p in P) for x, y in ((w, o), (o, w)))
                print(' | against %s: %d better, %d worse, p = %.2g' % (o, b, c, sign(b, c)), end='')
            print()
            for by in ('robot', 'cond'):
                v = {k: [int(r['good']) for r in S if r[by] == k] for k in sorted({r[by] for r in S}) if k}
                if v:
                    print('      ' + ', '.join('%s %d/%d' % (k, sum(x), len(x)) for k, x in v.items()))


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('--task', default='sleeve on', choices=TASKS)
    a.add_argument('--ways')
    a.add_argument('--people')
    a.add_argument('--workers', type=int, default=4)
    a.add_argument('--out')
    a.add_argument('--summarize', nargs='+')
    a = a.parse_args()
    if a.summarize:
        return [summarize(p) for p in a.summarize]
    lo, hi = map(int, (a.people + '-' + a.people).split('-')[:2])
    assert not (lo <= LOCKED[-1] and hi >= LOCKED[0]), 'these people are locked for the final test'
    done, F = set(), fields(a.task)
    if os.path.exists(a.out):
        with open(a.out) as f:
            done = {(r['method'], int(r['person'])) for r in csv.DictReader(f)}
    jobs = [[j for j in J if (j[1][2], j[1][3]) not in done] for J in jobs_of(a.task, (a.ways or WAYS[a.task]).split(';'), range(lo, hi + 1))]
    jobs = sorted((j for j in jobs if j), key=lambda j: j[0][1][:2])                                    # the same scene together: a worker keeps it
    with open(a.out, 'a', newline='') as f, mp.get_context('spawn').Pool(a.workers, maxtasksperchild=10) as pool:
        w = csv.DictWriter(f, F, restval='', extrasaction='ignore')
        if not done:
            w.writeheader()
        for some in pool.imap_unordered(several, jobs):
            w.writerows(dict(r, body=os.environ.get('ASSISTIVE_BODY', '') or 'tubes') for r in some)
            f.flush()
    summarize(a.out)


if __name__ == '__main__':
    main()
