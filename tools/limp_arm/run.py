"""python -m tools.limp_arm.run --people 1000000-1000039 --ways ";lifts=0" --out rows.csv [--workers 4]
python -m tools.limp_arm.run --summarize rows.csv [more.csv]

A way is a list of settings of tools/limp_arm/hands.py; "" is the script as it stands with ideal hands, "robot=1" gives the two arms (tools/limp_arm/robots.py)."""
import argparse
import csv
import multiprocessing as mp
import os
import time

os.environ.setdefault('OMP_NUM_THREADS', '1')

import numpy as np                                                                                       # noqa: E402

UP, FORCE, PULL, RAISED = 0.6, 10.0, 1.2, 90.0                    # the marks of one run: share of the upper arm, N, share of the arm's own weight, degrees
FIELDS = ('way', 'person', 'group', 'rest', 'gender', 'height', 'thickness', 'held', 'end', 'loose', 'peak', 'cloth', 'robot', 'hold', 'edge', 'after', 'traction', 'lies', 'raised', 'time', 'tug', 'worst', 'more', 'wall', 'why')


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
    from tools.limp_arm.scene import draw
    way, person = job
    t, given, who = time.time(), settings(way), draw(person)
    who.update({k: given.pop(k) for k in ('impratio', 'flesh') if k in given})
    row = dict(way=way, person=person, group=who['group'], rest=who['rest'], gender=who['gender'], height=round(who['height'], 3), thickness=round(who['thickness'], 3))
    try:
        if given.pop('robot', 0):
            from tools.limp_arm.robots import Arms as Way
        else:
            from tools.limp_arm.hands import Hands as Way
        h = Way(who, **given).run()
        row.update(h.row())
        stage = {}
        for (s, k), v in h.log.items():
            if k == 'all':
                stage[s] = v
        row['worst'] = max(stage, key=stage.get) if stage else ''
    except Exception as e:                                                                               # noqa: BLE001
        row.update(held=-2, end=-2, loose=-2, peak=999, cloth=999, robot=999, hold=999, edge=999, after=999, traction=9, lies=9, raised=999, time=0, tug=999, why='%s: %s' % (type(e).__name__, str(e)[:120]))
    row['wall'] = round(time.time() - t, 1)
    return row


def judge(r):
    x = lambda k: float(r[k] or 0)                                                                        # noqa: E731
    on, soft, safe = x('end') >= UP, x('peak') <= FORCE, x('traction') <= PULL and x('raised') <= RAISED
    return dict(on=on, soft=soft, safe=safe, good=on and soft and safe and not r['why'])


def summarize(paths):
    R = []
    for p in paths:
        with open(p) as f:
            R += list(csv.DictReader(f))
    print('%-34s %4s %8s %4s %5s %5s | %s' % ('way', 'n', 'GOOD', 'on', '<=10N', 'safe', 'median (worst): peak N, hold N, pull/weight, raised, up at the end | good by group'))
    for w in dict.fromkeys(r['way'] for r in R):
        v = [r for r in R if r['way'] == w]
        J = [judge(r) for r in v]
        c = lambda k: sum(j[k] for j in J)                                                                # noqa: E731
        q = lambda k: '%.2g (%.3g)' % (np.median([float(r[k]) for r in v]), max(float(r[k]) for r in v))   # noqa: E731
        groups = ', '.join('%s %d/%d' % (g, sum(j['good'] for j, r in zip(J, v) if r['group'] == g), sum(r['group'] == g for r in v)) for g in dict.fromkeys(r['group'] for r in v))
        print('%-34s %4d %3d %3.0f%% %4d %5d %5d | %s, %s, %s, %s, %.2f (%.2f) | %s' % (w or 'as it stands', len(v), c('good'), 100 * c('good') / len(v), c('on'), c('soft'), c('safe'), q('peak'), q('hold'), q('traction'), q('raised'),
              np.median([float(r['end']) for r in v]), min(float(r['end']) for r in v), groups))
    return R


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--people')
    p.add_argument('--ways', default='')
    p.add_argument('--out')
    p.add_argument('--workers', type=int, default=4)
    p.add_argument('--summarize', nargs='+')
    a = p.parse_args()
    if a.summarize:
        return summarize(a.summarize)
    who = [k for part in a.people.split(',') for lo, _, hi in [part.partition('-')] for k in range(int(lo), int(hi or lo) + 1)]
    jobs = [(w, k) for k in who for w in a.ways.split(';')]
    with open(a.out, 'x', newline='') as f, mp.get_context('spawn').Pool(a.workers, maxtasksperchild=8) as pool:
        out = csv.DictWriter(f, FIELDS, extrasaction='ignore')
        out.writeheader()
        for r in pool.imap_unordered(episode, jobs):
            out.writerow(r)
            f.flush()
    summarize([a.out])


if __name__ == '__main__':
    main()
