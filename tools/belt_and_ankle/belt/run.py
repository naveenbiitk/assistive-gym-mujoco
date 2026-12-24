"""Puts the belt on many people, lets go, and pulls on its handles.

    python run.py --people 0-29 --ways "dot;fixed;look;ours" --workers 4 --out rows.csv
    python run.py --summarize rows.csv

'dot'    Dot's own script with Dot's narrow belt, whoever sits there (it has no handles, so nothing to pull on)
'fixed'  the belt with handles, put on along Dot's way
'look'   the same way, moved to where this person's back and waist are, with a belt of the right length
'ours'   a way round found for this person, and the strap pulled tight before the hands let go
'robot'  a Franka Panda with a gripper that wraps round the waist (robot.py) instead of ideal hands
More numbers after a bar: 'ours|tight=20|pull=300|wrong=0.02'.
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

FIELDS = ('person', 'way', 'group', 'gender', 'height', 'thickness', 'lean', 'reach', 'sway', 'waist', 'length', 'on', 'good', 'stage', 'why', 'room_mm', 'person_mm', 'chair_mm', 'press_n', 'closed', 'off_mm', 'around', 'upright', 'snug_n', 'loose_mm',
          'ribs_mm', 'rise_mm', 'left_mm', 'strap_n', 'pressed_n', 'dot_ok', 'robot_n', 'arm', 'hinge_nm', 'time', 'seconds', 'error')
SPARE = 0.08                                                             # how much longer than the waist the belt is while it goes on, m
LOW = 0.04                                                               # how far from the waist the belt may sit, m


def episode(job, watch=None):
    from scene import SKIN, Scene, draw
    from steps import dots, ours
    person, way = job
    t0, (base, *more) = time.time(), way.split('|')
    more, row = {k: float(v) for k, v in (x.split('=') for x in more)}, dict(person=person, way=way, on=0, good=0, closed=0, error='')
    try:
        who = draw(person) if person >= 0 else {}
        if base == 'dot':
            from dot_people import run
            r = run(person)
            b, low = r['final'], 1000 * (r['final']['mean_height'] - r['waist_z'])
            row.update({k: r['person'][k] if isinstance(r['person'][k], str) else round(r['person'][k], 3) for k in ('group', 'gender', 'height', 'thickness', 'lean', 'reach', 'sway')}, waist=round(r['waist'], 3), length=0.88,
                       person_mm=round(1000 * r['min_tool_clearance_m']), chair_mm=round(1000 * r['min_chair_tool_clearance_m']), press_n=round(r['peak']['belt_human'] + r['peak']['pads_human'], 1), closed=int(r['buckle']))
            why, stage = r['why'], r['stage']
            if r['stage_completed']:
                row.update(off_mm=round(low), around=round(b['angular_coverage'], 3), upright=round(b['min_width_vertical'], 2), loose_mm=round(1000 * (0.88 - r['waist'] - 2 * np.pi * SKIN)))
                why = ('a hand goes into the person' if r['min_tool_clearance_m'] < -0.001 else 'a hand goes into the chair' if r['min_chair_tool_clearance_m'] < -0.001 else 'not all round' if b['angular_coverage'] < 0.95 else
                       'twisted' if b['min_width_vertical'] < 0.5 else 'not at the waist' if abs(low) > 1000 * LOW else '')
                row['on'], stage = int(not why), 'end' if why else ''
            row.update(why=why, stage=stage, dot_ok=int(r['passed']), seconds=round(time.time() - t0, 1))
            return row
        s = Scene(who)
        need = s.waist + 2 * np.pi * SKIN
        belt = dict(length=need + more.get('spare', 0.10 if base == 'robot' else SPARE)) if base in ('look', 'ours', 'robot') else dict(length=0.88)
        s = Scene(who, belt)
        row.update({k: s.who[k] if isinstance(s.who[k], str) else round(s.who[k], 3) for k in ('group', 'gender', 'height', 'thickness', 'lean', 'reach', 'sway')}, waist=round(s.waist, 3), length=round(belt['length'], 3))
        if base == 'robot':
            import gripper
            import robot
            P, room = gripper.way(s)
            s = robot.RobotScene(who, belt, P, more)
            s.room = room
            if s.off_by > 0.002:
                s.why = 'the arm does not reach that far'
        r = (None if s.why else robot.robotic(s, more, watch)) if base == 'robot' else ours(s, more, watch) if base == 'ours' else dots(s, base == 'look', more, watch)
        row.update(person_mm=round(1000 * s.near_person), chair_mm=round(1000 * s.near_chair), press_n=round(s.peak['belt'] + s.peak['hard'], 1), closed=int(s.d.eq_active[s.buckle]), room_mm=round(1000 * getattr(s, 'room', 0)),
                   time=round(float(s.d.time), 1))
        if base == 'robot':
            row.update(robot_n=round(s.peak['robot'] + s.peak['robot_chair'], 1), arm=round(float((s.most / robot.TOP).max()), 2), hinge_nm=round(s.most_hinge, 1), person_mm='', chair_mm='')
        if r is None:
            row.update(stage=s.stage, why=s.why)
        else:
            b, d, a = r['before'], r['during'], r['after']
            low = 1000 * (b['z'] - s.waist_z)
            row.update(off_mm=round(low), around=round(b['around'], 3), upright=round(b['upright'], 2), snug_n=round(r['snug']['tension'], 1), loose_mm=round(1000 * (belt['length'] - r['short'] - need)))
            row['on'] = int(b['around'] >= 0.95 and b['upright'] >= 0.5 and abs(low) <= 1000 * LOW)
            why = '' if row['on'] else 'not all round' if b['around'] < 0.95 else 'twisted' if b['upright'] < 0.5 else 'not at the waist'
            if d is not None:
                row.update(ribs_mm=round(1000 * (s.ribs_z - s.waist_z)), rise_mm=round(1000 * (d['z'] - s.waist_z)), strap_n=round(r['tension']), pressed_n=round(r['pressed']['belt'] + r['pressed']['hard']))
                if a is not None:
                    row['left_mm'] = round(1000 * (a['z'] - s.waist_z))
                stays = a is not None and d['around'] >= 0.95 and d['upright'] >= 0.3 and d['z'] <= s.ribs_z
                row['good'] = int(row['on'] and stays)
                why = why or ('' if stays else 'slides up over the widest part of the ribs' if a is not None and d['z'] > s.ribs_z else 'comes off')
            row.update(why=why, stage='end' if why else '')
    except Exception as x:                                                                               # noqa: BLE001
        row['error'] = '%s: %s' % (type(x).__name__, str(x)[:150])
    row['seconds'] = round(time.time() - t0, 1)
    return row


def summarize(path):
    from collections import Counter
    with open(path) as f:
        R = list(csv.DictReader(f))
    for w in dict.fromkeys(r['way'] for r in sorted(R, key=lambda r: ('dot', 'fixed', 'look', 'ours', 'robot').index(r['way'].split('|')[0]))):
        S = [r for r in R if r['way'] == w]
        n, on, good = len(S), sum(int(r['on']) for r in S), sum(int(r['good']) for r in S)
        print('%s: on and at the waist %.0f %% (%d of %d), also holds the pull %.0f %% (%d); errors %d' % (w, 100 * on / n, on, n, 100 * good / n, good, sum(bool(r['error']) for r in S)))
        for key, bins in (('group', None), ('gender', None), ('height', (0.967, 1.033)), ('thickness', (0.983, 1.117))):
            G = {}
            for r in S:
                b = r[key] if bins is None else ('low', 'middle', 'high')[int(np.digitize(float(r[key]), bins))]
                G.setdefault(b, []).append(r)
            print('   %-9s' % key, ', '.join('%s %.0f %% on, %.0f %% good (%d, %d of %d)' % (b, 100 * np.mean([int(r['on']) for r in v]), 100 * np.mean([int(r['good']) for r in v]), sum(int(r['on']) for r in v), sum(int(r['good']) for r in v), len(v)) for b, v in sorted(G.items())))
        q = lambda k: np.array([float(r[k]) for r in S if r[k] not in ('', None)])                       # noqa: E731
        if len(q('off_mm')):
            print('   height against the waist: median %.0f mm; press on the way: most %.1f N' % (np.median(q('off_mm')), q('press_n').max()), end='')
            print('; pull: up by median %.0f, most %.0f mm, strap median %.0f, most %.0f N' % (np.median(q('rise_mm')), q('rise_mm').max(), np.median(q('strap_n')), q('strap_n').max()) if len(q('rise_mm')) else '')
        print('   not good:', ', '.join('%s, %s %d' % (*k, v) for k, v in Counter((r['stage'] or r['error'][:60], r['why'][:40]) for r in S if r['why'] or r['error']).most_common()))


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('--people')
    a.add_argument('--ways', default='dot;fixed;look;ours')
    a.add_argument('--workers', type=int, default=4)
    a.add_argument('--out')
    a.add_argument('--summarize')
    a = a.parse_args()
    if a.summarize:
        return summarize(a.summarize)
    people = [int(x) for x in a.people.split(',')] if ',' in a.people else list(range(int(a.people.rsplit('-', 1)[0]), int(a.people.rsplit('-', 1)[1]) + 1)) if '-' in a.people[1:] else [int(a.people)]
    jobs, done = [(p, w) for p in people for w in a.ways.split(';')], set()
    if os.path.exists(a.out):                                            # go on where it stopped
        with open(a.out) as f:
            done = {(int(r['person']), r['way']) for r in csv.DictReader(f)}
    with open(a.out, 'a', newline='') as f, mp.get_context('spawn').Pool(a.workers, maxtasksperchild=20) as pool:
        w = csv.DictWriter(f, FIELDS)
        if not done:
            w.writeheader()
        for r in pool.imap_unordered(episode, [j for j in jobs if j not in done]):
            w.writerow(r)
            f.flush()
    summarize(a.out)


if __name__ == '__main__':
    main()
