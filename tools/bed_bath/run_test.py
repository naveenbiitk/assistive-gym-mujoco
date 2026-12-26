"""Washes many simulated people in one way and writes one line per person: python run_test.py robots 730000 100 [procs]

Ways: lying (sponge, ideal hand, arm stays on the bed), sponge (sponge led all round the lifted arm by an ideal hand), gripper (the hugging gripper in ideal hands),
hands (the hook in ideal hands), robots (the hook and the cuff carried by two KUKA arms). After a colon one thing can be changed: wrong=0.02 (shoulder, elbow and wrist are
told wrong by this much, each in its own random direction, m), rub=0.9 (friction between wet sponge and skin), body=tubes (the gym's
original body instead of the one with real legs, feet and buttocks). Lines that are already there are not run again.
"""
import json
import os
import sys
import time
from multiprocessing import Pool

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.dirname(os.path.dirname(HERE))]

import hands  # noqa: E402
import hook  # noqa: E402
import pad  # noqa: E402
import robots  # noqa: E402
import scene  # noqa: E402
from summary import good  # noqa: E402

WAYS = dict(robots=robots.RobotHook, hands=hook.Hook, gripper=hands.Hug, sponge=pad.Pad, lying=pad.PadLying)


def make(way):
    way, _, change = way.partition(':')
    return WAYS[way], dict([change.split('=')]) if change else {}


def one(job):
    way, person = job
    cls, change = make(way)
    who = scene.draw(person)
    if 'rub' in change:
        who['rub'] = float(change['rub'])
    who['body'] = change.get('body', who['body'])
    b = cls(who)
    if 'wrong' in change:
        v = np.random.default_rng([363, person]).normal(size=(3, 3))
        b.wrong = v / np.linalg.norm(v, axis=1)[:, None] * float(change['wrong'])
        if hasattr(b, 'twin'):
            b.twin.wrong = b.wrong
    t = time.time()
    out = b.go()
    q, (lo, hi) = b.d.qpos[b.adr], b.range
    out.update(person=person, group=who['group'], body=who['body'], gender=who['gender'], height=round(who['height'], 3), thickness=round(who['thickness'], 3), wall=round(time.time() - t),
               limits=round(float(np.degrees(max(0.0, b.beyond))), 2), left=round(float(np.linalg.norm(b.d.geom_xpos[b.gh] - b.laid)), 3) if hasattr(b, 'laid') else 0.0)
    return out


def main():
    way, first, n = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
    folder = os.path.join(HERE, 'results', 'practice' if first < 710000 else 'test')
    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, way.replace(':', '_').replace('=', '_') + '.jsonl')
    there = {json.loads(x)['person'] for x in open(path)} if os.path.exists(path) else set()
    jobs = [(way, p) for p in range(first, first + n) if p not in there]
    with Pool(int(sys.argv[4]) if len(sys.argv) > 4 else 4, maxtasksperchild=1) as pool, open(path, 'a') as f:
        for r in pool.imap_unordered(one, jobs, 1):
            f.write(json.dumps(r, default=float) + '\n')
            f.flush()
    R = [json.loads(x) for x in open(path)]
    print(way, sum(map(good, R)), 'of', len(R), 'good; washed %.1f %%, peak force median %.1f max %.1f N' % (
        np.mean([r['washed'] for r in R]), np.median([r['peak'] for r in R]), max(r['peak'] for r in R)))


if __name__ == '__main__':
    main()
