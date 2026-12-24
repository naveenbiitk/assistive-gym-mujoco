"""Tables of card 393 from the rows of the common command.

    python -m tools.diffusion.table rows.csv ...

Networks are called task_kind_runs_sSEED.npz: trainings of one kind stand on one line, with each training's rate. Differences: the same people for both; 95 % range from drawing people anew 10,000 times
(a person counts with all their runs, so that three places of the towel and three trainings are not taken for independent).
"""
import csv
import re
import sys
from collections import defaultdict

import numpy as np


def name_of(method):
    m = re.search(r'([^/=]+)_s(\d+)\.npz(.*)$', method)
    return (m[1] + m[3], int(m[2])) if m else (method, 0)


def load(paths):
    R = [r for p in paths for r in csv.DictReader(open(p))]
    seen, out = set(), []
    for r in R:                                                          # a run that was made twice counts once
        k = r['task'], r['cond'] if r['task'] == 'towel' else '', r['person'], r['method']
        if k not in seen:
            seen.add(k)
            out.append(dict(r, arm=name_of(r['method'])[0], seed=name_of(r['method'])[1], good=int(r['good']), over=float(r['peak_n'] or 0) > 10, good15=int(good15(r)), peak=float(r['peak_n'] or 0)))
    return out


def good15(r):
    """The same run counted with 15 N. The sleeve: from its place and the force. The towel: its rows do not say how much of the head was covered, so a run over 10 N counts when the rest is right: at most so many."""
    if int(r['good']):
        return True
    return not r['error'] and 10 < float(r['peak_n'] or 0) <= 15 and float(r['up'] or 0) >= (0.9 if r['task'] == 'towel' else 0.6)


def by_person(R, arm, what='good'):
    d = defaultdict(list)
    for r in R:
        if r['arm'] == arm:
            d[r['person']].append(r[what])
    return {p: float(np.mean(v)) for p, v in d.items()}


def apart(R, a, b, what='good', draws=10000):
    """``a`` minus ``b`` in points, with its 95 % range."""
    A, B = by_person(R, a, what), by_person(R, b, what)
    d = np.array([A[p] - B[p] for p in sorted(A) if p in B])
    m = d[np.random.default_rng(0).integers(len(d), size=(draws, len(d)))].mean(1)
    return 100 * d.mean(), *(100 * np.percentile(m, (2.5, 97.5))), len(d)


def show(R, task):
    T = [r for r in R if r['task'] == task]
    arms = sorted({r['arm'] for r in T}, key=lambda a: -np.mean([r['good'] for r in T if r['arm'] == a]))
    print('\n%s, body: %s, %d people' % (task, ', '.join({r['body'] for r in T}), len({r['person'] for r in T})))
    print('| Method | Good, 10 N | %s | Each training | Over 10 N | Peak force, median / 95 %% (N) | Against the script (points) |\n|---|---:|---:|---|---:|---:|---|' % ('15 N, at most' if task == 'towel' else '15 N'))
    for a in arms:
        S = [r for r in T if r['arm'] == a]
        each = ['%d' % round(100 * np.mean([r['good'] for r in S if r['seed'] == s])) for s in sorted({r['seed'] for r in S})]
        peak = [r['peak'] for r in S if not r['error']]
        against = '%+.1f (%+.1f to %+.1f)' % apart(T, a, 'script')[:3] if a != 'script' and 'script' in arms else ''
        print('| %s | %.1f %% (%d of %d) | %.1f %% (%d) | %s | %.1f %% (%d) | %.1f / %.1f | %s |' % (a, 100 * np.mean([r['good'] for r in S]), sum(r['good'] for r in S), len(S), 100 * np.mean([r['good15'] for r in S]), sum(r['good15'] for r in S), ', '.join(each) if len(each) > 1 else '',
                                                                              100 * np.mean([r['over'] for r in S]), sum(r['over'] for r in S), np.median(peak), np.percentile(peak, 95), against))
    key = 'cond' if task == 'towel' else 'robot'
    kinds = sorted({r[key] for r in T})
    print('\n| Good by %s | %s |\n|---|%s' % ('place' if task == 'towel' else 'robot', ' | '.join(kinds), '---:|' * len(kinds)))
    for a in arms:
        print('| %s | %s |' % (a, ' | '.join('%.0f %%' % (100 * np.mean([r['good'] for r in T if r['arm'] == a and r[key] == k])) for k in kinds)))
    pairs = [(a, b) for a in arms for b in arms if a.startswith(task.split()[0]) and '_diffusion_' in a and '_copy_' in b and re.search(r'_(\d+|all)', a)[1] == re.search(r'_(\d+|all)', b)[1]]
    for a, b in pairs:
        print('%s minus %s: %+.1f points (%+.1f to %+.1f), %d people' % (a, b, *apart(T, a, b)))
    for a, b in pairs:
        print('the same, over 10 N: %+.1f points (%+.1f to %+.1f)' % apart(T, a, b, 'over')[:3])
    print('errors:', sum(bool(r['error']) for r in T))


if __name__ == '__main__':
    R = load(sys.argv[1:])
    for task in dict.fromkeys(r['task'] for r in R):
        show(R, task)
