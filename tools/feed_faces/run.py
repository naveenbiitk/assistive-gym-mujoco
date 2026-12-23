"""The ways that are compared (card 374): ``python -m tools.feed_faces.run --ways told,sight --first 1210000 --n 300 --out <folder>``"""
import argparse
import csv
import json
import os
import subprocess
import time

os.environ.setdefault('MUJOCO_GL', 'egl')
os.environ.setdefault('OMP_NUM_THREADS', '1')

from concurrent.futures import ProcessPoolExecutor

import mujoco

from tools.feed_faces.bite import Way
from tools.feed_faces.episode import one, table

SOFT, STIFF = 'flat@40/100/100', 'flat'                          # the flat spoon in its holder with springs, and held stiffly
WAYS = {
    'hand': ('hand', dict(spoon=STIFF)),                         # an ideal hand that gives way by itself, told the mouth
    'told': ('Jaco', dict(spoon=SOFT)),                          # the robot, told the mouth and when it is open
    'sight': ('Jaco', dict(spoon=SOFT, knows='sight')),          # the robot with its own depth camera, told nothing about the person
    'off5': ('Jaco', dict(spoon=SOFT, off=5.0)),                 # told a mouth that is wrong by so many mm
    'off10': ('Jaco', dict(spoon=SOFT, off=10.0)),
    'off20': ('Jaco', dict(spoon=SOFT, off=20.0)),
    'stiff-holder': ('Jaco', dict(spoon=STIFF)),                 # what the parts are worth: without the springs
    'gym-spoon': ('Jaco', dict(spoon=None)),                     # ... and with the gym's soup spoon
    'script-gym': ('Jaco-gym', dict(spoon=None)),                # the gym's feeding script
    'script-pr31': ('Jaco-pr31', dict(spoon=None)),              # the best script that was here (PR 31)
    'told-hard-bite': ('Jaco', dict(spoon=SOFT, person=dict(bite=2.0))),         # checks of what I assumed about people
    'told-stiff-lips': ('Jaco', dict(spoon=SOFT, person=dict(stiff=4.0))),
    'sight-hard-bite': ('Jaco', dict(spoon=SOFT, knows='sight', person=dict(bite=2.0))),
    'sight-stiff-lips': ('Jaco', dict(spoon=SOFT, knows='sight', person=dict(stiff=4.0))),
}

if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--ways', required=True); p.add_argument('--first', type=int, required=True); p.add_argument('--n', type=int, required=True)
    p.add_argument('--out', required=True); p.add_argument('--workers', type=int, default=4)
    p.add_argument('--body', default='real', choices=('real', 'tubes'), help='the gym has two bodies: with real legs (card 375) and made of tubes')
    a = p.parse_args()
    os.environ['ASSISTIVE_BODY'] = a.body                            # before the gym is loaded
    os.makedirs(a.out, exist_ok=True)
    git = lambda *x: subprocess.run(['git', *x], capture_output=True, text=True).stdout.strip()
    with ProcessPoolExecutor(a.workers) as pool:
        for way in a.ways.split(','):
            t = time.time()
            who, options = WAYS[way]
            rows = [dict(r, who=way, body=a.body) for r in pool.map(one, [(who, s, Way(), options) for s in range(a.first, a.first + a.n)])]
            name = os.path.join(a.out, '%s-%d-%d' % (way, a.first, a.n))
            with open(name + '.csv', 'w', newline='') as f:
                w = csv.DictWriter(f, [k for k in max(rows, key=len) if k not in ('trace', 'when')] + ['error'] * any('error' in r for r in rows), extrasaction='ignore', lineterminator='\n')
                w.writeheader()
                w.writerows(rows)
            with open(name + '.json', 'w') as f:
                json.dump(dict(way=way, body=a.body, first=a.first, n=a.n, mujoco=mujoco.__version__, minutes=round((time.time() - t) / 60, 1), commit=git('rev-parse', 'HEAD'),
                               changed=git('status', '--porcelain', '--untracked-files=no', 'tools/feed_faces/*.py')), f, indent=1)
            print('%s (%.1f min)\n    %s' % (way, (time.time() - t) / 60, table(rows)), flush=True)
