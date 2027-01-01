"""Towel, bib and blanket on thick bodies: the common command's scripts with a change, with the robots or with ideal hands (card 418). Goes on where it stopped.

    export ASSISTIVE_FRICTION=true ASSISTIVE_BODY=real
    python -m tools.thick_bodies.run --task towel --targets chest --people 516000-516020 --bodies "usual;1.6;real" --ways "|;|chin=0.03;ideal|chin=0.03" --out rows.csv
    python -m tools.thick_bodies.run --summarize rows.csv

Bodies: 'usual' is the scene's own draw (0.92 to 1.12 times the gym's body), '1.6' that many times thicker all over as in card 396, '1.6 shaped' the same with a neck
and shoulders that grow as real ones do, 'real' every part from the tables in sizes.py. A way is who moves the cloth ('' the two robots, 'ideal' ideal hands, 'simple' the robots with card 390's simple control, bib and blanket only) and, after |, what changes in the script.
"""
import argparse
import csv
import multiprocessing as mp
import os
import time

os.environ.setdefault('OMP_NUM_THREADS', '1')

import numpy as np                                                                                       # noqa: E402

from assistive_mujoco import closed                                                                     # noqa: E402
from tools.blanket_cover.run import people_of                                                            # noqa: E402
from tools.thick_bodies.sizes import body, thicker, waist                                                # noqa: E402

FIELDS = ('task', 'target', 'body', 'way', 'person', 'good', 'good15', 'share', 'peak_n', 'rest_n', 'neck_n', 'face', 'face_after', 'robot_person_n', 'robots_n', 'robot_scene_n', 'grip_n', 'magnet', 'pose', 'gender', 'trunk', 'waist_cm', 'why', 'seconds_task', 'seconds', 'error')
NEW = range(563000, 563500)                                             # card 415's, for its one test; 555000 to 555499 were card 424's and are used now
LOCKED = frozenset(p for lo, hi in closed.PEOPLE for p in range(lo, hi + 1))


TOWEL = 'bed_down=0.25|lay_ridge=0.4|follow=0.2|early=0.08|chin=0.04|fit=0.95'      # the repair of the towel; 'after' stands for it


TOWEL_2 = TOWEL + '|only_high=True'                                      # the second test's; 'after2' stands for it
IN_BED = '|in_bed=True'                                                 # card 424: the person lies in the bed
CLEAR = '|clear=0.06'                                                   # card 424: hands and bases stay clear of a wide body
NECK = '|lay_ridge=0.25|yields=5|fit=0.98|least=0.03|chin=0.055'         # card 424, chest only: the hands go lower beside the body and give way when the towel pulls
HIGHER = 'over=0.1'                                                     # card 415, the bib: the straps pass the shoulders 10 cm higher and go down behind the head; 'higher' stands for it
SOFTER = '|spread=-0.08|taut=0.0|bed_down=0.12|above_body=0.25'                                                # card 415, the blanket: the hands come together while they go down; 'softer' stands for it with ``lies``
CUT = '|notch=(0.10,0.1,0.3)'                                           # card 424, chest only: a cut-out for the neck, 10 cm deep, 20 to 60 cm wide


def words(way, target):
    """The short names of the ways: 'after' and 'after2' (card 418), then each with one thing more: 'bed2', 'clear2', 'low2' (hands lower, straight towel), 'cut2' (all of card 424)."""
    full = {'after2': TOWEL_2, 'bed2': TOWEL_2 + IN_BED, 'clear2': TOWEL_2 + IN_BED + CLEAR}
    full['low2'] = full['clear2'] + (NECK if target == 'chest' else '')
    full['cut2'] = full['clear2'] + (NECK + CUT if target == 'chest' else '')
    if target == 'blanket':                                             # the lighter blanket of card 411
        full = {'light': 'density=0.2', 'bed2': 'density=0.2' + IN_BED, 'clear2': 'density=0.2' + IN_BED + CLEAR, 'down2': 'density=0.2|bed_down=0.25|only_high=True' + IN_BED + CLEAR}
    if target in ('bib', 'blanket'):                                    # card 415: friction of dry and of moist skin; the common script's own blanket of 0.32 kg per square metre
        full.update(dry='friction=0.45', moist='friction=0.65', wet='friction=0.9', higher=HIGHER, lies=(IN_BED + CLEAR)[1:], softer=(IN_BED + CLEAR + SOFTER)[1:])
        for k in ('dry', 'moist', 'wet', 'higher', 'lies', 'softer'):
            way = way.replace(k, full[k])
    full['after'] = TOWEL
    for k in ('after2', 'bed2', 'clear2', 'low2', 'cut2', 'light', 'down2', 'after'):
        way = way.replace(k, full.get(k, k))
    return way


