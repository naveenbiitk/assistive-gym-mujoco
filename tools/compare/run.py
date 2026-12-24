"""One command for the cloth tasks and every method (card 389).

    python tools/friction/friction.py cone=1,impratio=100 tools.compare.run --task "sleeve on" --methods "nothing;straight;script" --people 446000-446059 --workers 8 --out rows.csv
    python -m tools.compare.run --summarize rows.csv

Real sizes of US adults instead of the usual body, for every task and method (card 423, tools/compare/sizes.py): --sizes real
Sleeve off with today's script to put the sleeve on: --start today. A file that exists is gone on with: only the missing runs are made.

Each person once with every method; robots and kinds of arm in turn, so every method meets the same scenes. Good: the task's own rule, with at most 10 N on the person in every task; beside it the
same runs with at most 15 N (``good15``; Naveen, 24 December: the paper shows both).
"""
import argparse
import csv
import math
import multiprocessing as mp
import os
import time
from collections import Counter

os.environ.setdefault('OMP_NUM_THREADS', '1')

from tools.dressing_path.run import ROBOTS, SIX                                                          # noqa: E402

FIELDS = ('task', 'robot', 'cond', 'method', 'person', 'good', 'good15', 'up', 'peak_n', 'steps', 'error', 'cloth_n', 'robot_n', 'gender', 'arm_mm', 'at', 'start', 'body', 'sizes', 'more', 'step', 'percentile', 'arm_cm', 'waist_cm', 'seconds')
LOCKED = range(500000, 500300)                                          # for the one final test of all methods


def one(job):
    from tools.compare import others, sizes, sleeve
    t = time.time()
    sizes.finer(os.environ.get('ASSISTIVE_STEP'))
    if job[0] in others.TASKS:
        r = others.episode(job)
    elif job[2] == others.CAMERA:
        from tools.by_sight.sleeve import episode
        r = dict(episode((*job[:2], 'camera', job[3])), method=job[2])
    else:
        r = sleeve.episode(job)
    return dict(r, **sizes.about(r['person'], r.get('gender')), seconds=round(time.time() - t))


def several(jobs):
    return [one(j) for j in jobs]


