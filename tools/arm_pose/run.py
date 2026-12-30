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
    elbow, shoulder, turned, person, sway, path = job
    job = job[:4]
    try:
        h = PoseHand(elbow, shoulder, bool(turned), person, sway)
        d, at, peak, task = h.run(path)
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


def test(path):
    """The bars of PLAN.md."""
    from tools.dressing_path.run import sign_test
    with open(path) as f:
        rows = list(csv.DictReader(f))
    c = {}
    for r in rows:
        c.setdefault(('%s/%s' % (r['elbow'], r['shoulder']), r['turned']), {})[r['person']] = gentle(r)
    n = lambda pose, t='1': sum(c[pose, t].values())                                                   # noqa: E731

    def better(a, b):
        d = [c[a, '1'][k] - c[b, '1'][k] for k in c[a, '1']]
        return '%d better, %d worse, p = %.2g' % (d.count(1), d.count(-1), sign_test(d.count(1), d.count(-1))), sign_test(d.count(1), d.count(-1)) < 0.01 and d.count(1) > d.count(-1)
    print('bar 1, gently dressed of 50:', {p: n(p) for p in ('90/45', '90/60', '30/60')}, 'pass' if min(n(p) for p in ('90/45', '90/60', '30/60')) >= 45 else 'MISSED')
    for k, a, b in ((2, '90/45', '75/30'), (3, '105/45', '90/30')):
        t, good = better(a, b)
        print('bar %d, raise (%s, %d) against straighten (%s, %d): %s' % (k, a, n(a), b, n(b), t), 'pass' if good else 'MISSED')
    print('bar 4, 30/60 with a sleeve that keeps its direction:', n('30/60', '0'), 'pass' if n('30/60', '0') <= 10 else 'MISSED')


def main():
    a = argparse.ArgumentParser()
    a.add_argument('--elbows', default='15,30,45,60,75,90,105,120')
    a.add_argument('--shoulders', default='15,30,45,60,75,90')
    a.add_argument('--turned', default='1,0')
    a.add_argument('--people', default='5000-5019')
    a.add_argument('--poses', help='pairs such as 90/30,75/30 instead of the grid')
    a.add_argument('--sway', type=float, default=0.0, help='degrees each person is off the pose, at most')
    a.add_argument('--path', default='adaptive', help='old: the same motion at every elbow bend')
    a.add_argument('--test', help='score PLAN.md from this file')
    a.add_argument('--workers', type=int, default=8)
    a.add_argument('--out')
    a.add_argument('--summarize')
    a = a.parse_args()
    if a.summarize:
        return summarize(a.summarize)
    if a.test:
        return test(a.test)
    lo, _, hi = a.people.partition('-')
    ints = lambda x: [int(v) for v in x.split(',')]                         # noqa: E731
    pose = [tuple(ints(x.replace('/', ','))) for x in a.poses.split(',')] if a.poses else [(e, s) for e in ints(a.elbows) for s in ints(a.shoulders)]
    jobs = [(e, s, t, p, a.sway, a.path) for p in range(int(lo), int(hi or lo) + 1) for e, s in pose for t in ints(a.turned)]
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
