"""The blanket on thick people, on used people: other numbers of the script, the robots or ideal hands (card 411).

    BODY: ASSISTIVE_BODY=real    python -m tools.thick_arms.blanket "1.6 times thicker" 3100-3113 "|;|density=0.2;ideal|;ideal|density=0.2" rows.csv
"""
import csv
import multiprocessing as mp
import os
import sys
import time

os.environ.setdefault('OMP_NUM_THREADS', '1')

import numpy as np                                                                                       # noqa: E402

from tools.blanket_cover.run import people_of                                                            # noqa: E402

FIELDS = ('group', 'way', 'person', 'good', 'good20', 'cover_min', 'head_max', 'head_after', 'cloth_n', 'cloth_rest_n', 'robot_person_n', 'robot_bed_n', 'robots_n', 'seconds_task', 'pose', 'gender', 'radius', 'seconds', 'error')


def episode(job, watch=None):
    from tools.blanket_cover import run, scene
    from tools.compare.others import TASKS
    from tools.other_people.run import SIZE
    from tools.thick_arms.hand import ideal_bases
    group, way, person = job
    t, (who, _, extra) = time.time(), way.partition('|')
    p = scene.person(person)
    row = dict(group=group, way=way, person=person, pose=p.pose, gender=p.gender, error='')
    text = TASKS['blanket']['methods']['script, exact' if who == 'ideal' else 'script'] + ('|' + extra if extra else '') + ''.join('|%s=%s' % kv for kv in SIZE.get(group, {}).items())
    try:
        s = scene.Cover(person, scene.Way(**run.way_of(text)))
        row['radius'] = s.person.radius
        if who == 'ideal':
            ideal_bases(s)
        r = dict(s.run(watch), error='')
        row.update({k: round(float(r[k]), 4) for k in FIELDS if k in r and k != 'error'})
        row.update(good=int(run.good(r, force=10.0)), good20=int(run.good(r)))
    except Exception as x:                                                                               # noqa: BLE001
        row.update(good=0, good20=0, error='%s: %s' % (type(x).__name__, str(x)[:100]))
    return dict(row, seconds=round(time.time() - t))


def main():
    groups, people, ways, out = sys.argv[1:5]
    people = people_of(people)
    assert max(people) < 500000 and os.environ.get('ASSISTIVE_BODY') == 'real' and os.environ.get('ASSISTIVE_FRICTION') == 'true'
    rows, ways = [], ways.split(';')
    with open(out, 'x', newline='') as f, mp.get_context('spawn').Pool(int(os.environ.get('WORKERS', 4)), maxtasksperchild=10) as pool:
        w = csv.DictWriter(f, FIELDS, restval='')
        w.writeheader()
        for r in pool.imap_unordered(episode, [(g, x, p) for p in people for g in groups.split(';') for x in ways]):
            w.writerow(r)
            f.flush()
            rows.append(r)
    for g in groups.split(';'):
        for x in ways:
            v = [r for r in rows if r['group'] == g and r['way'] == x]
            z = [r for r in v if not r['error']]
            print('%-18s %-32s good %d of %d (20 N: %d) | stopped %d | over 10 N %d | under 90 %% covered %d | force median %.1f, at rest %.1f' % (
                g, x, sum(r['good'] for r in v), len(v), sum(r['good20'] for r in v), len(v) - len(z), sum(r['cloth_n'] > 10 for r in z), sum(r['cover_min'] < 0.9 for r in z), np.median([r['cloth_n'] for r in z] or [0]), np.median([r['cloth_rest_n'] for r in z] or [0])))


if __name__ == '__main__':
    main()