def jobs_of(task, methods, people):
    if task != 'sleeve on':
        from tools.compare.others import jobs
        return [[j] for j in jobs(task, methods, people)]
    scenes = {}
    for p in people:                                                    # the robot changes with every person, the arm with every five: all 30 pairs come up
        scenes.setdefault((ROBOTS[p % 5], SIX[p // 5 % 6]), []).append(p)
    J = [[(*s, m, p) for p in P for m in methods] for s, P in scenes.items()]
    return [j[i:i + 12] for j in J for i in range(0, len(j), 12)]


def sign(b, w):
    n = b + w
    return min(1.0, 2 * sum(math.comb(n, i) for i in range(min(b, w) + 1)) / 2 ** n) if n else 1.0


def summarize(path, against='script'):
    with open(path) as f:
        R = [r for r in csv.DictReader(f)]
    for task in dict.fromkeys(r['task'] for r in R):
        T = [r for r in R if r['task'] == task and not r['start']]      # a sleeve that was not on cannot come off
        key = lambda r: (r['person'], r['cond'] if task == 'towel' else '')                              # noqa: E731
        G = {(r['method'], key(r)): int(r['good']) for r in T}
        names = sorted({r['method'] for r in T}, key=lambda m: -sum(int(r['good']) for r in T if r['method'] == m))
        print('%s, body: %s' % (task, ', '.join({r['body'] for r in T})))
        for m in names:
            S = [r for r in T if r['method'] == m]
            n, P = sum(int(r['good']) for r in S), [key(r) for r in S if (against, key(r)) in G]
            b, w = (sum(G[m, p] > G[against, p] for p in P), sum(G[m, p] < G[against, p] for p in P))
            by = {b: [int(r['good']) for r in S if (r['robot'] or r['cond']) == b] for b in sorted({r['robot'] or r['cond'] for r in S})}
            more = [int(r['good15']) for r in S if r.get('good15')]                                      # rows from before 24 December do not have it
            print('  %-28s good %3.0f %% (%d of %d) | with 15 N %s | over 10 N %d, errors %d | against %s: better %d, worse %d, p = %.2g | %s' % (
                m, 100 * n / len(S), n, len(S), '%.0f %% (%d of %d)' % (100 * sum(more) / len(more), sum(more), len(more)) if more else '-', sum(float(r['peak_n'] or 0) > 10 for r in S), sum(bool(r['error']) for r in S), against, b, w, sign(b, w), ', '.join('%s %d/%d' % (k, sum(v), len(v)) for k, v in by.items())))


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('--task', default='sleeve on')
    a.add_argument('--methods', default='nothing;straight;script')
    a.add_argument('--people')
    a.add_argument('--final', action='store_true', help='the one final test: only this may run people 500000 to 500299')
    a.add_argument('--workers', type=int, default=8)
    a.add_argument('--sizes', default='usual', choices=('usual', 'real'), help='real: every part of the body as thick as US adults have it')
    a.add_argument('--start', default='', choices=('', 'today'), help='sleeve off: who puts the sleeve on')
    a.add_argument('--more', default='', help="bib, blanket, towel: put behind the text of every way, e.g. 'density=0.2'; sleeve on: only 'wrong=0.04', every method is told the arm this far off (m), from the same start")
    a.add_argument('--step', default='', help='the physics step in seconds, in place of 0.01 (bib 0.005); a check, not for comparisons')
    a.add_argument('--conds', default='', help='towel: only these parts of the body')
    a.add_argument('--out')
    a.add_argument('--summarize')
    a = a.parse_args()
    if a.summarize:
        return summarize(a.summarize)
    lo, hi = map(int, a.people.split('-'))
    people = range(lo, hi + 1)
    assert a.final or not (lo <= LOCKED[-1] and hi >= LOCKED[0]), 'these people are locked for the final test'
    from tools.compare import sizes
    sizes.choose(a.task, a.sizes)
    os.environ['ASSISTIVE_START'], os.environ['ASSISTIVE_MORE'], os.environ['ASSISTIVE_STEP'] = a.start, '|' + a.more if a.more else '', a.step
    assert a.task != 'sleeve on' or not a.more or a.more.startswith('wrong=') and not any(m.startswith(('follows', 'fixed', 'gives way')) for m in a.methods.split(';')), 'sleeve on: only wrong=, and not for the simple controllers'
    os.environ['ASSISTIVE_WRONG'] = a.more[6:] if a.task == 'sleeve on' else ''
    done, new = set(), not os.path.exists(a.out)
    if not new:
        with open(a.out) as f:
            R = list(csv.DictReader(f))
        assert all((r['task'], r['sizes'], r['more'], r['step']) == (a.task, a.sizes, a.more, a.step) for r in R), 'the rows in this file are of something else'
        done = {(r['method'], int(r['person']), r['cond'] if a.task == 'towel' else '') for r in R}
    key = lambda j: (j[2], j[3], '') if a.task == 'sleeve on' else (j[3], j[4], j[2] if a.task == 'towel' else '')      # noqa: E731
    J = [[j for j in some if key(j) not in done and (not a.conds or j[2] in a.conds.split(';'))] for some in jobs_of(a.task, a.methods.split(';'), people)]
    if a.sizes == 'real' and a.task.startswith('sleeve'):               # every person is a scene of their own: all methods of a person together
        G = {}
        for j in (j for some in J for j in some):
            G.setdefault(j[-1], []).append(j)
        J = list(G.values())
    with open(a.out, 'a', newline='') as f, mp.get_context('spawn').Pool(a.workers, maxtasksperchild=20 if a.sizes == 'usual' else 6) as pool:
        w = csv.DictWriter(f, FIELDS, restval='')
        if new:
            w.writeheader()
        for some in pool.imap_unordered(several, [j for j in J if j]):
            w.writerows(dict({k: v for k, v in r.items() if k in FIELDS}, task=a.task, body=os.environ.get('ASSISTIVE_BODY', '') or 'tubes', sizes=a.sizes, more=a.more, step=a.step) for r in some)
            f.flush()
    summarize(a.out)


if __name__ == '__main__':
    main()