def person_of(task, seed):
    if task == 'bib':
        from tools.bib_place.scene import person
    else:
        from tools.blanket_cover.scene import person
    return person(seed)


def of_body(name, seed, p):
    """(text for the way, thickness of the trunk)."""
    if name == 'usual':
        return '', p.radius
    if name in ('short', 'tall'):                                       # as in card 396
        return '|tall=%s' % {'short': 0.89, 'tall': 1.11}[name], p.radius
    if name == 'real':
        b = body(seed, p.gender)
        return '|body=%s' % (b,), b[1]
    times, _, shaped = name.partition(' ')
    return '|thick=%s' % times + ('|body=%s' % (thicker(float(times)),) if shaped else ''), float(times)


def simple_text():
    """Card 390's tuned simple control for the blanket: straight lines through the measured places, no look at the cloth."""
    from tools.classic.beds import bed_numbers
    from tools.classic.numbers import numbers
    v = bed_numbers('follows', numbers('blanket', 'follows'))
    return ''.join('|%s=%r' % (k, x) for k, x in dict(v, sees=None).items())


def simple_bib(seed, way):
    """The same for the bib."""
    from tools.bib_place.scene import Bib, Way
    from tools.classic import beds
    from tools.classic.numbers import numbers
    v = numbers('bib', 'follows')
    way.update(speed=v['speed'], high=v['high'], pass_by=v['beside'], down=v['down'], corridor=0.0, wrong=beds.WRONG)
    s = Bib(seed, Way(**way))
    s.simple, s.behind = s.view.neck + s.off, v['behind']

    def run(watch=None):
        del s.run                                                        # from here on the scene's own, which run_bib calls
        return beds.run_bib(s)
    s.run = run
    return s


def scene_of(task, target, name, way, seed):
    from tools.compare.others import TASKS
    who, _, extra = words(way, target or task).partition('|')
    p = person_of(task, seed)
    more, trunk = of_body(name, seed, p)
    text = TASKS[task]['methods']['script, exact' if who == 'ideal' else 'script'] + (simple_text() if who == 'simple' and task == 'blanket' else '') + ('|' + extra if extra else '') + more
    if task == 'towel':
        from tools.towel import run
        from tools.towel.scene import Lay, Way
        w = run.way_of(text)
        w['length'] = w.pop('lengths', {}).get(target, w.get('length', Way.length))
        s = Lay(seed, target, Way(**w))
    elif task == 'blanket':
        from tools.blanket_cover import run
        from tools.blanket_cover.scene import Cover, Way
        s = Cover(seed, Way(**run.way_of(text)))
    else:
        from tools.bib_place import run
        from tools.bib_place.scene import Bib, Way
        s = Bib(seed, Way(**run.way_of(text))) if who != 'simple' else simple_bib(seed, run.way_of(text))
    if who == 'ideal':
        from tools.thick_bodies.hands import ideal
        ideal(s, 'towel' if task == 'blanket' else task)
    return run, s, p, trunk


