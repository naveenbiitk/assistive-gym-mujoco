"""One bite with everything written down, and a table of many (card 374).

``python -m tools.feed_faces.episode --who hand --first 1200000 --n 40 [--way deep=0.045,...] [--out file.csv]``
"""
import argparse
import csv
import json
import os
import subprocess
import time
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace

os.environ.setdefault('MUJOCO_GL', 'egl')
os.environ.setdefault('OMP_NUM_THREADS', '1')

import mujoco
import numpy as np

SECONDS, FED, MOST_N, MOST_DEEP, OUT = 30.0, 6, 10.0, 0.055, 0.010          # OUT: m in front of the lips that the spoon has to be at the end


class Force:
    """The force of spoon and robot on the person after every physics step, in all and by what is touched.

    For every piece of the person (a lip pad, a tooth, ...) the contact forces on it are added as vectors, and the sizes of
    these are summed. ``plain`` is the gym's way, the sum of all normal forces: it also counts forces that cancel out,
    where two pieces of the spoon's shell hold the same lip from both sides."""
    detail = False
    PARTS = ('lip', 'teeth', 'tongue', 'palate', 'lining', 'skin')

    def __init__(self, sim, human, tool, robot=()):
        m = sim.model
        self.sim, self.buffer = sim, np.zeros(6)
        self.kind = np.zeros(m.ngeom, np.int8)
        for g in human:
            n = m.geom(g).name
            self.kind[g] = 1 + next((i for i, p in enumerate(self.PARTS) if p in n), len(self.PARTS) - 1)
        self.kind[list(tool)] = 20
        self.kind[list(robot)] = 21
        self.total, self.plain, self.parts, self.robot, self.when = [], [], np.zeros(len(self.PARTS)), 0.0, None

    def __call__(self):
        d = self.sim.data
        k = np.sort(self.kind[d.contact.geom[:d.ncon]], axis=1) if d.ncon else np.zeros((0, 2), int)
        on, plain = {}, 0.0
        for i in np.nonzero((k[:, 0] > 0) & (k[:, 0] < 20) & (k[:, 1] >= 20))[0]:
            c = d.contact[int(i)]
            if c.efc_address < 0:
                continue
            mujoco.mj_contactForce(self.sim.model, d, int(i), self.buffer)
            plain += float(self.buffer[0])
            who = c.geom[0] if 0 < self.kind[c.geom[0]] < 20 else c.geom[1]
            on[who] = on.get(who, 0) + (1 if who == c.geom[1] else -1) * (c.frame.reshape(3, 3).T @ self.buffer[:3])
            if k[i, 1] == 21:
                self.robot = max(self.robot, float(self.buffer[0]))
        self.now = {self.sim.model.geom(g).name.split('mouth_')[-1]: f.round(1).tolist() for g, f in on.items()} if self.detail else None
        now = np.zeros(len(self.PARTS))
        for g, f in on.items():
            now[self.kind[g] - 1] += np.linalg.norm(f)
        if plain > max(self.plain, default=0.0):
            self.when = (round(d.time, 2), {self.sim.model.geom(g).name.split('mouth_')[-1]: round(float(np.linalg.norm(f)), 1) for g, f in on.items() if np.linalg.norm(f) > 1})
        self.total.append(float(now.sum()))
        self.plain.append(plain)
        self.parts = np.maximum(self.parts, now)


def score(row, sim, eater, near, force, positions, spoon_pos, deepest, at_end):
    """``deepest``, ``at_end``: m that the spoon's front end was behind the lips at most, and is at the end."""
    inside = eater.inside(positions)
    held = np.linalg.norm(positions - spoon_pos, axis=1) < 0.045
    peak = float(max(force.total))
    row.update(kind=eater.way['kind'], eaten=int(inside.sum()), on_spoon=int((held & ~inside).sum()), lost=int((~held & ~inside).sum()), gym_rule=int(near.sum()),
               force=round(peak, 2), plain=round(max(force.plain), 2), over_ms=round(1000 * sim.timestep * sum(f > MOST_N for f in force.plain)), robot_force=round(force.robot, 2), deep_mm=round(1000 * deepest, 1), out_mm=round(-1000 * at_end, 1),
               **{'n_' + p: round(float(f), 2) for p, f in zip(Force.PARTS, force.parts)})
    z = np.array([eater.local(q)[2] for q in positions]) - eater.mouth.mouth[2]
    row['lowest_mm'] = round(1000 * float(z[inside].min()), 1) if inside.any() else ''          # of the food in the mouth: below the chin would be about -40
    row['good'] = int(row['eaten'] >= FED and at_end <= -OUT and peak <= MOST_N and deepest <= MOST_DEEP)
    return row


