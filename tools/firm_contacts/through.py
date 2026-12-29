"""Does the sleeve come off, or go on, over the hand, or through the arm? (hub card #512)

    ASSISTIVE_FRICTION=true python -m tools.firm_contacts.through --people 446000-446029 --methods "follows|slow=0.03;script|slow=0.03" --workers 2 --step 0.005 --out rows.csv

After every physics step: where on the line shoulder, elbow, wrist, finger tips each of the sleeve's nine rings has the arm in it (tools/dressing_path/ring.py). A ring that comes off the way cloth can
loses the arm at the finger tips. One that loses it further up for good has passed through the arm. ``left_at_cm``: the nine last places, cm from the finger tips, shoulder end first ('on': still on).
``through``: how many of the nine lost the arm more than 5 cm from the finger tips.

These two look at the nine old rings only, and a ring that went off and on again keeps no trace. What counts in the paper's setup is ``crossed`` and its neighbours: every triangle, the whole run, this
person's own hand (tools/firm_contacts/crossing.py, card 531); a success with a crossing is no success there. ``up_line``: ``up`` as it was measured before card 531.

``--task "sleeve on"``: the other way round. ``left_at_cm``: where a ring that has the arm in it at the end got it, at the first of the steps since when it has it; ``through``: more than 5 cm from the finger tips.
"""
import argparse
import csv
import multiprocessing as mp
import os

os.environ.setdefault('OMP_NUM_THREADS', '1')

import mujoco                                                              # noqa: E402
import numpy as np                                                         # noqa: E402

from tools.compare import sleeve                                           # noqa: E402
from tools.compare.others import jobs                                      # noqa: E402
from tools.compare.run import LOCKED, jobs_of                                      # noqa: E402
from tools.dressing_path.ring import through                               # noqa: E402
from tools.firm_contacts import crossing                                   # noqa: E402
from tools.firm_contacts.contact import METER, NAME, install               # noqa: E402

install()
FIELDS = ('contact', 'step', 'robot', 'cond', 'method', 'person', 'good', 'good15', 'up', 'rings_left', 'peak_n', 'through', 'left_at_cm', 'sink_most_mm', 'start', 'error', *crossing.SEEN)
FAR = 5.0


def one(job):
    from tools.compare import run as command
    from tools.sleeve_off import run as off
    task = os.environ['TASK']
    if crossing.wanted():                                                  # before the places below are borrowed and given back
        crossing.install()
    last, now, first, seen, ready, old, begin = {}, {}, {}, [], off.ready, METER.read, sleeve.start

    def read(sim):
        old(sim)
        look(sim)

    def look(sim):
        if not seen or seen[0].sim is not sim:
            return
        s, line = seen[0].sleeve, np.array(off.arm_line(seen[0]))
        long = np.linalg.norm(np.diff(line, axis=0), axis=1)
        to_tip = np.cumsum(long[::-1])[::-1]
        p = sim.data.xpos[seen[1]].reshape(s.N_ALONG, s.N_AROUND, 3)
        lo, hi = line.min(axis=0) - 0.02, line.max(axis=0) + 0.02
        for k in range(s.N_ALONG):
            before, now[k] = now.get(k, False), False
            if (p[k].max(axis=0) < lo).any() or (p[k].min(axis=0) > hi).any():
                continue
            net, at = through(p[k], line)
            if net:                                                       # the sum with signs: it only changes where the arm's middle line meets the ring itself or ends
                now[k], last[k] = True, min(100 * (to_tip[i] - t * long[i]) for i, t in at)
                if not before:
                    first[k] = last[k]

    def then_watch(u, *a, **k):
        r = ready(u, *a, **k)
        METER.clear()
        seen[:] = [u, np.array(u.sleeve.body_of)]
        return r
    def begin_and_watch(*a, **k):
        env, way, size = begin(*a, **k)
        u = env.unwrapped
        METER.clear()
        seen[:] = [u, np.array([u.sleeve.name2id(mujoco.mjtObj.mjOBJ_BODY, 'v%d' % k) for k in range(len(u.sleeve.vertices))])]
        read(u.sim)
        return env, way, size
    off.ready, METER.read, sleeve.start = then_watch, read, begin_and_watch
    METER.clear()
    try:
        r = command.one(job)
        if seen and not r.get('error'):
            look(seen[0].sim)                                               # the state in which the run ended: after a physics step the places are still those from before it
    finally:
        off.ready, METER.read, sleeve.start = ready, old, begin
    if task == 'sleeve on':
        last, now = {k: v for k, v in first.items() if now.get(k)}, {}
    places = ['on' if now.get(k) else round(last[k], 1) if k in last else '-' for k in range(9)]
    r = dict(r, rings_left=r['up'] if task == 'sleeve off' else sum(x != '-' for x in places), up=r['up'], through=sum(isinstance(x, float) and x > FAR for x in places), left_at_cm=' '.join(map(str, places)), contact=os.environ.get(NAME) or 'today', step=os.environ['ASSISTIVE_STEP'], **METER.row())
    return {k: r.get(k, '') for k in FIELDS}


def main():
    a = argparse.ArgumentParser()
    for x in ('people', 'methods', 'out'):
        a.add_argument('--' + x, required=True)
    a.add_argument('--workers', type=int, default=1)
    a.add_argument('--step', default='0.005')
    a.add_argument('--task', default='sleeve off', choices=('sleeve off', 'sleeve on'))
    a = a.parse_args()
    os.environ['ASSISTIVE_STEP'], os.environ['TASK'] = a.step, a.task
    lo, hi = map(int, a.people.split('-'))
    assert not {*range(lo, hi + 1)} & LOCKED
    with open(a.out, 'w', newline='') as f, mp.get_context('spawn').Pool(a.workers, maxtasksperchild=20) as pool:
        w = csv.DictWriter(f, FIELDS)
        w.writeheader()
        people, methods = range(lo, hi + 1), a.methods.split(';')
        J = jobs('sleeve off', methods, people) if a.task == 'sleeve off' else [j for some in jobs_of('sleeve on', methods, people) for j in some]
        for r in pool.imap(one, J):
            w.writerow(r)
            f.flush()


if __name__ == '__main__':
    main()
