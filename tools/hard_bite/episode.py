"""One bite with a person who bites hard or closes early, and a table of many (card 399).

``python -m tools.hard_bite.episode --who hand --group firm --first 1220000 --n 24 --spoon paddle --way lead=0.01``
"""
import argparse
import csv
import os
import time
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace

os.environ.setdefault('MUJOCO_GL', 'egl')
os.environ.setdefault('OMP_NUM_THREADS', '1')
os.environ.setdefault('ASSISTIVE_BODY', 'real')
os.environ.setdefault('MOUTH_FRICTION', 'true')

import numpy as np

from tools.feed_faces.episode import FED, MOST_DEEP, MOST_N, OUT, Force, score
from tools.hard_bite.bite import Bite, Way
from tools.hard_bite.measure import Push
from tools.hard_bite.people import GROUPS, Biter, biter

SECONDS = 40.0


def finish(row, push):
    """Adds this card's numbers. ``good`` stays card 374's rule; ``fed`` is this card's: the person's own bite is not the robot's force."""
    row.update(added=round(max(push.added), 2), net=round(max(push.net), 2), own=round(max(push.own), 2), sinks_mm=round(1000 * push.sinks, 1),
               over_added_ms=round(1000 * push.sim.timestep * sum(f > MOST_N for f in push.added)), when=str(push.when))
    row['fed'] = int(row['eaten'] >= FED and row['out_mm'] >= 1000 * OUT and row['added'] <= MOST_N and row['net'] <= MOST_N and row['deep_mm'] <= 1000 * MOST_DEEP)
    return row


def person(seed, group, change):
    return {**biter(seed, group), **(change or {})}


def with_hand(seed, way, group, spoon='flat', change=None, on_step=None):
    from assistive_mujoco.envs.feeding_envs import FeedingJacoEnv
    from tools.feed_faces.bite import told
    from tools.feed_faces.hand import Hand
    from tools.feed_faces.person import with_mouths
    from tools.feed_faces.spoons import with_spoon
    env = with_mouths(with_spoon(FeedingJacoEnv, spoon))()
    env.WAY, env.EATER = person(seed, group, change), Biter
    env.reset(seed=seed)
    hand = Hand()
    if way.pull:
        hand.ALONG = way.along
    hand.reset_from(env)
    push = Push(hand.sim, hand.human_geoms, hand.tool_geoms, hand.eater, hand.front)
    hand.touched = push
    see = told(hand.sim, hand.face, hand.eater)
    bite = Bite(way, see, lambda: (lambda p, R: (p, R.as_matrix()))(*hand.spoon_pose()), env.tool_class)
    deepest, d = -1.0, hand.sim.data
    for _ in range(int(SECONDS / hand.sim.control_dt)):
        if way.pull:
            p, R = hand.spoon_pose()
            bite.ahead = max(0.0, float((hand.path.p - p) @ R.as_matrix()[:, 2]))
        hand.move(bite)
        s = hand.eater.local(hand.front()) - hand.face.mouth
        deepest = max(deepest, s[1] if abs(s[0]) < 0.03 and -0.06 < s[2] < 0.03 else -1)
        if on_step:
            on_step(hand, bite)
        if bite.state == 'done' and d.time - bite.since > 1.0:
            break
    row = dict(who='hand', group=group, seed=seed, gender=env.gender, impairment=env.impairment)
    hand.sim.kinematics()
    score(row, hand.sim, hand.eater, hand.near, push, hand.particles.positions(), hand.spoon_pose()[0], deepest, s[1])
    row.update(ended=bite.state, seconds=round(d.time, 1), log=str(sorted(bite.log + hand.eater.log)))
    env.close()
    return finish(row, push)


def one(job):
    who, seed, way, options = job
    try:
        if who == 'hand':
            return with_hand(seed, way, **options)
        from tools.hard_bite.robot import with_robot
        return with_robot(who, seed, way, **options)
    except Exception as e:                                   # noted, and counted as a miss
        import traceback
        return dict(who=who, seed=seed, group=options['group'], error=repr(e)[:200], fed=0, good=0, trace=traceback.format_exc()[-900:])


