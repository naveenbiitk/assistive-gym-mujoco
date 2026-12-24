"""The cotton sleeve on with a hoop that lets go, on people of real size (hub card #421).

    python -m tools.hoop_off.run --ways 'wrist,front=75,clip' --kind usual --people 446000-446029 --out rows.csv       # goes on where it stopped
    python -m tools.hoop_off.run --table rows.csv

A way: the holder as in ``ASSISTIVE_SLEEVE`` (holder.py), then after | numbers for ``drive.py`` and ``notice.py``. 'wide=auto' takes the smallest of ``SIZES`` that leaves the arm enough room.
Kinds: 'usual', card #420's people (body of tubes); 'real', every part of the body from tables of US adults (sizes.py, ASSISTIVE_BODY=real).
Every row goes on until 10 s after the hoop has left. A way that ends in '|keep=1' stops when the sleeve is up.
"""
import argparse
import csv
import multiprocessing as mp
import os
import time

os.environ.setdefault('OMP_NUM_THREADS', '1')

FIELDS = ('way', 'kind', 'person', 'robot', 'cond', 'gender', 'round_cm', 'wide', 'good', 'good15', 'let_go', 'let_go15', 'up', 'peak_n', 'cloth_n', 'own_n', 'chair_n', 'steps', 'at', 'on_what', 'slope', 'out_n', 'out_cloth_n', 'out_own_n', 'out_miss_mm', 'out_up',
          'up_1s', 'up_2s', 'up_5s', 'up_10s', 'said_empty', 'was_empty', 'stuck', 'tries', 'elbow_deg', 'stand', 'error', 'seconds')
LOCKED = range(500000, 500300)
SIZES, ROOM = (1.0, 1.2), 1.82                                           # times the usual opening of 11 cm radius; the opening's radius over the arm's that is asked for: arms over 38 cm around get the wide one
OWN = ('keep', 'thick', 'wrong')                                         # numbers of a way that are for this file, not for drive.py


def split(way):
    holder, *more = way.split('|')
    v = {k: float(x) for k, x in (m.split('=') for m in more)}
    return holder.split(','), v


def size_for(radius):
    """The smallest sleeve and hoop with enough room for an arm of this radius (m), which a tape measure gives."""
    return next((s for s in SIZES if 0.11 * s >= ROOM * radius), SIZES[-1])


def episode(job, watch=None):
    way, kind, person = job
    import numpy as np
    from tools.dressing_path.ring import ring_up
    from tools.hoop_off import people
    from tools.hoop_off.release import LetGo
    from tools.hoop_off.sizes import ARM, body
    from tools.real_holder import run as before
    from tools.real_holder import start
    from tools.tuned_script import run as script
    t0 = time.time()
    holder, v = split(way)
    own = {k: v.pop(k) for k in OWN if k in v}
    robot, cond = before.scene(person) if kind == 'usual' else people.scene(person)
    row = dict(way=way, kind=kind, person=person, robot=robot, cond=cond, up=0.0, peak_n=99.0, error='', wide=1.0)
    env, usual, t, off = None, script.env_of, None, None
    try:
        arm = ARM[people.gender(person)] / (200 * np.pi) * (body(person, people.gender(person))[0] if kind == 'real' else 1)      # m, as a tape measure gives it
        given = dict((h.split('=') + ['1'])[:2] for h in holder)
        row['wide'] = size_for(arm) if given.get('wide') == 'auto' else float(given.get('wide', 1))
        holder = ['wide=%g' % row['wide'] if h == 'wide=auto' else h for h in holder]
        if own.get('thick', 1):
            v.setdefault('arm', arm)
            v.setdefault('high', (0.11 * row['wide'] + 0.011 * ('clip' in given)) * np.sin(np.radians(float(given.get('front', 90)))) + 0.006)
        os.environ['ASSISTIVE_SLEEVE'] = 'cotton,hoop=90,side,holder=' + ','.join(holder)
        if kind == 'real':
            script.env_of = lambda r, c: people.env_of(r, c, person)
        else:
            people.forget(os.environ['ASSISTIVE_SLEEVE'])
        wrong = None if not holder[0].startswith('hand') else np.zeros(3)
        if 'wrong' in own:
            from tools.real_holder.drive import told
            wrong = told(None, person, own['wrong'])
        from tools.hoop_off.notice import Notice
        env, t = start.begin(robot, cond, person, longer=1500, drive=v.items(), wrong=wrong, driver=Notice, settle=kind == 'real')
        u, most, peak, steps, at, chair, still, what = env.unwrapped, np.zeros(2), 0.0, 0, 0, 0.0, 0, ''
        row.update(gender=u.gender, round_cm=round(200 * np.pi * script.arm_radius(u), 1))
        hoop = set(u.robot_geoms) | set(u.sleeve.holder.geoms)

        def step(a):
            nonlocal chair
            env.step(np.clip(a, -1, 1))
            chair = max(chair, sum(f for _, _, _, f in u.sim.contacts(hoop, u.furniture_geoms)))
            if watch:
                watch(u, t)
        while steps < 300 + 250 * (t.tries - 1 + t.back) and still < 5:
            step(t.action())
            steps += 1
            now = u.robot_force_newtons + u.cloth_force_newtons
            if now > peak:
                peak, at = now, steps
                what = max(((f, '%s on %s' % tuple(u.sim.model.body(u.sim.model.geom_bodyid[g]).name.split('/')[-1] for g in (a, b))) for a, b, _, f in u.sim.contacts(hoop, u.human_geoms)), default=(0, 'cloth'))[1]
            most = np.maximum(most, (u.cloth_force_newtons, u.robot_force_newtons))
            still = still + 1 if t.finished else 0
        row.update(up=ring_up(u)[0], peak_n=peak, cloth_n=most[0], own_n=most[1], steps=steps, at=at, on_what=what, tries=t.tries, stuck=t.stuck, said_empty=len(t.said), was_empty=sum(x[2] for x in t.said), elbow_deg=round(np.degrees(t.way().angle)), stand=str(getattr(u, 'stand', '')))
        if row['up'] >= script.UP and not own.get('keep'):
            off = LetGo(u, t)
            for _ in range(off.total):
                step(off.action())
                off.look()
            row.update(off.row)
        row['chair_n'] = chair
    except Exception as err:                                                                             # noqa: BLE001
        if os.environ.get('LOUD'):
            raise
        script._ENVS.clear()
        row['error'] = '%s: %s' % (type(err).__name__, str(err)[:90])
    finally:
        script.env_of = usual
        if off:
            off.undo()
        if t is not None and t.holder.clip:
            t.holder.open(0)
    on = not row['error'] and row['up'] >= script.UP
    for k, n in ('', 10), ('15', 15):
        row['good' + k] = int(on and row['peak_n'] <= n)
        row['let_go' + k] = int(on and max(row['peak_n'], row.get('out_n', 99)) <= n and row['out_miss_mm'] <= 50) if 'out_n' in row else ''
    row['seconds'] = time.time() - t0
    return {k: round(float(x), 3) if isinstance(x, (float, np.floating)) else x for k, x in row.items() if k in FIELDS}


