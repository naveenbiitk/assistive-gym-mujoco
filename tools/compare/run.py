"""One command for the cloth tasks and every method (card 389).

    python tools/friction/friction.py cone=1,impratio=100 tools.compare.run --task "sleeve on" --methods "nothing;straight;script" --people 446000-446059 --workers 8 --out rows.csv
    python -m tools.compare.run --summarize rows.csv

Each person once with every method; robots and kinds of arm in turn, so every method meets the same scenes. Good: the task's own rule, with at most 10 N on the person in every task.
"""
import argparse
import csv
import math
import multiprocessing as mp
import os
from collections import Counter

os.environ.setdefault('OMP_NUM_THREADS', '1')

from tools.dressing_path.run import ROBOTS, SIX                                                          # noqa: E402

FIELDS = ('task', 'robot', 'cond', 'method', 'person', 'good', 'up', 'peak_n', 'steps', 'error', 'cloth_n', 'robot_n', 'gender', 'arm_mm', 'at')
LOCKED = range(500000, 500300)                                          # for the one final test of all methods


def several(jobs):
    from tools.compare.sleeve import episode
    return [episode(j) for j in jobs]


def jobs_of(task, methods, people):
    assert task == 'sleeve on', 'not yet: ' + task
    scenes = {}
    for p in people:                                                    # the robot changes with every person, the arm with every five: all 30 pairs come up
        scenes.setdefault((ROBOTS[p % 5], SIX[p // 5 % 6]), []).append(p)
    J = [[(*s, m, p) for p in P for m in methods] for s, P in scenes.items()]
    return [j[i:i + 12] for j in J for i in range(0, len(j), 12)]


def sign(b, w):
    n = b + w
    return min(1.0, 2 * sum(math.comb(n, i) for i in range(min(b, w) + 1)) / 2 ** n) if n else 1.0


def summarize(path, against=None):
    with open(path) as f:
        R = list(csv.DictReader(f))
    names = sorted({r['method'] for r in R}, key=lambda m: -sum(int(r['good']) for r in R if r['method'] == m))
    G = {(r['method'], r['person']): int(r['good']) for r in R}
    against = against or ('script' if 'script' in names else names[0])
    for m in names:
        S = [r for r in R if r['method'] == m]
        n, P = sum(int(r['good']) for r in S), [r['person'] for r in S if (against, r['person']) in G]
        b, w = (sum(G[m, p] > G[against, p] for p in P), sum(G[m, p] < G[against, p] for p in P))
        print('%-28s good %3.0f %% (%d of %d) | over 10 N %d, not up %d, errors %d | against %s: better %d, worse %d, p = %.2g | %s' % (
            m, 100 * n / len(S), n, len(S), sum(float(r['peak_n']) > 10 for r in S if not r['error']), sum(float(r['up']) < 0.6 for r in S if not r['error']), sum(bool(r['error']) for r in S), against, b, w, sign(b, w),
            ' '.join('%s %d/%d' % (k, v, sum(r['robot'] == k for r in S)) for k, v in sorted(Counter({b: sum(int(r['good']) for r in S if r['robot'] == b) for b in {r['robot'] for r in S}}).items()))))


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('--task', default='sleeve on')
    a.add_argument('--methods', default='nothing;straight;script')
    a.add_argument('--people')
    a.add_argument('--final', action='store_true', help='the one final test: only this may run people 500000 to 500299')
    a.add_argument('--workers', type=int, default=8)
    a.add_argument('--out')
    a.add_argument('--summarize')
    a = a.parse_args()
    if a.summarize:
        return summarize(a.summarize)
    lo, hi = map(int, a.people.split('-'))
    people = range(lo, hi + 1)
    assert a.final or not (lo <= LOCKED[-1] and hi >= LOCKED[0]), 'these people are locked for the final test'
    with open(a.out, 'x', newline='') as f, mp.get_context('spawn').Pool(a.workers, maxtasksperchild=20) as pool:
        w = csv.DictWriter(f, FIELDS, restval='')
        w.writeheader()
        for some in pool.imap_unordered(several, jobs_of(a.task, a.methods.split(';'), people)):
            w.writerows(dict(r, task=a.task) for r in some)
            f.flush()
    summarize(a.out)


if __name__ == '__main__':
    main()
