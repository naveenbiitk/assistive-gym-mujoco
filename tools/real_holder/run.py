"""Cotton sleeve on with a holder that could exist (hub card #420).

    python -m tools.real_holder.run --holders 'hand;wrist;swivel;motor' --people 446000-446029 --out folder
    python -m tools.real_holder.run --table folder

'hand': no robot, the holder has weight, size and contacts, the arm is known exactly. 'magic': card #408's bow that turns by itself, five robots. The others: a robot holds it and is told the
arm 2 cm wrong. A holder's name may carry numbers for ``drive.py``: 'wrist|speed=0.008'. One file per holder; people that are in it already are not run again.
"""
import argparse
import csv
import glob
import multiprocessing as mp
import os
import time

os.environ.setdefault('OMP_NUM_THREADS', '1')

FIELDS = ('holder', 'person', 'robot', 'cond', 'good', 'good15', 'up', 'peak_n', 'cloth_n', 'own_n', 'chair_n', 'steps', 'at', 'miss_mm', 'turn_deg', 'elbow_deg', 'gender', 'arm_mm', 'stand', 'error', 'seconds')
LOCKED = range(500000, 500300)
ROBOTS = ('Baxter', 'Jaco', 'PR2', 'Panda', 'Sawyer')


def scene(p, robot=''):
    from tools.dressing_path.run import SIX
    return robot or ROBOTS[p % 5], os.environ.get('HOLDER_COND') or SIX[p // 5 % 6]


def sleeve_of(name):
    kind, *more = name.split('|')[0].split(',')
    base = 'cotton,hoop=90,side' + ('' if kind == 'magic' else ',holder=' + kind)
    return ','.join([base, *more])


def episode(name, person, robot='', watch=None):
    import numpy as np
    from tools.dressing_path.ring import ring_up
    from tools.real_holder.start import begin
    from tools.tuned_script import run as script
    t0, (robot, cond) = time.time(), scene(person, robot)
    row = dict(holder=name, person=person, robot=robot, cond=cond, up=0.0, peak_n=99.0, error='')
    kind, *more = name.split('|')
    v = {k: float(x) for k, x in (m.split('=') for m in more)}
    try:
        env, t = begin(robot, cond, person, drive=v.items(), wrong=np.zeros(3) if kind.startswith('hand') else None)
        u, most, peak, steps, at, chair = env.unwrapped, np.zeros(2), 0.0, 0, 0, 0.0
        while True:
            _, _, term, trunc, info = env.step(np.clip(t.action(), -1, 1))
            steps += 1
            if info['total_force_on_human_newtons'] > peak:
                peak, at = info['total_force_on_human_newtons'], steps
            most = np.maximum(most, (info['cloth_force_on_human_newtons'], u.robot_force_newtons))
            chair = max(chair, sum(f for _, _, _, f in u.sim.contacts(set(u.robot_geoms) | set(u.sleeve.holder.geoms), u.furniture_geoms)))
            if watch:
                watch(u, t)
            if term or trunc:
                break
        row.update(up=round(ring_up(u)[0], 3), peak_n=round(peak, 2), cloth_n=round(float(most[0]), 2), own_n=round(float(most[1]), 2), chair_n=round(float(chair), 1), steps=steps, at=at, gender=u.gender, arm_mm=round(1000 * script.arm_radius(u), 1),
                   miss_mm=round(1000 * t.worst[0]), turn_deg=round(np.degrees(t.worst[1])), elbow_deg=round(np.degrees(t.way().angle)), stand=str(getattr(u, 'stand', '')))
    except Exception as err:                                                                             # noqa: BLE001
        if os.environ.get('LOUD'):
            raise
        script._ENVS.clear()
        row['error'] = '%s: %s' % (type(err).__name__, str(err)[:90])
    ok = not row['error'] and row['up'] >= script.UP
    row.update(good=int(ok and row['peak_n'] <= 10), good15=int(ok and row['peak_n'] <= 15), seconds=round(time.time() - t0, 1))
    return row


def one(job):
    name, person, robot = job
    if name == 'magic':
        from tools.measured_fabric.run import one as before
        r = before(('on', os.environ['ASSISTIVE_SLEEVE'], 'around', person))
        return dict({k: r[k] for k in r if k in FIELDS}, holder=name, own_n=r['robot_n'], good15=int(not r['error'] and float(r['up']) >= 0.6 and float(r['peak_n']) <= 15))
    return episode(name, person, robot)


def table(folder):
    from tools.measured_fabric.run import sign
    rows = [r for p in sorted(glob.glob(os.path.join(folder, '*.csv'))) for r in csv.DictReader(open(p))]
    base = {r['person']: int(r['good']) for r in rows if r['holder'] == 'magic'}
    print('| Holder | Good at 10 N | Good at 15 N | Not up | Over 10 N | by the holder or robot | Errors | Median N | Worst N | Better / worse than magic | p |\n%s' % ('|---' * 11 + '|'))
    for h in dict.fromkeys(r['holder'] for r in rows):
        S = [r for r in rows if r['holder'] == h]
        q = [r for r in S if not r['error']]
        n, f = sum(int(r['good']) for r in S), sorted(float(r['peak_n']) for r in q)
        pairs = [(int(r['good']), base[r['person']]) for r in S if r['person'] in base]
        b, w = sum(x > y for x, y in pairs), sum(x < y for x, y in pairs)
        print('| %s | %.0f %% (%d of %d) | %d | %d | %d | %d | %d | %.1f | %.1f | %d / %d | %.2g |' % (h, 100 * n / len(S), n, len(S), sum(int(r['good15']) for r in S), sum(float(r['up']) < 0.6 for r in q), sum(x > 10 for x in f),
              sum(float(r['own_n']) > 10 for r in q), len(S) - len(q), f[len(f) // 2] if f else 0, f[-1] if f else 0, b, w, sign(b, w)))
        by = {}
        for r in S:
            by.setdefault(r['robot'], []).append(int(r['good']))
        print('|   ' + ', '.join('%s %d/%d' % (k, sum(x), len(x)) for k, x in sorted(by.items())) + ' |')


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('--holders', default='wrist')
    a.add_argument('--people')
    a.add_argument('--robot', default='')
    a.add_argument('--cond', default='', help="all people of this one kind, for example '1.2 times thicker'")
    a.add_argument('--workers', type=int, default=4)
    a.add_argument('--out')
    a.add_argument('--table')
    a = a.parse_args()
    if a.table:
        return table(a.table)
    os.environ.update(ASSISTIVE_FRICTION='true', HOLDER_COND=a.cond)
    people = [p for x in a.people.split(',') for p in range(int(x.split('-')[0]), int(x.split('-')[-1]) + 1)]
    assert not set(people) & set(LOCKED), 'these people are locked for the final test'
    os.makedirs(a.out, exist_ok=True)
    for name in a.holders.split(';'):
        os.environ['ASSISTIVE_SLEEVE'] = sleeve_of(name)                # read by the workers, which start afresh for each holder
        path = os.path.join(a.out, '%s.csv' % name.replace('|', '.').replace(',', '.').replace('=', ''))
        old = {int(r['person']) for r in csv.DictReader(open(path))} if os.path.exists(path) else set()
        jobs = sorted(((name, p, a.robot) for p in people if p not in old), key=lambda j: scene(j[1], a.robot))
        with open(path, 'a', newline='') as f, mp.get_context('spawn').Pool(a.workers, maxtasksperchild=40) as pool:
            w = csv.DictWriter(f, FIELDS, restval='')
            if not old:
                w.writeheader()
            for r in pool.imap_unordered(one, jobs):
                w.writerow(r)
                f.flush()
    table(a.out)


if __name__ == '__main__':
    main()