def table(paths):
    import numpy as np
    from tools.measured_fabric.run import sign
    rows = [r for p in paths for r in csv.DictReader(open(p))]
    first = None
    for key in dict.fromkeys((r['kind'], r['way']) for r in rows):
        S = [r for r in rows if (r['kind'], r['way']) == key]
        q = [r for r in S if not r['error']]
        num = lambda k, Q=q: np.array([float(r[k]) for r in Q if r[k] != ''] or [np.nan])                 # noqa: E731
        n = lambda k: sum(r[k] == '1' for r in S)                                                         # noqa: E731
        print('%s | %s: good %d of %d (15 N %d), hoop out too %d (%d) | not up %d, over 10 N %d, errors %d | force median %.1f, most %.1f' % (*key, n('good'), len(S), n('good15'), n('let_go'), n('let_go15'), sum(num('up') < 0.6), sum(num('peak_n') > 10), len(S) - len(q), np.median(num('peak_n')), num('peak_n').max()))
        o = [r for r in q if r.get('out_n')]
        if o:
            print('    hoop out, %d: most on the person median %.1f, highest %.1f N (hoop or robot %.1f) | sleeve %.2f in the hand, %.2f hoop out, %.2f 10 s later; at 0.6: %d, above the elbow: %d' % (
                len(o), np.median(num('out_n', o)), num('out_n', o).max(), num('out_own_n', o).max(), np.median(num('up', o)), np.median(num('out_up', o)), np.median(num('up_10s', o)), sum(num('up_10s', o) >= 0.6), sum(num('up_10s', o) > 0)))
        by = {}
        for r in S:
            by.setdefault(r['robot'], []).append(int(r['good']))
        print('    ' + ', '.join('%s %d/%d' % (k, sum(x), len(x)) for k, x in sorted(by.items())) + ' | misses: ' + '; '.join('%s %s %s cm up %s %s N %s%s' % (r['person'], r['robot'], r['round_cm'], r['up'][:4], r['peak_n'][:4], r['on_what'], r['error'][:40]) for r in S if r['good'] != '1')[:1500])
        now = {r['person']: int(r['good']) for r in S}
        first = first or now
        both = [(now[p], first[p]) for p in now if p in first]
        b, w = sum(x > y for x, y in both), sum(x < y for x, y in both)
        if b or w:
            print('    against the first row: %d better, %d worse, p = %.2g' % (b, w, sign(b, w)))


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('--ways', default='wrist,front=75,clip')
    a.add_argument('--kind', default='usual', choices=('usual', 'real'))
    a.add_argument('--people')
    a.add_argument('--workers', type=int, default=4)
    a.add_argument('--out')
    a.add_argument('--table', nargs='+')
    a = a.parse_args()
    if a.table:
        return table(a.table)
    os.environ.update(ASSISTIVE_FRICTION='true', ASSISTIVE_BODY={'usual': 'tubes', 'real': 'real'}[a.kind])
    people = [p for x in a.people.split(',') for p in range(int(x.split('-')[0]), int(x.split('-')[-1]) + 1)]
    assert not set(people) & set(LOCKED), 'these people are locked for the final test'
    old = {(r['way'], r['kind'], int(r['person'])) for r in csv.DictReader(open(a.out))} if os.path.exists(a.out) else set()
    jobs = [(w, a.kind, p) for w in a.ways.split(';') for p in sorted(people, key=lambda p: (p % 5, p // 5 % 6, p)) if (w, a.kind, p) not in old]
    with open(a.out, 'a', newline='') as f, mp.get_context('spawn').Pool(a.workers, maxtasksperchild=12) as pool:
        w = csv.DictWriter(f, FIELDS, restval='')
        if not old:
            w.writeheader()
        for r in pool.imap_unordered(episode, jobs):
            w.writerow(r)
            f.flush()
    table([a.out])


if __name__ == '__main__':
    main()
