"""The whole routine for many people, one row for each: belt from the stand, round the person, shut, tight, handles, up.

    python run.py --people 1300000-1300019 --ways "robot|ours;robot|joined" --workers 4 --out rows.csv
    python run.py --summarize rows.csv

First word: who does it, 'robot' (two UR30 arms, robot.py) or 'hands' (an ideal hand carries the gripper, ideal hands pull). Second: 'ours' (checks between the links and a second try),
'nochecks' (the same without any check), 'joined' (the two finished halves as they were, one after the other). Then numbers: 'robot|ours|err=2'; 'who.' changes the person.
Goes on where it stopped when the file is already there.
"""
import argparse
import csv
import multiprocessing as mp
import os
import pickle
import sys
import time
import warnings

os.environ.setdefault('OMP_NUM_THREADS', '1')
os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
warnings.filterwarnings('ignore')

import numpy as np                                                                                       # noqa: E402

FIELDS = ('person', 'way', 'body', 'group', 'good', 'link', 'why', 'on', 'stands', 'fell', 'tries', 'gender', 'height', 'thickness', 'kg', 'seat_m', 'can', 'uneven', 'lazy', 'grip', 'waist', 'size', 'room_mm', 'magnets', 'picks', 'presses', 'gave_way_mm', 'press_n', 'robot_n', 'chair_n',
          'at_mm', 'around', 'upright', 'snug_n', 'loose_n', 'tight_n', 'tighter', 'gave_mm', 'hook_tries', 'path_mm', 'first_end', 'first_high', 'time_up', 'pull', 'hook_n', 'robot_work', 'belt_mm', 'ribs_mm', 'slip_mm', 'drop', 'bump', 'chest_n', 'arm', 'joint_speed',
          'steady_mm', 'time', 'seconds', 'error')
LOW, HIGH, ROBOT_N = 0.06, 0.04, 10.0                                  # the belt may sit this far below or above the waist, m; what may press on the person while it goes on, N


def files(name):
    keep = os.environ.get('CHAIN_KEEP')
    if keep:
        os.makedirs(keep, exist_ok=True)
        return os.path.join(keep, name)


def episode(job, watch=None, more_watch=None):
    import person as PP
    import robot as RB
    import routine as RR
    from place import Place
    person, name = job
    t0, (who_does, way, *more) = time.time(), name.split('|')
    more = {k: float(v) for k, v in (x.split('=') for x in more)}
    row = dict(person=person, way=name, body=PP.BODY, good=0, on=0, stands=0, fell=0, error='')
    try:
        who = PP.draw(person)
        for k in [k for k in more if k.startswith('who.')]:
            who[k[4:]] = more.pop(k)
        if who.get('both'):                                            # the worst case: both knees go soft half way up and stay so
            who.update(gives_way=0.3 + 0.4 * (person % 10) / 9, soft=99.0)
        err = more.pop('err', 1.0)
        plan = RR.Plan(who, err, files('way_%d_%g.npz' % (person, err)))
        rob = RB.Robot(plan) if who_does == 'robot' else None
        s = Place(who, plan.L, rob, RB.STAND)
        r = RR.Routine(s, plan, watch=watch, checks=way == 'ours', way=way, **more)
        r.run()
        row.update(r.row())
        row.update({k: who[k] if isinstance(who[k], str) else round(who[k], 3) for k in ('group', 'gender', 'height', 'thickness', 'can', 'uneven', 'lazy', 'grip')}, seat_m=round(who['seat'], 3), kg=round(s.will.mass, 1), waist=round(s.waist.girth, 3), size=plan.L,
                   room_mm=round(1000 * plan.room), time=round(float(s.d.time), 1))
        if rob is not None:
            row.update(arm=round(float(rob.most.max()), 2), joint_speed=round(rob.fast, 2), path_mm=round(1000 * getattr(rob, 'path_room', 9)))
        episode.last = s, r
    except Exception as x:                                                                               # noqa: BLE001
        import traceback
        row['error'] = '%s: %s | %s' % (type(x).__name__, str(x)[:150], traceback.format_exc().strip().split('\n')[-3].strip()[:120])
        if os.environ.get('LOUD'):
            traceback.print_exc()
    row['seconds'] = round(time.time() - t0, 1)
    return row


def summarize(path, brief=False):
    from collections import Counter
    with open(path) as f:
        R = list(csv.DictReader(f))
    for w in dict.fromkeys(r['way'] for r in R):
        S = [r for r in R if r['way'] == w]
        n, q = len(S), lambda k: np.array([float(r[k]) for r in S if r[k] not in ('', None)])            # noqa: E731,B023
        good = sum(int(r['good']) for r in S)
        print('%s: good %.0f %% (%d of %d), belt on %d, stands %d, falls %d; errors %d' % (w, 100 * good / n, good, n, q('on').sum(), q('stands').sum(), q('fell').sum(), sum(bool(r['error']) for r in S)))
        print('   not good:', ', '.join('%s: %s %d' % (*x, c) for x, c in Counter((r['link'], r['why'] or r['error'][:80]) for r in S if not int(r['good'])).most_common()), [int(r['person']) % 10000 for r in S if not int(r['good'])][:40])
        if brief:
            continue
        G = {g: [r for r in S if r['group'] == g] for g in sorted({r['group'] or '?' for r in S})}
        print('   ' + ', '.join('%s %d of %d' % (g, sum(int(r['good']) for r in v), len(v)) for g, v in G.items()), '| more than one try', int((q('tries') > 1).sum()))
        for k in ('press_n', 'robot_n', 'at_mm', 'snug_n', 'loose_n', 'tight_n', 'gave_mm', 'hook_tries', 'path_mm', 'time_up', 'pull', 'hook_n', 'robot_work', 'belt_mm', 'chest_n', 'bump', 'arm', 'joint_speed', 'steady_mm', 'time', 'seconds'):
            v = q(k)
            if len(v):
                print('   %-11s middle %.3g, least %.3g, most %.3g' % (k, np.median(v), v.min(), v.max()))


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('--people')
    a.add_argument('--ways', default='robot|ours')
    a.add_argument('--workers', type=int, default=4)
    a.add_argument('--out')
    a.add_argument('--brief', action='store_true')
    a.add_argument('--summarize')
    a = a.parse_args()
    if a.summarize:
        return summarize(a.summarize, a.brief)
    people = [int(x) for x in a.people.split(',')] if '-' not in a.people else list(range(int(a.people.split('-')[0]), int(a.people.split('-')[1]) + 1))
    jobs, done = [(p, w) for p in people for w in a.ways.split(';')], set()
    if os.path.exists(a.out):
        with open(a.out) as f:
            done = {(int(r['person']), r['way']) for r in csv.DictReader(f)}
    new = not done
    with open(a.out, 'a', newline='') as f, mp.get_context('spawn').Pool(a.workers, maxtasksperchild=8) as pool:
        w = csv.DictWriter(f, FIELDS)
        if new:
            w.writeheader()
        for r in pool.imap_unordered(episode, [j for j in jobs if j not in done]):
            w.writerow(r)
            f.flush()
    summarize(a.out, a.brief)


if __name__ == '__main__':
    main()
