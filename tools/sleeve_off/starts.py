"""Sleeve off, real US sizes: is the sleeve on, and what presses on the person before a robot takes it off? No method runs. (hub card 522)

    ASSISTIVE_FRICTION=true ASSISTIVE_WRIST=measured ASSISTIVE_CLOTH_SKIN=arm ASSISTIVE_ROOM=arm,sleeve,start python -m tools.sleeve_off.starts --people 612000-612059 --step 0.0025 --workers 2 --out rows.csv
"""
import argparse
import csv
import multiprocessing as mp
import os
import time

os.environ.setdefault('OMP_NUM_THREADS', '1')

FIELDS = ('person', 'robot', 'arm', 'gender', 'arm_mm', 'width', 'room_first', 'room_now', 'lifted', 'on_up', 'up_moved', 'rings_on', 'on_n', 'moved_n', 'before_n', 'on_arm_n', 'on_trunk_n', 'elsewhere_n', 'seconds', 'error')


class Looked(Exception):
    pass


def one(job):
    os.environ.update(ASSISTIVE_START='way', TASK='sleeve off')
    from tools.compare import sizes
    sizes.choose('sleeve off', 'real')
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
        seen.update({k: v for k, v in row.items() if k in FIELDS}, gender=u.gender, arm_mm=round(1000 * arm_radius(u), 1), **{k: round(v, 1) for k, v in on.items()})
        raise Looked
    off.ready = looked
    try:
        r = command.one(job)
    finally:
        off.ready = ready
    return dict(seen, person=job[4], robot=job[1], arm=job[2], seconds=round(time.time() - t0), error='' if seen else r['error'])


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('--people', required=True)
    a.add_argument('--out', required=True)
    a.add_argument('--step', default='0.0025')
    a.add_argument('--workers', type=int, default=1)
    a = a.parse_args()
    os.environ['ASSISTIVE_STEP'] = a.step
    from tools.compare.others import jobs
    from tools.compare.run import LOCKED
    lo, _, hi = a.people.partition('-')
    people = range(int(lo), int(hi or lo) + 1)
    assert not {*people} & LOCKED and os.environ.get('ASSISTIVE_FRICTION') == 'true'
    with open(a.out, 'w', newline='') as f, mp.get_context('spawn').Pool(a.workers, maxtasksperchild=1) as pool:
        w = csv.DictWriter(f, FIELDS, restval='')
        w.writeheader()
        for r in pool.imap(one, jobs('sleeve off', ['script'], people)):
            w.writerow(r)
            f.flush()


if __name__ == '__main__':
    main()