def table(rows):
    ok, n = [r for r in rows if 'error' not in r], len(rows)
    q = lambda f: sum(bool(f(r)) for r in ok)
    pct = lambda k: '%.0f %% (%d)' % (100 * k / n, k)
    text = 'fed %s of %d | by the rule of 374 %s | 6 of 8 in %s | added <= 10 N %s | net <= 10 N %s | out %s | not too deep %s | pieces in %d, on spoon %d, lost %d of %d' % (
        pct(q(lambda r: r['fed'])), n, pct(q(lambda r: r['good'])), pct(q(lambda r: r['eaten'] >= FED)), pct(q(lambda r: r['added'] <= MOST_N)), pct(q(lambda r: r['net'] <= MOST_N)), pct(q(lambda r: r['out_mm'] >= 1000 * OUT)),
        pct(q(lambda r: r['deep_mm'] <= 1000 * MOST_DEEP)), q(lambda r: 0) or sum(r['eaten'] for r in ok), sum(r['on_spoon'] for r in ok), sum(r['lost'] for r in ok), 8 * n)
    if ok:
        p = lambda k: '%.1f/%.1f/%.1f' % tuple(np.percentile([r[k] for r in ok], [50, 90, 100]))
        text += '\n    middle/90 %%/most: total %s, added %s, net %s N; sinks %s mm; %s s; ' % (p('force'), p('added'), p('net'), p('sinks_mm'), p('seconds'))
        text += ', '.join('%s %s' % (k, p('n_' + k)) for k in Force.PARTS[:4])
    if len(ok) < n:
        text += '\n    errors: %s\n%s' % (Counter(r['error'][:80] for r in rows if 'error' in r), next(r['trace'] for r in rows if 'error' in r))
    return text


def changed(way, text):
    for item in filter(None, text.split(',')):
        k, v = item.split('=')
        way = replace(way, **{k: float(v)})
    return way


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--who', default='hand'); p.add_argument('--group', default=','.join(GROUPS)); p.add_argument('--first', type=int, default=1220000); p.add_argument('--n', type=int, default=24)
    p.add_argument('--way', action='append'); p.add_argument('--spoon', default='flat'); p.add_argument('--out'); p.add_argument('--workers', type=int, default=4)
    p.add_argument('--knows', default='told'); p.add_argument('--off', type=float, default=0.0)
    p.add_argument('--change', default='', help='of the person, e.g. bite=2'); p.add_argument('--show', action='store_true')
    a = p.parse_args()
    change = {k: float(v) for k, v in (x.split('=') for x in a.change.split(',') if x)}
    with ProcessPoolExecutor(a.workers) as pool:
        for text in a.way or ['']:
            for spoon in a.spoon.split(','):
                for group in a.group.split(','):
                    t = time.time()
                    rows = list(pool.map(one, [(a.who, s, changed(Way(), text), dict(group=group, spoon=spoon, change=change, **({} if a.who == 'hand' else dict(knows=a.knows, off=a.off)))) for s in range(a.first, a.first + a.n)]))
                    print('%s %s %s %s (%.1f min)\n    %s' % (a.who, spoon, group, text or 'as in 374', (time.time() - t) / 60, table(rows)), flush=True)
                    if a.show:
                        for r in rows:
                            print('   ', {k: r.get(k) for k in ('seed', 'kind', 'eaten', 'on_spoon', 'lost', 'force', 'added', 'net', 'own', 'deep_mm', 'out_mm', 'ended', 'when', 'log', 'error')})
                    if a.out:
                        with open('%s_%s_%s.csv' % (a.out, spoon.replace('/', '_'), group), 'w', newline='') as f:
                            w = csv.DictWriter(f, [k for k in max(rows, key=len) if k != 'trace'], extrasaction='ignore', lineterminator='\n')
                            w.writeheader(); w.writerows(rows)
