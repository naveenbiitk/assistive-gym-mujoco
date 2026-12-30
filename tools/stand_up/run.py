"""Helps many people up from their chair, in several ways, and writes one row for each.

    python run.py --people 900000-900039 --ways "robot|ours;robot|up;hands|ours" --workers 4 --out rows.csv
    python run.py --summarize rows.csv

First word: who pulls, 'hands' (ideal hands) or 'robot' (robot.py). Second: the way (help.py). Then numbers: 'robot|ours|fixed=0.3', 'hands|lead|time=5'.
'who.' changes the person: 'robot|ours|who.can=0.45'. Goes on where it stopped when the file is already there.
"""
import argparse
import csv
import multiprocessing as mp
import os
import sys
import time

os.environ.setdefault('OMP_NUM_THREADS', '1')
os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import numpy as np                                                                                       # noqa: E402

FIELDS = ('person', 'way', 'group', 'good', 'why', 'stands', 'fell', 'seat', 'told', 'gender', 'height', 'thickness', 'kg', 'seat_m', 'can', 'uneven', 'lazy', 'grip', 'time_up', 'pull', 'pull_up', 'hook_n', 'robot_work',
          'belt_mm', 'ribs_mm', 'strap_n', 'press_n', 'chest_n', 'slip_mm', 'lean', 'speed', 'drop', 'bump', 'hooked', 'touch_n', 'chair_n', 'arm', 'joint_speed', 'plan_load', 'plan_room_mm', 'steady_mm', 'fails', 'time', 'seconds', 'error')
LONGEST, STAYS = 14.0, 4.0                                             # s: most time for one try; how long the person has to stay up


