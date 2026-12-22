"""python -m tools.arm_pose.run --elbows 15,30 --shoulders 45,60 --people 5000-5019 --out map.csv --workers 8
python -m tools.arm_pose.run --summarize map.csv"""
import argparse
import csv
import multiprocessing as mp
import os
import time

os.environ.setdefault('OMP_NUM_THREADS', '1')

import numpy as np

GENTLE = 9.0            # N, the strictest robot limit of PR 27
FIELDS = ('elbow', 'shoulder', 'turned', 'person', 'dressed', 'step', 'peak_n', 'task_rule', 'up_m', 'elbow_real', 'shoulder_real',
          'chair_gap', 'body_gap', 'gender', 'impairment', 'error')


def episode(job):
    from tools.arm_pose.hand import PoseHand
    elbow, shoulder, turned, person = job
    try:
        h = PoseHand(elbow, shoulder, bool(turned), person)
        d, at, peak, task = h.run()
        return (*job, d, at, round(peak, 3), task, round(h.best, 3), *(round(x, 1) for x in h.angles), round(h.gap['chair'], 3), round(h.gap['body'], 3),
                h.env.gender, h.env.impairment, '')
    except Exception as e:
        return (*job, 0, -1, '', 0, '', '', '', '', '', '', '', '%s: %s' % (type(e).__name__, str(e)[:80]))


def table(rows, what):
    E, S = sorted({int(r['elbow']) for r in rows}), sorted({int(r['shoulder']) for r in rows})
    print('| elbow bend | ' + ' | '.join('arm raised %d' % s for s in S) + ' |\n|---|' + '---:|' * len(S))
    for e in E:
        print('| %d | ' % e + ' | '.join(what([r for r in rows if int(r['elbow']) == e and int(r['shoulder']) == s]) for s in S) + ' |')


def ok(r):
    return int(r['dressed'])


def gentle(r):
    return int(ok(r) and float(r['peak_n']) <= GENTLE)


def summarize(path):
    with open(path) as f:
        rows = list(csv.DictReader(f))
    for t in ('1', '0'):
        v = [r for r in rows if r['turned'] == t]
        if v:
            print('\n' + ('sleeve turned with the forearm' if t == '1' else 'sleeve keeps the world direction') + ': dressed / gently / median peak N')
            table(v, lambda c: '%d / %d / %.1f%s' % (sum(map(ok, c)), sum(map(gentle, c)), np.median([float(r['peak_n'] or 99) for r in c]),
                                                    ' (touches)' if np.median([min(float(r['chair_gap'] or -1), float(r['body_gap'] or -1)) for r in c]) < 0.01 else '') if c else '')
    print('episodes', len(rows), 'errors', sum(bool(r['error']) for r in rows), [r['error'] for r in rows if r['error']][:2],
          'different outcomes', len({(r['peak_n'], r['step'], r['elbow'], r['shoulder'], r['turned']) for r in rows}))


def main():
    a = argparse.ArgumentParser()
    a.add_argument('--elbows', default='15,30,45,60,75,90,105,120')
    a.add_argument('--shoulders', default='15,30,45,60,75,90')
    a.add_argument('--turned', default='1,0')
    a.add_argument('--people', default='5000-5019')
    a.add_argument('--workers', type=int, default=8)
    a.add_argument('--out')
    a.add_argument('--summarize')
    a = a.parse_args()
    if a.summarize:
        return summarize(a.summarize)
    lo, _, hi = a.people.partition('-')
    ints = lambda x: [int(v) for v in x.split(',')]                         # noqa: E731
    jobs = [(e, s, t, p) for p in range(int(lo), int(hi or lo) + 1) for e in ints(a.elbows) for s in ints(a.shoulders) for t in ints(a.turned)]
    t0 = time.time()
    with open(a.out, 'x', newline='') as f, mp.Pool(a.workers, maxtasksperchild=10) as pool:
        w = csv.writer(f)
        w.writerow(FIELDS)
        for r in pool.imap_unordered(episode, jobs):
            w.writerow(r)
            f.flush()
    print('%d episodes, %.0f s' % (len(jobs), time.time() - t0))
    summarize(a.out)


if __name__ == '__main__':
    main()
