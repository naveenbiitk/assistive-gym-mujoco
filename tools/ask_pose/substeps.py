"""Force on the person at every physics step, not only at the end of each 0.1 s: stored rows of tools/ask_pose/whole.py again (Dot's review of PR 41; card 317).

    python -m tools.ask_pose.substeps --rows tools/ask_pose/results/sleeves_test.csv --people 307000-307099 --workers 8 --out substeps.csv
    python -m tools.ask_pose.substeps --summarize substeps.csv
"""
import argparse
import csv
import multiprocessing as mp
import time

import numpy as np

from tools.ask_pose import whole

FIELDS = ('person', 'how', 'limit_n', 'stored_n', 'peak_n', 'peak_every_n', 'over_s', 'up_end', 'error')


def newtons(u):
    """total_force_on_human_newtons of envs/dressing.py for the present moment: robot and cloth on the person."""
    return float(sum(np.linalg.norm(f) for _, _, f, _ in u.sleeve.contacts(u.human_geoms)) + sum(f for _, _, _, f in u.sim.contacts(u.robot_geoms, u.human_geoms)))


def one(job):
    p, sleeve, rows = job
    real, found = whole.run, []

    def spy(env, *a, **k):
        got, reset = [], env.reset
        found.append(got)

        def again(**kw):
            out = reset(**kw)
            u = env.unwrapped
            got.clear()                                                    # the sleeve settles during the reset; that is not dressing
            u.sim.on_substep = lambda: got.append(newtons(u))
            return out
        env.reset = again
        try:
            return real(env, *a, **k)
        finally:
            env.unwrapped.sim.on_substep, env.reset = None, reset
    whole.run = spy
    try:
        new = whole.scene((p, [r['how'].split(' | ')[0] for r in rows], sleeve))
    finally:
        whole.run = real
    out = []
    for r, x, f in zip(rows, new, found):
        n, limit = dict(zip(whole.FIELDS, x)), float(r['limit_n'])
        per = len(f) / max(1, int(n['steps'] or 1)) if f else 1
        out.append([p, r['how'], limit, r['peak_n'], n['peak_n'], round(max(f), 3) if f else '', round(0.1 / per * sum(v > limit for v in f), 3), n['up_end'], n['error']])
    return out


def summarize(path):
    with open(path) as f:
        rows = [r for r in csv.DictReader(f) if not r['error']]
    print('| Way | Runs | Too hard, read every 0.1 s | Too hard, read at every physics step | only seen by the finer reading | median time over the limit, s | Median peak, N: 0.1 s | every step |\n|---|---:|---:|---:|---:|---:|---:|---:|')
    for w in dict.fromkeys(r['how'].split(' | ')[0] for r in rows):
        v = [r for r in rows if r['how'].split(' | ')[0] == w]
        a, b = (np.array([float(r[k]) > float(r['limit_n']) for r in v]) for k in ('peak_n', 'peak_every_n'))
        t = [float(r['over_s']) for r, x in zip(v, b) if x]
        print('| %s | %d | %.0f %% (%d) | %.0f %% (%d) | %d | %.2f | %.1f | %.1f |' % (w, len(v), 100 * a.mean(), a.sum(), 100 * b.mean(), b.sum(), (b & ~a).sum(), np.median(t) if t else 0, *(np.median([float(r[k]) for r in v]) for k in ('peak_n', 'peak_every_n'))))


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('--rows')
    a.add_argument('--people', default='0-999999999')
    a.add_argument('--workers', type=int, default=8)
    a.add_argument('--out')
    a.add_argument('--summarize')
    a = a.parse_args()
    if a.summarize:
        return summarize(a.summarize)
    jobs, t, (lo, hi) = {}, time.time(), map(int, a.people.split('-'))
    with open(a.rows) as f:
        for r in csv.DictReader(f):
            if lo <= int(r['person']) <= hi:
                jobs.setdefault((int(r['person']), r['how'].partition(' | ')[2] or 'usual'), []).append(r)
    with open(a.out, 'x', newline='') as f, mp.Pool(a.workers, maxtasksperchild=8) as pool:
        w = csv.writer(f)
        w.writerow(FIELDS)
        for rows in pool.imap_unordered(one, [(p, z, r) for (p, z), r in sorted(jobs.items())]):
            w.writerows(rows)
            f.flush()
    print('%.0f s' % (time.time() - t))
    summarize(a.out)


if __name__ == '__main__':
    main()
