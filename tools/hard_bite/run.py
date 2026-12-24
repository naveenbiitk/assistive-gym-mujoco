"""The ways that are compared (card 399): ``python -m tools.hard_bite.run --ways told,sight --first 1230000 --n 100 --out <folder>``

Every group of eaters has its own people: ``--n`` of them, 100 numbers apart (usual from ``first``, firm from ``first`` + 100, ...).
"""
import argparse
import csv
import json
import os
import subprocess
import time
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace

from tools.hard_bite.episode import one, table          # sets the body and the friction before the gym is loaded
from tools.hard_bite.bite import Way
from tools.hard_bite.people import GROUPS

import mujoco

NEW = Way(deep=0.042, speed_in=0.16, quick=1.5, insist=0.04, wait=1.5, pull=4.5, push=6.0, stop=0.03, holds=1.0, motor=3.0)
DROP, SHORT, OLD = 'shortdrop@40/100/400', 'short3n@40/100/400', 'flat@40/100/100'
WAYS = {
    'hand': ('hand', NEW, dict(spoon='shortdrop')),                       # an ideal hand, no arm, told the mouth
    'hand-own': ('hand', replace(NEW, deep=0.040, speed_in=0.12, quick=1.0, insist=0.0, wait=0.8, motor=1.0), dict(spoon='shortdrop')),          # added after the test: the hand with its own settings from the practice, on other people
    'told': ('Jaco', NEW, dict(spoon=DROP)),                              # the robot, told the mouth and when it is open
    'sight': ('Jaco', NEW, dict(spoon=DROP, knows='sight')),              # the robot with its own depth camera, told nothing about the person
    'sight-limits': ('Jaco', replace(NEW, limits=True), dict(spoon=DROP, knows='sight')),          # added after the test: 'sight', and the arm reckons with the ends of its joints
    'sight-repaired': ('Jaco', replace(NEW, limits=True, signed=True), dict(spoon=DROP, knows='sight')),          # and it tells pressed from pulled
    'told-limits': ('Jaco', replace(NEW, limits=True), dict(spoon=DROP)),
    'old': ('Jaco', Way(), dict(spoon=OLD)),                              # card 374's spoon, holder and way, told the mouth
    'no-drop': ('Jaco', NEW, dict(spoon=SHORT)),                          # what the parts are worth: the same bowl, not drawn out to the handle
    'gym-motors': ('Jaco', replace(NEW, motor=1.0), dict(spoon=DROP)),    # ... the arm with the gym's 1 N m per joint
    'grip': ('Jaco', replace(NEW, grip=0.5), dict(spoon=DROP)),           # a check: twice the friction between teeth and spoon
    'off10': ('Jaco', NEW, dict(spoon=DROP, off=10.0)),                   # told a mouth that is 10 mm wrong
}

if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--ways', required=True); p.add_argument('--groups', default=','.join(GROUPS)); p.add_argument('--first', type=int, required=True)
    p.add_argument('--n', type=int, required=True); p.add_argument('--out', required=True); p.add_argument('--workers', type=int, default=4)
    a = p.parse_args()
    os.makedirs(a.out, exist_ok=True)
    git = lambda *x: subprocess.run(['git', *x], capture_output=True, text=True).stdout.strip()
    with ProcessPoolExecutor(a.workers) as pool:
        for name in a.ways.split(','):
            for group in a.groups.split(','):
                t = time.time()
                who, way, options = WAYS[name]
                first = a.first + 100 * GROUPS.index(group)
                rows = [dict(r, who=name, body=os.environ['ASSISTIVE_BODY']) for r in pool.map(one, [(who, s, way, dict(options, group=group)) for s in range(first, first + a.n)])]
                file = os.path.join(a.out, '%s-%s-%d-%d' % (name, group, first, a.n))
                with open(file + '.csv', 'w', newline='') as f:
                    w = csv.DictWriter(f, [k for k in max(rows, key=len) if k not in ('trace', 'error')] + ['error'] * any('error' in r for r in rows), extrasaction='ignore', lineterminator='\n')
                    w.writeheader()
                    w.writerows(rows)
                with open(file + '.json', 'w') as f:
                    json.dump(dict(way=name, group=group, body=os.environ['ASSISTIVE_BODY'], friction='elliptic cone, impratio 100' if os.environ['MOUTH_FRICTION'] == 'true' else 'old', first=first, n=a.n, mujoco=mujoco.__version__,
                                   minutes=round((time.time() - t) / 60, 1), commit=git('rev-parse', 'HEAD'), changed=git('status', '--porcelain', '--untracked-files=no', 'tools/hard_bite/*.py', 'tools/feed_faces/*.py')), f, indent=1)
                print('%s %s (%.1f min)\n    %s' % (name, group, (time.time() - t) / 60, table(rows)), flush=True)
