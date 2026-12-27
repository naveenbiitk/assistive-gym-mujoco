"""Many ways to take the sleeve off from one and the same start (hub card #516).

    ASSISTIVE_FRICTION=true ASSISTIVE_CLOTH_SKIN=arm python -m tools.over_hand.many --people 446000-446029 --methods "script|slow=0.03;gives way|slow=0.03" --step 0.0025 --workers 4 --out rows.csv

Until the robot begins to take the sleeve off, a run is the same for every method: the sleeve goes on, the robot goes back, the person moves the arm. That is about half of a run's time. Here every person's start is made once, and every
method goes on from it in a process of its own (fork), so nothing passes from one method to the next. The rows are those of tools/over_hand/run.py (``--check`` compares).
``--clear 30``: the person holds the arm at least so many mm over the wheelchair's armrest (``lifted``); without it the low arms lie on it. Goes on where it stopped. ``--more friction=0.65``: moist skin. ASSISTIVE_WRIST=measured: the wrist of card #517.
"""
import argparse
import csv
import fcntl
import json
import multiprocessing as mp
import multiprocessing.connection
import os
import time

os.environ.setdefault('OMP_NUM_THREADS', '1')

from tools.over_hand import run                                            # noqa: E402

FIELDS = ('method', 'person', 'robot', 'cond', 'skin', 'moist', 'clear', 'wrist', 'step', 'good', 'good15', 'old10', 'old15', 'start', 'up', 'peak_n', 'cloth_n', 'robot_n', 'before_n', 'room_mm', 'chair_mm', 'through', 'left_at_cm', 'steps', 'seconds', 'error', 'raw')


def chair(u):
    """mm between the arm and the wheelchair, where they are nearest (-: inside)."""
    import mujoco
    import numpy as np
    m, d, seg = u.sim.model, u.sim.data, np.zeros(6)
    near = lambda g: m.geom_contype[g] or m.geom_conaffinity[g]                                          # noqa: E731
    A = [g for g in u.human_geoms if near(g) and m.body(int(m.geom_bodyid[g])).name.split('/')[-1] in ('left_upperarm', 'left_elbow', 'left_forearm', 'left_wrist', 'left_hand')]
    return round(1000 * min(mujoco.mj_geomDistance(m, d, int(a), int(c), 0.3, seg) for a in A for c in u.furniture_geoms if near(c)), 1)


def room(u, change):
    """mm between the wheelchair and the arm in the posture that the joints' ``change`` (degrees, tools/sleeve_off/run.py ARMS) makes, by the geometry alone; a trembling arm at the worst end of its swing."""
    import mujoco
    import numpy as np

    from tools.sleeve_off.stand import postures
    m, d, seg, h, least = u.sim.model, u.sim.data, np.zeros(6), u.human, np.inf
    parts = [g for g in u.furniture_geoms if m.geom_contype[g] or m.geom_conaffinity[g]]
    held, swing = np.array(h.target_angles, float), np.array(h.tremors, float) if u.impairment == 'tremor' else 0.0
    for sign in (-1, 0, 1) if u.impairment == 'tremor' else (0,):
        h.target_angles = held + sign * swing
        H, some = postures(u, change, (1.0,))
        there = d.geom_xpos[H].copy(), d.geom_xmat[H].copy()
        d.geom_xpos[H], d.geom_xmat[H] = some[0]
        least = min(least, *(1000 * mujoco.mj_geomDistance(m, d, int(a), int(c), 0.3, seg) for a in H for c in parts))
        d.geom_xpos[H], d.geom_xmat[H] = there
    h.target_angles = held
    return float(least)


def lifted(u, arm, person, least):
    """The posture ``arm`` with the upper arm lowered only so far (in steps of 2.5 degrees) that the arm stays ``least`` mm off the wheelchair: a person who holds the arm over the armrest and does not lay it down.
    Returns the change of the joints, the room (mm) that it leaves and the room of the posture as the task has it."""
    import numpy as np

    from tools.sleeve_off import run as off
    if getattr(u, 'stand', None):
        u.stand.back()
    u.reset(seed=person)
    asked = off.ARMS[arm]
    first = room(u, asked)
    for x in np.arange(asked.get('shoulder_x', 0.0), -40.1, -2.5):
        change = dict(asked, shoulder_x=float(x))
        now = room(u, change)
        if now >= least:
            return change, now, first
    return asked, first, first


def begin(job):
    """The start of this person; ``run.one`` finds it made from now on."""
    from assistive_mujoco.envs.dressing import DressingEnv
    from tools.compare import sizes
    from tools.compare.run import skin
    from tools.sleeve_off import run as off
    sizes.finer(os.environ['ASSISTIVE_STEP'])                              # as in tools/compare/run.py ``one``
    DressingEnv.EVERY_PHYSICS_STEP = True
    skin('sleeve off')
    _, robot, arm, _, person = job
    u, row = off.scene(robot, 'nominal'), {}
    u.told_wrong = None
    if getattr(u.sleeve, 'top_eq', None):
        u.sleeve.hold_again()
    if getattr(u, 'stand', None):
        u.stand.back()
    least = os.environ.get('OVER_HAND_CLEAR')
    change, now, first = lifted(u, arm, person, float(least or -1000))
    if float(os.environ.get('OVER_HAND_ONLY') or 1e9) <= first:
        return False                                                       # room enough: this person is the same in both scenes
    off.ARMS[arm] = change                                                 # this process does nobody else
    row.update(room_mm=round(now, 1), room_as_asked_mm=round(first, 1), shoulder_x=change.get('shoulder_x', 0.0))
    t = off.ready(u, arm, person, row)
    row['chair_mm'] = chair(u)
    u.sleeve.hold_again = lambda: None                                     # only in the children: this process does nobody else

    def made(u2, arm2, person2, row2, watch=None):
        assert u2 is u and (arm2, person2) == (arm, person)
        row2.update(row)
        return t
    off.ready = made


