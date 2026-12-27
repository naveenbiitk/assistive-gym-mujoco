"""Pulls of the gown over (and past) the arms of twelve made-up people, many at a time (hub card #477).

    ASSISTIVE_FRICTION=true python -m tools.real_pull.run OUT.csv 0-11 'where=on' 'where=beside' ...

TRAVEL (environment): m, a shorter way for runs that are only compared up to 0.50 m. Each number is one arm: the length from the elbow's inside to the end of the fist, 0.288 to 0.35 m as measured there; everything else within what is not known: arm 0.9 to 1.1 times as thick,
plate 1.5 cm higher or lower and 1 cm to a side, the gown's points moved by a millimetre before it is hung up. The same number is the same arm for every way.
"""
import csv
import os
import sys
import time
from multiprocessing import Pool

import numpy as np

from tools.real_pull.fixture import BASE, TRAVEL, Pull, at

GRID = [round(0.05 * k, 2) for k in range(1, 16)]
HEAD = ['way', 'arm', 'forearm', 'thick', 'up_m', 'side_m', 'end_m', 'end_n', 'top_n', 'rings', 'armhole', 'weight_n', 'seconds'] + ['%s_%02d' % (c, round(100 * x)) for c in ('pull', 'lift', 'press') for x in GRID] + ['curve']


def person(n):
    r = np.random.default_rng([477, n])
    return dict(forearm=0.288 + 0.062 * ((n * 7) % 12 + r.random()) / 12, thick=r.uniform(0.9, 1.1), up=r.uniform(-0.015, 0.015), side=r.uniform(-0.01, 0.01), nudge=0.001, seed=n)


def way_of(text):
    out = {}
    for part in filter(None, text.split('|')):
        k, x = part.split('=')
        out[k] = x if isinstance(BASE[k], str) else type(BASE[k])(float(x))
    return out


def one(job):
    way, n = job
    t, v = time.time(), dict(person(n), **way_of(way))
    head = [way, n] + ['%.4f' % v[k] for k in ('forearm', 'thick', 'up', 'side')]
    try:
        p = Pull(**v)
        r = p.run(travel=float(os.environ.get('TRAVEL', TRAVEL)))
    except Exception as e:                                   # a run that breaks down is written down as such
        return head + ['nan'] * 3 + [repr(e)[:60]] + [''] * (len(HEAD) - len(head) - 4)
    grid = [['%.3f' % at(r, x, c) for x in GRID] for c in (1, 2, 4)]
    return head + ['%.3f' % r[-1, 0], '%.2f' % r[-1, 1], '%.2f' % r[:, 1].max(), sum(p.sleeve), int(p.sleeve[0]), '%.3f' % p.weight, '%.0f' % (time.time() - t)] + sum(grid, []) + [' '.join('%.2f' % x for x in r[:, 1])]


def main():
    out, people, ways = sys.argv[1], sys.argv[2], sys.argv[3:]
    assert os.environ.get('ASSISTIVE_FRICTION') == 'true'
    a, b = (int(x) for x in people.split('-'))
    done = set()
    if os.path.exists(out):
        done = {(r['way'], int(r['arm'])) for r in csv.DictReader(open(out))}
    else:
        csv.writer(open(out, 'w', newline=''), lineterminator='\n').writerow(HEAD)
    jobs = [(w, n) for n in range(a, b + 1) for w in ways if (w, n) not in done]
    with Pool(int(os.environ.get('WORKERS', 4)), maxtasksperchild=4) as pool, open(out, 'a', newline='') as f:
        w = csv.writer(f, lineterminator='\n')
        for row in pool.imap_unordered(one, jobs):
            w.writerow(row)
            f.flush()


if __name__ == '__main__':
    main()
