"""python -m tools.gown.run --people 500000-500015 --ways "hold=shoulder;hold=corner,over=0.08" --out rows.csv [--workers 4]
python -m tools.gown.run --summarize rows.csv

A way is a list of settings of tools/gown/hands.py, "" the script as it stands with the ideal hands. "robot=1" gives the two Sawyer arms (tools/gown/robots.py);
settings of the arms start with "arm_"."""
import argparse
import csv
import multiprocessing as mp
import os
import time

os.environ.setdefault('OMP_NUM_THREADS', '1')

import numpy as np                                                                                       # noqa: E402

FIELDS = ('way', 'person', 'sex', 'impairment', 'held_l', 'held_r', 'over_l', 'over_r', 'after_l', 'after_r', 'low_l', 'low_r', 'peak', 'peak_on', 'peak_over', 'peak_after', 'closed', 'gap', 'tries_l', 'tries_r', 'seconds', 'touch', 'off', 'near', 'load', 'arms', 'wall', 'error',
          'peak_lock', 'magnet', 'tips', 'gave')                         # with lock=1: most on the person while it is closed, most the magnets carried (N), how near the tips came (m), did they open
UP, FORCE = 0.6, 10.0


def settings(way):
    out = {}
    for kv in filter(None, way.split(',')):
        k, v = kv.split('=')
        try:
            out[k] = float(v)
        except ValueError:
            out[k] = v
    return out


def episode(job):
    from tools.gown.hands import Dresser
    from tools.gown.robots import ArmDresser
    way, person = job
    t, given = time.time(), settings(way)
    try:
        if given.pop('lock', 0):                                                                        # the bib's lock in place of the strap that closes by itself (card 407)
            from tools.gown.lock import LockedArms as ArmDresser, LockedHands as Dresser                 # noqa: F811
        if given.pop('robot', 0):
            r = ArmDresser(person, arm={k[4:]: given.pop(k) for k in list(given) if k.startswith('arm_')}, **given).run()
        else:
            r = Dresser(person, **given).run()
        p = r.peaks
        return (way, person, r.env.gender, r.env.impairment, *np.round(r.held + r.over_up + r.after + getattr(r, 'lowest', [0, 0]), 2), round(r.peak, 1), round(p.get('up the arms', 0), 1),
                round(p.get('over the shoulders', 0), 1), round(p.get('let go', 0), 1), int(r.closed), round(getattr(r, 'gap', 9), 2), r.tries['left'], r.tries['right'], r.t / 10, *np.round(getattr(r, 'worst', (0,) * 5), 3), round(time.time() - t, 1), '',
                round(p.get('lock', 0), 1), round(getattr(r, 'magnet_n', 0), 1), round(getattr(r, 'tips_apart', 9), 3), int(getattr(r, 'gave', 0)))
    except Exception as e:                                                                               # noqa: BLE001
        return (way, person, '', '') + (0,) * 8 + (999, 999, 999, 999, 0, 9, 0, 0, 0) + (0,) * 5 + (round(time.time() - t, 1), '%s: %s' % (type(e).__name__, str(e)[:90]), '', '', '', '')


def judge(r, force=FORCE):
    """The marks of one run: pulled up while held, closed, still on, soft, and all of them."""
    x = lambda *k: min(float(r[j]) for j in k)                                                            # noqa: E731
    up, closed, on, soft = x('held_l', 'held_r') >= UP, r['closed'] == '1', x('low_l', 'low_r') > 0, float(r['peak']) <= force
    return dict(up=up, closed=closed, on=on, soft=soft, good=up and closed and on and soft and not r['error'])


def summarize(path, force=FORCE):
    with open(path) as f:
        R = list(csv.DictReader(f))
    print('%-44s %4s %5s %6s %5s %6s %5s | %s' % ('way', 'n', 'up', 'closed', 'on', '<=%dN' % force, 'GOOD', 'medians: peak N, on, over, after; sleeve held, after'))
    for w in dict.fromkeys(r['way'] for r in R):
        v = [r for r in R if r['way'] == w]
        J = [judge(r, force) for r in v]
        med = lambda *k: np.median([float(r[j]) for r in v for j in k])                                   # noqa: E731
        print('%-44s %4d %5d %6d %5d %6d %5d | %.1f  %.1f %.1f %.1f  %.2f %.2f  errors %d' % (w or 'as it stands', len(v), *(sum(j[k] for j in J) for k in ('up', 'closed', 'on', 'soft', 'good')),
              med('peak'), med('peak_on'), med('peak_over'), med('peak_after'), med('held_l', 'held_r'), med('after_l', 'after_r'), sum(bool(r['error']) for r in v)))


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--people')
    p.add_argument('--ways', default='')
    p.add_argument('--out')
    p.add_argument('--workers', type=int, default=4)
    p.add_argument('--summarize')
    p.add_argument('--force', type=float, default=FORCE, help='the most that may press on the person (N); 15 for the gown with a lock, by Naveen, 23 December')
    a = p.parse_args()
    if a.summarize:
        return summarize(a.summarize, a.force)
    who = [k for part in a.people.split(',') for lo, _, hi in [part.partition('-')] for k in range(int(lo), int(hi or lo) + 1)]
    jobs = [(w, k) for k in who for w in a.ways.split(';')]
    with open(a.out, 'x', newline='') as f, mp.get_context('spawn').Pool(a.workers, maxtasksperchild=8) as pool:
        out = csv.writer(f)
        out.writerow(FIELDS)
        for r in pool.imap_unordered(episode, jobs):
            out.writerow(r)
            f.flush()
    summarize(a.out, a.force)


if __name__ == '__main__':
    main()
