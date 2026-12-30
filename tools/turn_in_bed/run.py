"""Runs one way for many people, one row each (card #379).

    python run.py robots 1400000 40 --way feel --out results/practice.csv [--set turn=60] [--errors 1]

``who``: robots, hands. ``--errors``: how wrong the robot is told and senses things, 1 = as written in ``told``. A run that was stopped goes on where it was.
"""
import argparse
import csv
import json
import os
import time
from multiprocessing import Pool

import numpy as np

from person import GROUPS

FIELDS = ['person', 'group', 'who', 'way', 'errors', 'settings', 'kg', 'cm', 'gender', 'stiff', 'restless', 'done', 'why', 'tries', 'chest_lies', 'hips_lies', 'chest', 'hips', 'chest_least', 'sacrum_before', 'sacrum',
          'trunk_before', 'trunk', 'over32_before', 'over32', 'arm', 'arm2', 'arm_worst', 'edge', 'pull', 'fork', 'wrap', 'twist', 'bend', 'neck', 'speed', 'slid', 'down', 'loose', 'load', 'fast', 'links', 'bump', 'aside', 'arm_from', 'arm_to', 'hand', 'time', 'course', 'wall']


def told(number, share=1.0):
    """What the robot is told and senses wrongly, for this person: where chest and hips are and the joints of the
    lower arm are (up to 2 cm each way), how big the trunk is (6 %), where the rod lies (5 mm), the tilt sensors
    on chest and hips (3 degrees, and they tremble by 0.5), the force sensors in the wrists (5 N)."""
    r, u = np.random.default_rng([3790, number]), share
    out = dict(chest=r.uniform(-0.02, 0.02, 2) * u, hips=r.uniform(-0.02, 0.02, 2) * u, size=r.uniform(-0.06, 0.06) * u, rod=np.r_[r.uniform(-0.005, 0.005, 2), 0] * u,
                tilt=r.uniform(-3, 3) * u, noise=0.5 * u, force=tuple(r.uniform(-5, 5, 2) * u))
    return {**out, **{k: r.uniform(-0.02, 0.02, 2) * u for k in ('shoulder', 'elbow', 'wrist')}, 'tilt2': r.uniform(-3, 3) * u}


def one(job):
    import person
    from robot import RobotTurn
    from routine import Turn
    number, who, way, errors, settings, people, rest = job
    t0, w = time.time(), {**person.draw(number), **people}
    b = {'robots': RobotTurn, 'hands': Turn}[who](w, way=way, told=told(number, errors), **settings)
    row = dict(person=number, group=w['group'], who=who, way=way, errors=errors, settings=json.dumps({**settings, **people, **rest}), kg=b.mass, cm=(173 if w['gender'] == 'male' else 158) * w['height'],
               gender=w['gender'], stiff=w['stiff'], restless=w['restless'])
    try:
        ok = b.go(**rest)
    except Exception as e:                                             # noqa: BLE001: written down, not hidden
        ok, b.why = False, repr(e)
    row.update(done=int(ok), why='' if ok else '%s (%s)' % (b.why, b.stage), tries=getattr(b, 'tries', 0), down=getattr(b, 'down', 0), loose=getattr(b, 'loose', 0), time=b.d.time)
    row.update({k: b.log[k] for k in ('pull', 'fork', 'wrap', 'twist', 'bend', 'neck', 'speed', 'slid', 'load', 'fast', 'links', 'bump', 'aside', 'arm_worst') if k in b.log})
    if ok:
        row.update(chest_lies=b.lies['chest'], hips_lies=b.lies['hips'], chest=b.stays['chest'], hips=b.stays['hips'], sacrum_before=b.before['sacrum'], sacrum=b.final['sacrum'],
                   trunk_before=b.before['trunk'], trunk=b.final['trunk'], over32_before=b.before['over32'], over32=b.final['over32'], arm=b.final['arm'], arm2=b.final['arm2'], edge=b.edge, arm_from=b.arms[0], arm_to=b.arms[-1], hand=b.hand, course=' '.join(map(str, b.course)))
    row['wall'] = time.time() - t0
    return {k: (round(v, 4) if isinstance(v, float) else v) for k, v in row.items()}


def main():
    p = argparse.ArgumentParser()
    p.add_argument('who')
    p.add_argument('first', type=int)
    p.add_argument('count', type=int)
    p.add_argument('--way', default='feel')
    p.add_argument('--errors', type=float, default=1.0)
    p.add_argument('--set', nargs='*', default=[])
    p.add_argument('--people', nargs='*', default=[], help='change something in every person, such as mu=0.3')
    p.add_argument('--rest', nargs='*', default=[], help='rounds=10 long=56: how long they are watched afterwards')
    p.add_argument('--groups', nargs='*', default=[], help='only these groups')
    p.add_argument('--out', required=True)
    p.add_argument('--cores', type=int, default=4)
    a = p.parse_args()
    pairs = lambda L: {k: json.loads(v) for k, v in (x.split('=') for x in L)}                       # noqa: E731
    settings, people, rest = pairs(a.set), pairs(a.people), pairs(a.rest)
    key = json.dumps({**settings, **people, **rest})
    os.makedirs(os.path.dirname(a.out) or '.', exist_ok=True)
    have = set()
    if os.path.exists(a.out):
        with open(a.out) as f:
            have = {(int(x['person']), x['who'], x['way'], float(x['errors']), x['settings']) for x in csv.DictReader(f)}
    jobs = [(n, a.who, a.way, a.errors, settings, people, rest) for n in range(a.first, a.first + a.count) if (not a.groups or GROUPS[n % 5] in a.groups) and (n, a.who, a.way, a.errors, key) not in have]
    new = not os.path.exists(a.out)
    with open(a.out, 'a', newline='') as f, Pool(a.cores) as pool:
        w = csv.DictWriter(f, FIELDS)
        if new:
            w.writeheader()
        for row in pool.imap_unordered(one, jobs):
            w.writerow(row)
            f.flush()


if __name__ == '__main__':
    main()
