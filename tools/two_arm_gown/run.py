"""python -m tools.two_arm_gown.run --seeds 1-6 --fronts 0,8,10,12 --lags 0,60 --bends 0,1 --paths adaptive --out look.csv
python -m tools.two_arm_gown.run --summarize look.csv"""
import argparse
import csv
import multiprocessing as mp
import os
import time

os.environ.setdefault('OMP_NUM_THREADS', '1')

import numpy as np

FIELDS = ('front', 'lag', 'bend', 'path', 'seed', 'left', 'right', 'left_at', 'right_at', 'peak_sleeves', 'peak_front', 'peak', 'seconds', 'error')
_G = {}
# how the hands lead the gown: 'adaptive+firm' is the path 'adaptive' with these settings
HANDS = {'usual': {}, 'firm': dict(pull=0.12, gain=1.0), 'half firm': dict(pull=0.12, gain=0.6), 'second': dict(second=True),
         'second firm': dict(second=True, pull=0.12, gain=1.0), 'yield 5': dict(pull=0.12, gain=1.0, yield_at=5.0),
         'slow firm': dict(pull=0.12, gain=1.0, slow=2.0), 'slow yield 5': dict(pull=0.12, gain=1.0, yield_at=5.0, slow=2.0)}


def episode(job):
    front, lag, bend, path, seed = job
    alike = seed < 1000                # seeds from 1000 on: everyone has their own size, arms and start
    key = (front, lag, bend, None if alike else seed, job[3])
    from tools.two_arm_gown.gown import SIDES, Gown
    path, how = path.split('+')[0], HANDS[path.split('+')[1] if '+' in path else 'usual']
    t, at = time.time(), dict.fromkeys(SIDES, -1)
    try:
        if key not in _G:
            _G.clear()
            _G[key] = Gown(bend, front, lag, key[3], **how)
        g = _G[key]
        g.reset(seed)
        for i in range(400 if how.get('second') else int(200 * how.get('slow', 1)) + lag):
            done = g.step(path)
            for s in SIDES:
                if done[s] and at[s] < 0:
                    at[s] = i
        if not np.isfinite(g.env.sim.data.qpos).all():
            raise FloatingPointError('nonfinite')
        return (*job, int(at['left'] >= 0), int(at['right'] >= 0), at['left'], at['right'], round(g.forces['sleeves'], 2), round(g.forces['panel'], 2), round(g.peak, 2), round(time.time() - t), '')
    except Exception as e:
        _G.clear()
        return (*job, 0, 0, -1, -1, '', '', '', round(time.time() - t), '%s: %s' % (type(e).__name__, str(e)[:80]))


def summarize(path):
    with open(path) as f:
        rows = list(csv.DictReader(f))
    print('| Front | Right hand starts | Elbows | Path | Both arms | Left | Right | Median peak N | Highest | Both arms, at most 20 N |\n|---|---|---|---|---:|---:|---:|---:|---:|---:|')
    for k in dict.fromkeys((r['front'], r['lag'], r['bend'], r['path']) for r in sorted(rows, key=lambda r: (int(r['front']), int(r['lag']), float(r['bend']), r['path']))):
        v = [r for r in rows if (r['front'], r['lag'], r['bend'], r['path']) == k]
        p = [float(r['peak']) for r in v if r['peak'] != ''] or [float('nan')]
        l, rr = [int(r['left']) for r in v], [int(r['right']) for r in v]
        print('| %s | %s | %d deg | %s | %d/%d | %d | %d | %.1f | %.1f | %d |' % ('none' if k[0] == '0' else '%.2f m' % ((int(k[0]) - 1) * .055), 'together' if k[1] == '0' else '%.0f s later' % (int(k[1]) / 10),
              90 + 15 * float(k[2]), k[3], sum(a and b for a, b in zip(l, rr)), len(v), sum(l), sum(rr), np.median(p), max(p),
              sum(r['left'] == r['right'] == '1' and float(r['peak']) <= 20 for r in v)))
    print('errors', [r['error'] for r in rows if r['error']][:3], sum(bool(r['error']) for r in rows))


def main():
    a = argparse.ArgumentParser()
    a.add_argument('--seeds', default='1-6')
    a.add_argument('--fronts', default='0,8')
    a.add_argument('--lags', default='0')
    a.add_argument('--bends', default='0,1')
    a.add_argument('--paths', default='adaptive')
    a.add_argument('--workers', type=int, default=6)
    a.add_argument('--out')
    a.add_argument('--summarize')
    a = a.parse_args()
    if a.summarize:
        return summarize(a.summarize)
    lo, _, hi = a.seeds.partition('-')
    jobs = [(int(f), int(l), float(b), p, s) for f in a.fronts.split(',') for l in a.lags.split(',') for b in a.bends.split(',') for p in a.paths.split(',') for s in range(int(lo), int(hi or lo) + 1)]
    with open(a.out, 'x', newline='') as f, mp.Pool(a.workers, maxtasksperchild=12) as pool:
        w = csv.writer(f)
        w.writerow(FIELDS)
        for r in pool.imap_unordered(episode, jobs):
            w.writerow(r)
            f.flush()
    summarize(a.out)


if __name__ == '__main__':
    main()