def episode(job, watch=None):
    task, target, name, way, seed = job
    t = time.time()
    row, s = dict(task=task, target=target, body=name, way=way, person=seed, error=''), None
    try:
        run, s, p, trunk = scene_of(task, target, name, way, seed)
        row.update(pose=p.pose if task != 'bib' else p.posture, gender=p.gender, trunk=round(trunk, 3), waist_cm=round(waist(trunk, p.gender), 1))
        r = dict(s.run(watch), error='')
        r['target_min'] = r['cover_min']
        row.update(good=int(run.good(r, force=10.0)), good15=int(run.good(r, force=15.0)), share=r['cover_min'], peak_n=r['cloth_n'], rest_n=r['cloth_rest_n'], face=r['head_max' if task != 'bib' else 'face_max'], face_after=r.get('head_after', ''),
                   neck_n=r.get('neck_n', ''), robot_person_n=r['robot_person_n'], robots_n=r['robots_n'], robot_scene_n=r['robot_bed_n' if task != 'bib' else 'robot_chair_n'], grip_n=r['grip_n'], magnet=r.get('magnet', ''), seconds_task=r['seconds_task'])
    except Exception as x:                                                                               # noqa: BLE001
        row.update(good=0, good15=0, error='%s: %s' % (type(x).__name__, str(x)[:100]))
        if s is not None:
            row.update(peak_n=s.peak['cloth'], grip_n=s.peak['grip'], robot_person_n=s.peak.get('robot_person', ''))
        return dict({k: round(float(v), 4) if isinstance(v, float) else v for k, v in row.items()}, why='stopped', seconds=round(time.time() - t))
    face = r['head_max'] > 0.10 or r['head_after'] > 0.02 if task != 'bib' else r['face_max'] > 0.02
    why = [w for w, x in (('too little covered', r['cover_min'] < 0.9), ('face covered', face), ('over 10 N', r['cloth_n'] > 10), ('over 2 N on the neck', task == 'bib' and r['neck_n'] > 2),
                          ('robot on the person', r['robot_person_n'] > 1), ('robot on bed or chair', row['robot_scene_n'] > 5), ('robots touch', r['robots_n'] > 1), ('magnets did not hold', task == 'bib' and r.get('magnet', 2) < 2)) if x]
    return dict({k: round(float(v), 4) if isinstance(v, (float, np.floating)) else v for k, v in row.items()}, why=', '.join(why), seconds=round(time.time() - t))


def summarize(path, groups=('target', 'body', 'way')):
    with open(path) as f:
        rows = list(csv.DictReader(f))
    keys = dict.fromkeys(tuple(r[k] for k in groups) for r in rows)
    for key in sorted(keys, key=lambda k: (k[:-1], list(keys).index(k))):
        v = [r for r in rows if tuple(r[k] for k in groups) == key]
        z = [r for r in v if not r['error']]
        a = lambda k: np.array([float(r[k]) for r in z] or [0])                                          # noqa: E731
        n = {}
        for r in v:
            for w in r['why'].split(', '):
                if w:
                    n[w] = n.get(w, 0) + 1
        print('%-34s %-8s good %3.0f %% (%d of %d), 15 N %d | covered %.0f %% | force median %.1f, most %.1f | %s' % (' '.join(key[:-1]).strip() + ' | ' + key[-1], '', 100 * np.mean([int(r['good']) for r in v]), sum(int(r['good']) for r in v), len(v), sum(int(r['good15']) for r in v),
              100 * a('share').mean(), np.median(a('peak_n')), a('peak_n').max(), ', '.join('%s %d' % x for x in n.items())))


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('--task', choices=('towel', 'bib', 'blanket'))
    a.add_argument('--targets', default='chest;middle;lower legs')
    a.add_argument('--people')
    a.add_argument('--bodies', default='usual;1.3;1.6;real')
    a.add_argument('--ways', default='|')
    a.add_argument('--workers', type=int, default=4)
    a.add_argument('--test', action='store_true', help='the one test: only this may run people 563000 to 563499')
    a.add_argument('--out')
    a.add_argument('--summarize')
    a = a.parse_args()
    if a.summarize:
        return summarize(a.summarize)
    people = people_of(a.people)
    assert not set(people) & set(LOCKED), 'locked for the final test'
    assert a.test or not set(people) & set(NEW), 'new people are for the one test'
    assert os.environ.get('ASSISTIVE_BODY') == 'real' and os.environ.get('ASSISTIVE_FRICTION') == 'true'
    done, new = set(), not os.path.exists(a.out)
    if not new:
        with open(a.out) as f:
            done = {(r['task'], r['target'], r['body'], r['way'], int(r['person'])) for r in csv.DictReader(f)}
    jobs = [j for p in people for t in (a.targets.split(';') if a.task == 'towel' else ('',)) for b in a.bodies.split(';') for w in a.ways.split(';') for j in [(a.task, t, b, w, p)] if j not in done]
    with open(a.out, 'a', newline='') as f, mp.get_context('spawn').Pool(a.workers, maxtasksperchild=8) as pool:
        w = csv.DictWriter(f, FIELDS, restval='')
        if new:
            w.writeheader()
        for r in pool.imap_unordered(episode, jobs):
            w.writerow(r)
            f.flush()
    summarize(a.out)


if __name__ == '__main__':
    main()
