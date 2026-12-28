"""Sleeve off: is the sleeve on, how much room has the arm, and what presses on the person before a robot takes it off? No method runs. (hub cards 522 and 531)

    export ASSISTIVE_FRICTION=true ASSISTIVE_WRIST=measured ASSISTIVE_CLOTH_SKIN='arm, shared' ASSISTIVE_CLOTH_MESH=2 ASSISTIVE_GRAB=bar ASSISTIVE_ROOM=arm,sleeve
    python -m tools.sleeve_off.starts --sizes real --people 612000-612059 --step 0.00125 --workers 8 --out rows.csv
    python -m tools.sleeve_off.starts --summarize rows.csv

``rings_end``: the rings that have the arm in them when its round end over the shoulder joint counts as arm, as in the paper's progress along the arm; ``rings_on``, which the rule asks for, stops at the
joint's centre, and a sleeve that has slid up over it loses its top ring there although the arm is still in it.
``why``: what the start lacks by the rule of the locked plan (``room.faults``); empty: a valid start.
"""
import argparse
import csv
import multiprocessing as mp
import os
import time

os.environ.setdefault('OMP_NUM_THREADS', '1')

import numpy as np                                                          # noqa: E402

FIELDS = ('person', 'robot', 'arm', 'gender', 'arm_mm', 'width', 'room_first', 'room_now', 'lifted', 'on_up', 'up_moved', 'rings_on', 'rings_end', 'on_n', 'moved_n', 'before_n', 'on_arm_n', 'on_trunk_n', 'elsewhere_n', 'prep_n', 'prep_parts', 'rest_s', 'start_mm', 'why', 'seconds', 'error')


class Looked(Exception):
    pass


def one(job):
    from tools.compare import sizes
    size = os.environ['ASSISTIVE_SIZES']
    os.environ.update(ASSISTIVE_START='way' if size == 'real' else '', TASK='sleeve off')
    sizes.choose('sleeve off', size)
    from tools.compare import run as command
    from tools.fair import through_arm                                     # noqa: F401  (the contact of card 513, if it is asked for)
    from tools.sleeve_off import run as off
    from tools.tuned_script.run import arm_radius
    ready, seen, t0 = off.ready, {}, time.time()

    def looked(u, arm, person, row, watch=None):
        ready(u, arm, person, row, watch)
        m, d, on = u.sim.model, u.sim.data, dict(on_arm_n=0.0, on_trunk_n=0.0, elsewhere_n=0.0)
        for i in range(d.ncon):
            c = d.contact[i]
            if c.efc_address >= 0 and max(c.flex) >= 0 and max(c.geom) >= 0:
                part = m.body(int(m.geom_bodyid[max(c.geom)])).name
                key = 'elsewhere_n' if not part.startswith('human/') else 'on_arm_n' if part.split('/')[-1] in ('left_upperarm', 'left_elbow', 'left_forearm', 'left_wrist', 'left_hand') else 'on_trunk_n'
                on[key] += float(d.efc_force[c.efc_address])
        s, e, w, tip = off.arm_line(u)
        thick = next(float(m.geom_size[g][0]) for g in u.human_geoms if m.body(int(m.geom_bodyid[g])).name.endswith('left_upperarm') and (m.geom_contype[g] or m.geom_conaffinity[g]))
        on['rings_end'] = off._on(u, (s + (s - e) / np.linalg.norm(s - e) * thick, s, e, w, tip))
        seen.update({k: v for k, v in row.items() if k in FIELDS}, gender=u.gender, arm_mm=round(1000 * arm_radius(u), 1), **{k: round(v, 1) for k, v in on.items()})
        raise Looked
    off.ready = looked
    try:
        r = command.one(job)
    finally:
        off.ready = ready
    from tools.sleeve_off.room import faults
    return dict(seen, why=', '.join(faults(seen)), person=job[4], robot=job[1], arm=job[2], seconds=round(time.time() - t0), error='' if seen else r['error'])


def summarize(path):
    """How many starts are valid, who is left out and why, with their arms' radius."""
    with open(path) as f:
        rows = list(csv.DictReader(f))
    ok, out, mm = [r for r in rows if not r['why']], [r for r in rows if r['why']], lambda R: ' '.join(sorted(r['arm_mm'] or '?' for r in R))        # noqa: E731
    print('%d starts, valid %d, left out %d, stopped with an error %d' % (len(rows), len(ok), len(out), sum(bool(r['error']) for r in rows)))
    for why in dict.fromkeys(w for r in out for w in r['why'].split(', ')):
        print('  %-22s %d' % (why, sum(why in r['why'].split(', ') for r in out)))
    print('arm radius, valid: %s mm\narm radius, left out: %s mm' % (mm(ok), mm(out)))
    lifted = [sum(map(abs, map(float, r['lifted'].split()))) for r in rows if r['lifted']]
    print('arm held otherwise than asked: %d people, middle %.1f, most %.1f degrees' % (sum(x > 0 for x in lifted), sorted([x for x in lifted if x > 0] or [0])[sum(x > 0 for x in lifted) // 2], max(lifted or [0])))


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('--people')
    a.add_argument('--out')
    a.add_argument('--sizes', default='real', choices=('real', 'usual'))
    a.add_argument('--summarize')
    a.add_argument('--step', default='0.0025')
    a.add_argument('--workers', type=int, default=1)
    a = a.parse_args()
    if a.summarize:
        return summarize(a.summarize)
    os.environ['ASSISTIVE_STEP'], os.environ['ASSISTIVE_SIZES'] = a.step, a.sizes
    from tools.compare.others import jobs
    from tools.compare.run import LOCKED
    lo, _, hi = a.people.partition('-')
    people = range(int(lo), int(hi or lo) + 1)
    assert not {*people} & LOCKED and os.environ.get('ASSISTIVE_FRICTION') == 'true'
    with open(a.out, 'w', newline='') as f, mp.get_context('spawn').Pool(a.workers, maxtasksperchild=1) as pool:
        w = csv.DictWriter(f, FIELDS, restval='')
        w.writeheader()
        for r in pool.imap_unordered(one, jobs('sleeve off', ['script'], people)):
            w.writerow(r)
            f.flush()
    summarize(a.out)


if __name__ == '__main__':
    main()