def person(jobs, step, friction, put):
    """One person, all methods, in a process of its own."""
    os.environ['ASSISTIVE_STEP'] = step
    from tools.compare import sizes
    sizes.choose('sleeve off', 'usual')
    os.environ.setdefault('ASSISTIVE_START', '')
    os.environ['ASSISTIVE_MORE'] = '|friction=' + friction if friction else ''
    t0, bad = time.time(), ''
    try:
        if begin(jobs[0]) is False:
            return
    except Exception as x:                                                 # noqa: BLE001
        bad = '%s: %s' % (type(x).__name__, str(x)[:100])
    first = time.time() - t0
    for j in jobs:
        a, b = mp.Pipe(False)
        if bad:
            put(dict(method=j[3], person=j[4], robot=j[1], cond=j[2], good=0, good15=0, error=bad, step=step, moist=friction, clear=os.environ['OVER_HAND_CLEAR'], wrist=os.environ.get('ASSISTIVE_WRIST', '')))
            continue
        pid = os.fork()
        if not pid:
            t1 = time.time()
            try:
                r = run.one(j)
                raw = json.loads(r['raw'])
                b.send({**{k: r.get(k, '') for k in FIELDS}, **{k: raw.get(k, '') for k in ('old10', 'old15', 'before_n', 'room_mm', 'chair_mm', 'through', 'left_at_cm', 'skin')}, 'steps': raw.get('off_steps', ''), 'step': step, 'moist': friction, 'clear': os.environ['OVER_HAND_CLEAR'], 'wrist': os.environ.get('ASSISTIVE_WRIST', ''),
                        'seconds': round(time.time() - t1 + first / len(jobs)), 'raw': r['raw']})
            except BaseException as x:                                     # noqa: BLE001
                b.send(dict(method=j[3], person=j[4], robot=j[1], cond=j[2], good=0, good15=0, step=step, moist=friction, clear=os.environ['OVER_HAND_CLEAR'], wrist=os.environ.get('ASSISTIVE_WRIST', ''), error='%s: %s' % (type(x).__name__, str(x)[:100])))
            finally:
                os._exit(0)
        b.close()
        try:
            put(a.recv())
        except EOFError:
            put(dict(method=j[3], person=j[4], robot=j[1], cond=j[2], good=0, good15=0, step=step, moist=friction, clear=os.environ['OVER_HAND_CLEAR'], wrist=os.environ.get('ASSISTIVE_WRIST', ''), error='the process ended'))
        os.waitpid(pid, 0)


def people_of(text):
    out = []
    for x in text.split(','):
        lo, _, hi = x.partition('-')
        out += range(int(lo), int(hi or lo) + 1)
    return out


def writes(path):
    """A row goes straight into the file, one process at a time. (A queue between processes that fork stood still for half an hour: a lock held at the fork never opened again.)"""
    def put(r):
        with open(path, 'a', newline='') as f:
            fcntl.flock(f, fcntl.LOCK_EX)
            csv.DictWriter(f, FIELDS, restval='').writerow(r)
    return put


def alone(jobs, step, friction, path):
    person(jobs, step, friction, writes(path))


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for x in ('people', 'methods', 'out'):
        a.add_argument('--' + x, required=True)
    a.add_argument('--workers', type=int, default=1)
    a.add_argument('--step', default='0.0025')
    a.add_argument('--more', default='')
    a.add_argument('--clear', default='')
    a.add_argument('--only', default='', help='a number of mm: only the people with less room than this in the posture as asked')
    a = a.parse_args()
    os.environ['OVER_HAND_CLEAR'], os.environ['OVER_HAND_ONLY'] = a.clear, a.only
    from tools.compare.others import jobs
    from tools.compare.run import LOCKED
    people = people_of(a.people)
    assert os.environ.get('ASSISTIVE_FRICTION') == 'true' and not {*people} & LOCKED and a.more[:9] in ('', 'friction=')
    have = set()
    if os.path.exists(a.out):
        with open(a.out) as f:
            r = csv.DictReader(f)
            assert tuple(r.fieldnames or FIELDS) == FIELDS, 'other columns: another file, please'
            have = {(x['method'], int(x['person'])) for x in r}
    else:
        with open(a.out, 'w', newline='') as f:
            csv.DictWriter(f, FIELDS).writeheader()
    todo = [J for p in people if (J := [j for j in jobs('sleeve off', a.methods.split(';'), [p]) if (j[3], p) not in have])]
    ctx, runs = mp.get_context('spawn'), []
    while todo or runs:
        while todo and len(runs) < a.workers:
            runs.append(ctx.Process(target=alone, args=(todo.pop(0), a.step, a.more[9:], a.out)))
            runs[-1].start()
        mp.connection.wait([r.sentinel for r in runs])
        for r in [r for r in runs if r.exitcode is not None]:
            assert r.exitcode == 0, 'a process ended with %s; the same command goes on' % r.exitcode
            runs.remove(r)


if __name__ == '__main__':
    main()
