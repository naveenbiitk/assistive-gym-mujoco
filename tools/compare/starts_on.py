"""Sleeve on: how much room the sleeve has beside the trunk and the wheelchair, at the start and at the end of the person's own movement, by geometry. No method runs. (hub cards 522 and 531)

    ASSISTIVE_FRICTION=true ASSISTIVE_WRIST=measured ASSISTIVE_CLOTH_SKIN='arm, shared' ASSISTIVE_CLOTH_MESH=2 ASSISTIVE_ROOM=arm,sleeve python -m tools.compare.starts_on --sizes real --people 604000-604059 --step 0.00125 --workers 2 --out rows.csv

``now_mm``: where the arm really is when the robot begins (to the wheelchair; upper arm in the sleeve to the trunk; forearm and hand to the trunk); the other columns go by where it is held, a trembling arm at the worst end of its swing.
``why``: what either of the two lacks by the locked plan, at least 30 and 15 mm.

``state``: a short sum of the start (joints and cloth); two rows with the same one start the same bit for bit.
"""
import argparse
import csv
import hashlib
import multiprocessing as mp
import os
import time

os.environ.setdefault('OMP_NUM_THREADS', '1')

FIELDS = ('person', 'robot', 'cond', 'gender', 'arm_mm', 'width', 'chair_mm', 'trunk_mm', 'chair_end_mm', 'trunk_end_mm', 'change', 'moves', 'now_mm', 'why', 'state', 'seconds', 'error')


def one(job):
    from tools.compare import sizes
    sizes.choose('sleeve on', os.environ['ASSISTIVE_SIZES'])
    from tools.compare import sleeve
    from tools.fair import through_arm                                     # noqa: F401  (the contact of card 513, if it is asked for)
    from tools.sleeve_off.room import CHAIR, TRUNK, Gaps
    from tools.tuned_script.run import arm_radius
    robot, cond, name, person = job[-4:]
    row, t0 = dict(person=person, robot=robot, cond=cond, error=''), time.time()
    try:
        u = sleeve.start(robot, cond, person, name)[0].unwrapped
        moves = getattr(u, 'moves_to', None) or getattr(u, 'asked_move', {})
        near, end = (Gaps(u).at(x) for x in ({}, moves))
        text = lambda x: ' '.join('%s=%g' % (k, v) for k, v in sorted(x.items()) if v)                                # noqa: E731
        now = Gaps(u).now()
        row.update(now_mm=' '.join('%.1f' % (1000 * x) for x in now), why=', '.join(w for w, bad in (('no room to the chair', min(now[0], near[0]) < CHAIR), ('no room to the trunk', min(*now[1:], near[1]) < TRUNK)) if bad))
        row.update(gender=u.gender, arm_mm=round(1000 * arm_radius(u), 1), width=round(u.sleeve.CUFF_RADIUS / 0.075, 2), chair_mm=round(1000 * near[0], 1), trunk_mm=round(1000 * near[1], 1),
                   chair_end_mm=round(1000 * end[0], 1), trunk_end_mm=round(1000 * end[1], 1), change=text(getattr(u.human, 'apart', {}).get('change', {})), moves=text(moves),
                   state=hashlib.sha256(u.sim.data.qpos.tobytes() + u.sim.data.flexvert_xpos.tobytes()).hexdigest()[:12])
    except Exception as x:                                                                                          # noqa: BLE001
        row['error'] = '%s: %s' % (type(x).__name__, str(x)[:90])
    return dict(row, seconds=round(time.time() - t0))


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('--people', required=True)
    a.add_argument('--out', required=True)
    a.add_argument('--sizes', default='real', choices=('real', 'usual'))
    a.add_argument('--step', default='0.0025')
    a.add_argument('--workers', type=int, default=1)
    a = a.parse_args()
    os.environ['ASSISTIVE_STEP'], os.environ['ASSISTIVE_SIZES'] = a.step, a.sizes
    from tools.compare.run import LOCKED, jobs_of
    lo, _, hi = a.people.partition('-')
    people = range(int(lo), int(hi or lo) + 1)
    assert not {*people} & LOCKED and os.environ.get('ASSISTIVE_FRICTION') == 'true'
    jobs = [j for some in jobs_of('sleeve on', ['way, by the elbow'], people) for j in some]
    with open(a.out, 'w', newline='') as f, mp.get_context('spawn').Pool(a.workers, maxtasksperchild=1) as pool:
        w = csv.DictWriter(f, FIELDS, restval='')
        w.writeheader()
        for r in pool.imap(one, jobs):
            w.writerow(r)
            f.flush()


if __name__ == '__main__':
    main()