def with_hand(seed, way, spoon=None, on_step=None, seconds=SECONDS, person=None):
    from assistive_mujoco.envs.feeding_envs import FeedingJacoEnv
    from tools.feed_faces.bite import Bite, told
    from tools.feed_faces.hand import Hand
    from tools.feed_faces.person import with_mouths
    from tools.feed_faces.spoons import with_spoon
    env = with_mouths(with_spoon(FeedingJacoEnv, spoon))()
    env.WAY = person or {}
    env.reset(seed=seed)
    hand = Hand()
    hand.reset_from(env)
    force = Force(hand.sim, hand.human_geoms, hand.tool_geoms)
    hand.touched = force
    see = told(hand.sim, hand.face, hand.eater)
    bite = Bite(way, see, lambda: (lambda p, R: (p, R.as_matrix()))(*hand.spoon_pose()), env.tool_class)
    deepest, d = -1.0, hand.sim.data
    for k in range(int(seconds / hand.sim.control_dt)):
        hand.move(bite)
        s = hand.eater.local(hand.front()) - hand.face.mouth
        deepest = max(deepest, s[1] if abs(s[0]) < 0.03 and -0.06 < s[2] < 0.03 else -1)
        if on_step:
            on_step(hand, bite)
        if bite.state == 'done' and d.time - bite.since > 1.0:
            break
    row = dict(who='hand', seed=seed, gender=env.gender, impairment=env.impairment)
    hand.sim.kinematics()
    score(row, hand.sim, hand.eater, hand.near, force, hand.particles.positions(), hand.spoon_pose()[0], deepest, s[1])
    row.update(ended=bite.state, seconds=round(d.time, 1), when=str(force.when), log=str(bite.log + hand.eater.log))
    env.close()
    return row


def one(job):
    who, seed, way, options = job
    try:
        if who == 'hand':
            return with_hand(seed, way, **options)
        if '-' in who:
            from tools.feed_faces.scripts import with_script
            return with_script(who, seed, way, **options)
        from tools.feed_faces.robot import with_robot
        return with_robot(who, seed, way, **options)
    except Exception as e:                                   # noted, and counted as a miss
        import traceback
        return dict(who=who, seed=seed, error=repr(e)[:200], good=0, trace=traceback.format_exc()[-600:])


def table(rows):
    ok = [r for r in rows if 'error' not in r]
    n = len(rows)
    q = lambda f: sum(f(r) for r in ok)
    from collections import Counter
    kinds = Counter(r['kind'] for r in ok)
    good = Counter(r['kind'] for r in ok if r['good'])
    text = 'good %d of %d (%.0f %%) | 6 of 8 in the mouth %d | at most 10 N %d | not too deep %d | spoon out %d | gym rule %d | pieces in mouth %d, on spoon %d, lost %d of %d' % (
        q(lambda r: r['good']), n, 100 * q(lambda r: r['good']) / n, q(lambda r: r['eaten'] >= FED), q(lambda r: r['force'] <= MOST_N), q(lambda r: r['deep_mm'] <= 1000 * MOST_DEEP), q(lambda r: r['out_mm'] >= 1000 * OUT),
        q(lambda r: r['gym_rule'] >= FED), q(lambda r: r['eaten']), q(lambda r: r['on_spoon']), q(lambda r: r['lost']), 8 * n)
    text += ' | ms over 10 N, middle of those %.0f' % (np.median([r['over_ms'] for r in ok if r['over_ms']] or [0]))
    text += '\n    ' + ', '.join('%s %d of %d' % (k, good[k], kinds[k]) for k in sorted(kinds))
    if ok:
        text += '\n    N middle/90 %%: all %.1f/%.1f (plain sum %.1f/%.1f), %s' % (*np.percentile([r['force'] for r in ok], [50, 90]), *np.percentile([r['plain'] for r in ok], [50, 90]), ', '.join('%s %.1f/%.1f' % (p, *np.percentile([r['n_' + p] for r in ok], [50, 90])) for p in Force.PARTS))
    if len(ok) < n:
        text += '\n    errors: %s' % Counter(r['error'][:80] for r in rows if 'error' in r)
    return text


def changed(way, text):
    for item in filter(None, text.split(',')):
        k, v = item.split('=')
        way = replace(way, **{k: float(v)})
    return way


if __name__ == '__main__':
    from tools.feed_faces.bite import Way
    p = argparse.ArgumentParser()
    p.add_argument('--who', default='hand'); p.add_argument('--first', type=int, default=1200000); p.add_argument('--n', type=int, default=40)
    p.add_argument('--way', action='append'); p.add_argument('--spoon'); p.add_argument('--out'); p.add_argument('--workers', type=int, default=4)
    p.add_argument('--seeds'); p.add_argument('--knows', default='told'); p.add_argument('--off', type=float, default=0.0); p.add_argument('--person', default='')
    a = p.parse_args()
    seeds = [int(s) for s in a.seeds.split(',')] if a.seeds else range(a.first, a.first + a.n)
    options = dict(spoon=a.spoon, person={k: float(v) for k, v in (x.split('=') for x in a.person.split(',') if x)})
    if a.knows != 'told' or a.off:
        options.update(knows=a.knows, off=a.off)
    with ProcessPoolExecutor(a.workers) as pool:
        for text in a.way or ['']:
            t = time.time()
            way = changed(Way(), text)
            rows = list(pool.map(one, [(a.who, s, way, options) for s in seeds]))
            print('%s %s %s (%.1f min)\n    %s' % (a.who, a.spoon or 'gym spoon', text or 'as it is', (time.time() - t) / 60, table(rows)), flush=True)
            if a.seeds:
                for r in rows:
                    print(r)
            if a.out:
                with open(a.out, 'w', newline='') as f:
                    keys = max(rows, key=len)
                    w = csv.DictWriter(f, [k for k in keys if k != 'trace'], extrasaction='ignore', lineterminator='\n')
                    w.writeheader()
                    w.writerows(rows)
