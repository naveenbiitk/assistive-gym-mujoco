"""Classic control on the five cloth tasks, with a floor and a ceiling (card 390).

    ASSISTIVE_FRICTION=true python -m tools.classic.run --task "sleeve on" --people 446000-446029 --out rows.csv
    python -m tools.classic.run --summarize rows.csv

Methods: 'nothing' (the floor), 'fixed' (one path for everybody), 'follows' (the path follows the measured body), 'gives way' (the same path, a hand that yields to the cloth: admittance
control), 'script' (our best script), 'ideal' (ideal hands that know everything: the ceiling, not a method). 'follows|speed=0.08': another number, for practice.
Good: the task's own rule, with at most 10 N on the person.
"""
import argparse
import csv
import multiprocessing as mp
import os
import time

os.environ.setdefault('OMP_NUM_THREADS', '1')

from assistive_mujoco import closed                                                                     # noqa: E402

METHODS = ('nothing', 'fixed', 'follows', 'gives way', 'script', 'ideal')
TASKS = ('sleeve on', 'sleeve off', 'bib', 'blanket', 'towel')
FIELDS = ('task', 'method', 'person', 'scene', 'good', 'done', 'peak_n', 'cloth_n', 'robot_n', 'place', 'steps', 'error', 'counts', 'good20', 'neck_n', 'face', 'before_n', 'on_n', 'gender', 'body', 'seconds')
BODY = {'sleeve on': 'tubes', 'sleeve off': 'tubes', 'bib': 'real', 'blanket': 'real', 'towel': 'real'}      # real: legs, feet and seat of a real shape, where the task touches them
LOCKED, TEST = frozenset(p for lo, hi in closed.PEOPLE for p in range(lo, hi + 1)), range(510000, 510100)


def one(job):
    task, method, person = job
    name, _, change = method.partition('|')
    assert name in (*METHODS, 'follows, looks') and os.environ.get('ASSISTIVE_FRICTION') == 'true' and os.environ.get('ASSISTIVE_BODY') == BODY[task]
    t, row = time.time(), dict(task=task, method=method, person=person, counts=1, body=BODY[task])
    from tools.dressing_path.run import ROBOTS, SIX
    try:
        if task == 'sleeve on':
            from tools.classic.sleeves import sleeve_on
            r = sleeve_on(name, person, change, ROBOTS[person % 5], SIX[person // 5 % 6])
        elif task == 'sleeve off':
            from tools.classic.sleeves import sleeve_off
            from tools.sleeve_off.run import ARMS
            r = sleeve_off(name, person, change, ROBOTS[person % 5], list(ARMS)[person % 4])
        else:
            from tools.classic.beds import episode
            r = episode(task, name, person, change)
    except Exception as x:                                                                               # noqa: BLE001
        r = dict(error='%s: %s' % (type(x).__name__, str(x)[:120]), good=0, done=0, peak_n='')
    return dict(row, **r, seconds=round(time.time() - t))


def batch(jobs):
    return [one(j) for j in jobs]


def jobs_of(tasks, methods, people):
    """The runs of one scene together: a worker keeps one compiled scene."""
    G = {}
    for t in tasks:
        for p in people:
            G.setdefault((t, p % 5, p // 5 % 6) if t == 'sleeve on' else (t, p % 5) if t == 'sleeve off' else (t, p), []).extend((t, m, p) for m in methods)
    return [g[i:i + 6] for g in G.values() for i in range(0, len(g), 6)]


def good(r):
    return int(r['good'])


def summarize(path, against='script'):
    import numpy as np

    from tools.compare.run import sign
    with open(path) as f:
        R = list(csv.DictReader(f))
    for t in dict.fromkeys(r['task'] for r in R):
        print('== %s' % t)
        S = {}
        for r in R:
            if r['task'] == t and (r['counts'] or '1') == '1':
                S.setdefault(r['method'], {})[r['person']] = r
        for m, g in sorted(S.items(), key=lambda x: METHODS.index(x[0].split('|')[0])):
            v = list(g.values())
            F = np.array([float(r['peak_n']) for r in v if r['peak_n'] != ''] or [np.nan])
            P = [p for p in g if against in S and p in S[against]]
            b, w = sum(good(g[p]) > good(S[against][p]) for p in P), sum(good(g[p]) < good(S[against][p]) for p in P)
            print('%-44s good %3.0f %% (%d of %d) | cloth in place %3d | over 10 N %3.0f %% (%d) | median force %5.1f N | stopped or error %d | against %s +%d -%d p %.2g' % (
                m, 100 * sum(map(good, v)) / len(v), sum(map(good, v)), len(v), sum(int(r['done']) for r in v), 100 * np.mean(F > 10), (F > 10).sum(), np.median(F), sum(bool(r['error']) for r in v), against, b, w, sign(b, w)))
            if t == 'blanket':
                print('%44s with 20 N allowed: %.0f %% (%d)' % ('', 100 * np.mean([int(r['good20'] or 0) for r in v]), sum(int(r['good20'] or 0) for r in v)))


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('--task', default='sleeve on')
    a.add_argument('--methods', default=';'.join(METHODS))
    a.add_argument('--people')
    a.add_argument('--test', action='store_true', help='the one test: only this may run people 510000 to 510099')
    a.add_argument('--workers', type=int, default=4)
    a.add_argument('--out')
    a.add_argument('--summarize')
    a = a.parse_args()
    if a.summarize:
        return summarize(a.summarize)
    lo, hi = map(int, a.people.split('-'))
    people = range(lo, hi + 1)
    assert not any(lo <= x <= hi for p in ((LOCKED,) if a.test else (LOCKED, TEST)) for x in p), 'these people are locked'
    os.environ['ASSISTIVE_BODY'] = BODY[a.task]
    os.environ['ASSISTIVE_FRICTION'] = 'true'
    with open(a.out, 'x', newline='') as f, mp.get_context('spawn').Pool(a.workers, maxtasksperchild=8) as pool:
        w = csv.DictWriter(f, FIELDS, restval='', extrasaction='ignore')
        w.writeheader()
        for rows in pool.imap_unordered(batch, jobs_of([a.task], a.methods.split(';'), people)):
            w.writerows(rows)
            f.flush()
    summarize(a.out)


if __name__ == '__main__':
    main()
