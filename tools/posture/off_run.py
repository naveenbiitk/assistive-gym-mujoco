"""Sleeve off with the script and with a planned posture, the same people for every way (card 419). Goes on where it stopped.

    ASSISTIVE_FRICTION=true python -m tools.posture.off_run --people 510000-510099 --ways "script;plan" --out rows.csv

Robot and arm in turn with the person's number, as in the common command (tools/compare/others.py). ``--people`` numbers or first-last, with commas.
"""
import argparse
import csv
import math
import multiprocessing as mp
import os

os.environ.setdefault('OMP_NUM_THREADS', '1')

from tools.dressing_path.run import ROBOTS                                                               # noqa: E402

FIELDS = ('person', 'robot', 'arm', 'way', 'good', 'good15', 'start', 'rings_left', 'off_n', 'off_cloth_n', 'off_robot_n', 'grip_n', 'link_n', 'mount_n', 'touch', 'down_n', 'reach_n', 'pull_n', 'before_n', 'off_steps', 'miss',
          'asked', 'asked_grip', 'found', 'room', 'room_grip', 'looked', 'plan_s', 'asked2', 'asked_grip2', 'found2', 'room2', 'room_grip2', 'looked2', 'plan_s2', 'air', 'stays', 'far1', 'far2', 'near', 'near_hand', 'held', 'other', 'late', 'back', 'tight', 'asked3', 'found3', 'room3', 'room_grip3', 'plan_s3', 'bend', 'raised', 'up_moved', 'gender', 'seconds', 'error')
LOCKED = range(500000, 500300)
NEW = [*range(549000, 549300), *range(550000, 550600)]                                             # for the two tests


def several(job):
    """One person with several ways. ``--quick``: where a plan was not asked for, the run is the script's step for step (213 of 213 in the first test), so its row is the script's too."""
    person, ways, quick = job
    if not quick:
        return [one((person, w)) for w in ways]
    out, script = [], None
    for w in sorted(ways, key=lambda w: w == 'script'):
        r = dict(script, way=w) if w == 'script' and script else one((person, w))
        if w != 'script' and not r['error'] and r.get('found', '') == '' and r.get('found2', '') == '' and r.get('other', 0) == 0 and 'stays' not in r:
            script = r
        out.append(r)
    return out


def one(job):
    from tools.compare.others import ARMS
    from tools.posture import off as mine
    from tools.sleeve_off import run as off
    person, way = job
    robot, arm = ROBOTS[person % 5], ARMS[person // 5 % 4]
    r = mine.episode(robot, arm, way, person)
    r.update(way=way)
    if r['error'] or 'off_n' not in r:
        off._SCENES.clear()
        return dict(r, good=0, good15=0, start='' if r.get('up_moved', '') != '' else 'stopped')
    return dict(r, good=int(off.good(r)), good15=int(off.good(r, 15.0)), start='' if off.was_on(r) else 'was not on')


def people_of(text):
    return [p for t in text.split(',') for p in range(int(t.split('-')[0]), int(t.split('-')[-1]) + 1)]


def sign(b, w):
    n = b + w
    return min(1.0, 2 * sum(math.comb(n, i) for i in range(min(b, w) + 1)) / 2 ** n) if n else 1.0


def summarize(path, against='script'):
    with open(path) as f:
        R = [r for r in csv.DictReader(f) if not r['start']]
    G = {(r['way'], r['person']): r for r in R}
    both = set.intersection(*[{r['person'] for r in R if r['way'] == w} for w in {r['way'] for r in R}]) if R else set()
    for w in dict.fromkeys(r['way'] for r in R):
        S = [r for r in R if r['way'] == w]
        x = lambda k, r: float(r[k] or 0)                                                                # noqa: E731
        line = '%-34s of %d' % (w[-34:], len(S))
        for k, lim in (('good', 10), ('good15', 15)):
            P = [p for p in both if (against, p) in G]
            b, c = (sum(int(G[w, p][k]) > int(G[against, p][k]) for p in P), sum(int(G[w, p][k]) < int(G[against, p][k]) for p in P))
            line += ' | %d N: good %d (%.0f %%), %d better %d worse p=%.2g, over %d (robot %d: links %d, gripper %d)' % (
                lim, sum(int(r[k]) for r in S), 100 * sum(int(r[k]) for r in S) / len(S), b, c, sign(b, c), sum(x('off_n', r) > lim for r in S), sum(x('off_robot_n', r) > lim for r in S), sum(x('link_n', r) > lim for r in S), sum(x('grip_n', r) > lim for r in S))
        print(line + ' | not off %d, errors %d, most %.0f N, planned %d' % (sum(x('rings_left', r) > 0 for r in S), sum(bool(r['error']) for r in S), max(x('off_n', r) for r in S), sum(r['found'] + r['found2'] != '' for r in S)))


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('--people')
    a.add_argument('--ways', default='script;plan')
    a.add_argument('--workers', type=int, default=4)
    a.add_argument('--quick', action='store_true', help='a run without a plan is not done again as the script')
    a.add_argument('--test', action='store_true', help='the one test: only this may run people 549000 to 549299 and 550000 to 550599')
    a.add_argument('--out')
    a.add_argument('--summarize')
    a = a.parse_args()
    if a.summarize:
        return summarize(a.summarize)
    people, done = people_of(a.people), set()
    assert not set(people) & set(LOCKED), 'locked for the final test'
    assert a.test or not set(people) & set(NEW), 'new people are for the one test'
    assert os.environ.get('ASSISTIVE_FRICTION') == 'true'
    new = not os.path.exists(a.out)
    if not new:
        with open(a.out) as f:
            done = {(int(r['person']), r['way']) for r in csv.DictReader(f)}
    jobs = [(p, [w for w in a.ways.split(';') if (p, w) not in done], a.quick) for p in sorted(people, key=lambda p: (p % 5, p))]
    jobs = [j for j in jobs if j[1]]
    with open(a.out, 'a', newline='') as f, mp.get_context('spawn').Pool(a.workers, maxtasksperchild=20) as pool:
        w = csv.DictWriter(f, FIELDS, restval='', extrasaction='ignore')
        if new:
            w.writeheader()
        for r in (r for some in pool.imap_unordered(several, jobs) for r in some):
            w.writerow(r), f.flush()
            if len(jobs) < 40:
                print(' '.join('%s=%s' % (k, r[k]) for k in FIELDS if r.get(k, '') != '' and k not in ('before_n', 'up_moved', 'gender', 'bend', 'raised')), flush=True)
    summarize(a.out)


if __name__ == '__main__':
    main()