def episode(job, watch=None):
    from help import WAYS
    from people import draw
    from scene import DT, EVERY, Scene
    person, name = job
    t0, (puller, way, *more) = time.time(), name.split('|')
    more = {k: float(v) for k, v in (x.split('=') for x in more)}
    who, row = draw(person), dict(person=person, way=name, good=0, stands=0, fell=0, error='')
    try:
        for k in [k for k in more if k.startswith('who.')]:
            who[k[4:]] = more.pop(k)
        if who.get('both'):                                            # the worst case: both knees go soft half way up and stay so
            who.update(gives_way=0.3 + 0.4 * (person % 10) / 9, soft=99.0)
        robot = None
        if puller == 'robot':
            from robot import Robot
            keep = os.environ.get('STAND_UP_PLANS')
            robot = Robot(Scene, who, dict(keep=os.path.join(keep, '%d.npz' % person) if keep else None))
        s = Scene(who, robot=robot, snug=more.pop('snug', 50.0))
        hands = WAYS[way](s, **more)
        w, P, best = s.will, s.wish, dict.fromkeys(('pull', 'up', 'hook', 'strap', 'press', 'chest', 'touch', 'chair', 'speed', 'lean', 'high', 'drop', 'bump'), 0.0)
        best.update(belt=-9.0, steady=9.0, low=9.0)
        up0, feet0, log = float(w.d.subtree_com[w.root][2]), s.d.geom_xpos[[s.m.geom(w.m.geom(g).name).id for g in w.sole.ravel()]].copy(), []
        mem = dict(work=0.0, z=w.d.xpos[w.hips][2], since=None, up_at=None)

        def look(s):
            if s.k % EVERY == 0:
                f = robot.pulling(s) if robot is not None else s.pull[[0, 3]]
                mem['work'] += float((s.pull[[0, 3]] * hands.v).sum()) * EVERY * DT
                share, z = P.share(), w.d.xpos[w.hips][2]
                q = s.d.qpos[w.bq]
                lean, vz = 2 * np.arctan2(q[4], q[3]), (z - mem['z']) / (EVERY * DT)
                mem['z'] = z
                every, chest = s.press()
                belt = s.belt()[0] - s.belt0
                n = np.linalg.norm(s.pull, axis=1).sum()
                for k, v in (('pull', n), ('up', s.pull[:, 2].sum()), ('hook', np.linalg.norm(f, axis=1).max()), ('strap', s.tension), ('press', every), ('chest', chest), ('speed', vz), ('lean', abs(lean)), ('high', share), ('belt', belt)):
                    best[k] = max(best[k], v)
                best['low'] = min(best['low'], share)
                best['drop'] = max(best['drop'], best['high'] - share)
                if best['high'] > 0.2 and share < 0.1:
                    best['bump'] = max(best['bump'], -vz)
                if robot is not None:
                    a, b = robot.touch(s)
                    best['touch'], best['chair'], best['steady'] = max(best['touch'], a), max(best['chair'], b), min(best['steady'], robot.steady(s))
                ok = share > 0.9 and abs(lean) < 0.35
                mem['since'] = (mem['since'] if mem['since'] is not None else s.d.time) if ok else None
                if ok and mem['up_at'] is None:
                    mem['up_at'] = s.d.time - s.t0
                log.append((s.d.time - s.t0, share, lean, n / w.weight, belt))
            if watch is not None:
                watch(s)
        while s.d.time - s.t0 < LONGEST and best['low'] > -0.25 and not (mem['since'] is not None and s.d.time - mem['since'] > STAYS):
            if not s.step(0.1, hands, look):
                raise RuntimeError('unstable')
        share = P.share()
        stands = mem['since'] is not None and s.d.time - mem['since'] > min(STAYS, 2.0)
        ribs = s.belt()[2] - s.belt0
        fell = best['low'] <= -0.25
        slip = float(np.median(np.linalg.norm((s.d.geom_xpos[[s.m.geom(w.m.geom(g).name).id for g in w.sole.ravel()]] - feet0)[:, :2], axis=1).reshape(2, 4), axis=1).max())      # along the floor; a heel that comes up is not a slide
        gain = w.weight * (float(w.d.subtree_com[w.root][2]) - up0)
        why = ('falls' if fell else 'back on the seat' if not stands and abs(share) < 0.12 else 'does not get up' if not stands else 'the belt slides up to the ribs' if best['belt'] > ribs - 0.02 else
               'the feet slide' if slip > 0.05 else 'drops on the way' if best['drop'] > 0.25 else 'the robot presses on the person' if best['touch'] > 10 else '')
        row.update({k: who[k] if isinstance(who[k], str) else round(who[k], 3) for k in ('group', 'gender', 'height', 'thickness', 'can', 'uneven', 'lazy', 'grip')}, seat_m=round(who['seat'], 3), kg=round(w.mass, 1), good=int(not why), why=why,
                   stands=int(stands), fell=int(fell), seat=int(not stands and not fell and abs(share) < 0.12), told=int(P.told is not None), time_up='' if mem['up_at'] is None else round(mem['up_at'], 2), pull=round(best['pull'] / w.weight, 3),
                   pull_up=round(best['up'] / w.weight, 3), hook_n=round(best['hook']), robot_work=round(mem['work'] / gain, 3) if stands else '', belt_mm=round(1000 * best['belt']), ribs_mm=round(1000 * ribs),
                   strap_n=round(best['strap']), press_n=round(best['press']), chest_n=round(best['chest']), slip_mm=round(1000 * slip), lean=round(best['lean'], 2), speed=round(best['speed'], 2), drop=round(best['drop'], 2), bump=round(best['bump'], 2),
                   fails=w.fails, time=round(float(s.d.time - s.t0), 1))
        if robot is not None:
            row.update(hooked=int(robot.hooked), touch_n=round(best['touch'], 1), chair_n=round(best['chair'], 1), arm=round(float(robot.most.max()), 2), joint_speed=round(robot.fast, 2), plan_load=round(robot.load, 2),
                       plan_room_mm=round(1000 * robot.room), steady_mm=round(1000 * best['steady']))
            if not robot.hooked:
                row.update(good=0, why='the hooks did not reach the handles')
        episode.log = np.array(log)
    except Exception as x:                                                                               # noqa: BLE001
        row['error'] = '%s: %s' % (type(x).__name__, str(x)[:150])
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
        G = {g: [r for r in S if r['group'] == g] for g in sorted({r['group'] or '?' for r in S})}
        print('%s: good %.0f %% (%d of %d), stands %d, falls %d, back on the seat %d; errors %d' % (w, 100 * good / n, good, n, q('stands').sum(), q('fell').sum(), q('seat').sum(), sum(bool(r['error']) for r in S)))
        if brief:
            continue
        print('   ' + ', '.join('%s %d of %d' % (g, sum(int(r['good']) for r in v), len(v)) for g, v in G.items()))
        for k, u in (('time_up', 's'), ('pull', 'of the weight'), ('robot_work', 'of the work'), ('belt_mm', 'mm'), ('hook_n', 'N'), ('strap_n', 'N'), ('chest_n', 'N'), ('speed', 'm/s'), ('bump', 'm/s'), ('touch_n', 'N'), ('arm', 'of a joint'), ('joint_speed', ''), ('steady_mm', 'mm')):
            v = q(k)
            if len(v):
                print('   %s: middle %.3g, least %.3g, most %.3g %s' % (k, np.median(v), v.min(), v.max(), u))
        print('   not good:', ', '.join('%s %d' % x for x in Counter(r['why'] or r['error'][:60] for r in S if not int(r['good'])).most_common()), [int(r['person']) % 10000 for r in S if not int(r['good'])][:30])


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('--people')
    a.add_argument('--ways', default='hands|ours')
    a.add_argument('--workers', type=int, default=4)
    a.add_argument('--out')
    a.add_argument('--brief', action='store_true')
    a.add_argument('--summarize')
    a = a.parse_args()
    if a.summarize:
        return summarize(a.summarize, a.brief)
    people = [int(x) for x in a.people.split(',')] if '-' not in a.people else list(range(int(a.people.split('-')[0]), int(a.people.split('-')[1]) + 1))
    jobs, done = [(p, w) for w in a.ways.split(';') for p in people], set()
    if os.path.exists(a.out):
        with open(a.out) as f:
            done = {(int(r['person']), r['way']) for r in csv.DictReader(f)}
    with open(a.out, 'a', newline='') as f, mp.get_context('spawn').Pool(a.workers, maxtasksperchild=20) as pool:
        w = csv.DictWriter(f, FIELDS)
        if not done:
            w.writeheader()
        for r in pool.imap_unordered(episode, [j for j in jobs if j not in done]):
            w.writerow(r)
            f.flush()
    summarize(a.out, a.brief)


if __name__ == '__main__':
    main()
