"""python -m tools.dressing_path.run --first 185000 --count 5 --paths old,wide --out out.csv [--workers 1]
python -m tools.dressing_path.run --summarize out.csv"""
import argparse
import csv
import json
import os
import time
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor, as_completed
from math import comb

os.environ.setdefault('OMP_NUM_THREADS', '1')

import numpy as np

from tools.generalization.run_split import CONDITIONS, RESULTS

ROBOTS = ('Baxter', 'Jaco', 'PR2', 'Panda', 'Sawyer')
CONDS = {c[0]: c for c in CONDITIONS['heldout']}
CONDS['elbow bends mid-pull'] = None              # PR 30's moving person, schedule move-
SIX = tuple(CONDS)
for _name, _k in (('bent half as much', 0.5), ('bent 1.5 times as much', 1.5)):       # never used in development
    CONDS[_name] = (_name, 1.0, 1.0, {j: _k * v for j, v in CONDS['posture-'][3].items()})
FIELDS = ('robot', 'cond', 'path', 'seed', 'success', 'progress', 'peak_n', 'limit_n', 'steps', 'error')
with open(os.path.join(RESULTS, 'limits.json')) as f:
    LIMITS = json.load(f)['limits_newtons']        # per robot, from the original script (PR 27)
_ENVS = {}


def limit(robot):
    return LIMITS['Dressing' + robot]


def episode(job):
    robot, cond, path, seed = job
    from tools.dressing_path.teacher import PATHS, PathTeacher
    from tools.generalization import variants
    import assistive_mujoco  # noqa: F401
    key = (robot, cond)
    try:
        if key not in _ENVS:
            name = 'assistive_mujoco/Dressing%s-v0' % robot
            if CONDS[cond] is None:
                from tools.generalization import motion
                _ENVS[key] = motion.make(name, 'move-')
            else:
                _ENVS[key] = variants.make(name, *CONDS[cond][1:])
        env = _ENVS[key]
        env.reset(seed=seed)
        teacher, peak, steps = PathTeacher(env.unwrapped, **PATHS[path]), 0.0, 0
        while True:
            _, _, term, trunc, info = env.step(np.clip(teacher.action(), -1, 1))
            peak, steps = max(peak, info['total_force_on_human_newtons']), steps + 1
            if term or trunc:
                break
        return robot, cond, path, seed, info['task_success'], round(env.unwrapped.task_success, 4), round(peak, 3), limit(robot), steps, ''
    except Exception as e:
        _ENVS.pop(key, None)
        return robot, cond, path, seed, 0, '', '', limit(robot), 0, '%s: %s' % (type(e).__name__, str(e)[:90])


def sign_test(w, l):
    n = w + l
    return min(1.0, 2 * sum(comb(n, i) for i in range(min(w, l) + 1)) / 2 ** n)


def summarize(path):
    with open(path) as f:
        rows = list(csv.DictReader(f))
    ok = lambda r: int(r['success'])                                                              # noqa: E731
    clean = lambda r: int(ok(r) and float(r['peak_n']) <= float(r['limit_n']))                    # noqa: E731
    over = lambda r: int(r['peak_n'] != '' and float(r['peak_n']) > float(r['limit_n']))          # noqa: E731
    cells = defaultdict(dict)
    for r in rows:
        cells[r['cond'], r['path']][r['robot'], r['seed']] = r
    paths = list(dict.fromkeys(p for _, p in cells))
    print('| Person | Path | Dressed | Dressed within limit | Over limit | Median peak N | per robot dressed |\n|---|---|---:|---:|---:|---:|---|')
    for cond in CONDS:
        for p in paths:
            c = cells.get((cond, p))
            if c:
                v = list(c.values())
                print('| %s | %s | %d/%d | %d | %d | %.1f | %s |' % (
                    cond, p, sum(map(ok, v)), len(v), sum(map(clean, v)), sum(map(over, v)),
                    np.median([float(r['peak_n']) for r in v if r['peak_n'] != '']),
                    ' '.join('%s %d' % (b, sum(ok(r) for r in v if r['robot'] == b)) for b in ROBOTS)))
        for p in paths:
            a, b = cells.get((cond, p)), cells.get((cond, 'old'))
            if a and b and p != 'old':
                for name, g in (('dressed', ok), ('within limit', clean)):
                    diff = [g(a[k]) - g(b[k]) for k in a if k in b]
                    w, l = diff.count(1), diff.count(-1)
                    print('  %s vs old, %s, %s: better %d, worse %d, p = %.2g' % (p, cond, name, w, l, sign_test(w, l)))
    print('errors:', sum(bool(r['error']) for r in rows))


def choose(path):
    """PLAN.md's amended rule: 'adaptive' unless 'wide slow' dresses more than 3 scenes more within the limit."""
    with open(path) as f:
        rows = list(csv.DictReader(f))
    n = {p: sum(int(r['success']) and float(r['peak_n']) <= float(r['limit_n']) for r in rows if r['path'] == p)
         for p in ('adaptive', 'wide slow')}
    print('wide slow' if n['wide slow'] > n['adaptive'] + 3 else 'adaptive')


def gate(path):
    """STUDENT_PLAN.md's start condition, bar 1 of PLAN.md: exit 0 if the new path passes it."""
    with open(path) as f:
        rows = [r for r in csv.DictReader(f) if r['cond'] == 'posture-']
    c = lambda p: {(r['robot'], r['seed']): int(int(r['success']) and float(r['peak_n']) <= float(r['limit_n']))      # noqa: E731
                   for r in rows if (r['path'] == 'old') == (p == 'old')}
    new, old = c('new'), c('old')
    d = [new[k] - old[k] for k in new]
    raise SystemExit(0 if sum(new.values()) >= 150 and sign_test(d.count(1), d.count(-1)) < 0.01 and d.count(1) > d.count(-1) else 1)


def main():
    a = argparse.ArgumentParser()
    a.add_argument('--first', type=int)
    a.add_argument('--count', type=int)
    a.add_argument('--paths', default='old,wide')
    a.add_argument('--conds', default='nominal,posture-,posture+')
    a.add_argument('--robots', default=','.join(ROBOTS))
    a.add_argument('--workers', type=int, default=1)
    a.add_argument('--out')
    a.add_argument('--summarize')
    a.add_argument('--choose')
    a.add_argument('--gate')
    a = a.parse_args()
    if a.summarize:
        return summarize(a.summarize)
    if a.gate:
        return gate(a.gate)
    if a.choose:
        return choose(a.choose)
    t = time.time()
    jobs = [(r, c, p, s) for r in a.robots.split(',') for c in a.conds.split(',') for s in range(a.first, a.first + a.count)
            for p in a.paths.split(',')]
    with open(a.out, 'x', newline='') as f, ProcessPoolExecutor(a.workers) as ex:
        w = csv.writer(f)
        w.writerow(FIELDS)
        for done in as_completed([ex.submit(episode, j) for j in jobs]):
            w.writerow(done.result())
            f.flush()
    print('%d episodes, %.0f s' % (len(jobs), time.time() - t))


if __name__ == '__main__':
    main()
