"""Sleeve off, learned by copying our script, with everything else as in learning by trial and error (card 455): PPO's network, its senses, its hand and fingers, its slow-down rule (rl_off.py).

    python tools/friction/friction.py cone=1,impratio=100 tools.compare.copying_off --out RUNS/0 --people 570000-571499 --workers 8         # the script drives and is written down
    python -m tools.compare.copying fit --runs RUNS/0 --out copy_0.npz --seed 0                                                            # needs torch, no simulation
    python tools/friction/friction.py cone=1,impratio=100 tools.compare.run --task "sleeve off" --step 0.005 --methods "script;through=1|slow=0.03;copy=copy_0.npz|slow=0.03" --people 446000-446099 --out rows.csv

The script says where its hand would go and when it closes or opens its fingers; the hand and the fingers of the network do it. So what is written down is what the network will meet. That the script
loses nothing on this way is seen in the method ``through=1``. In half of the runs its moves are shaken, so that it shows how to come back. Started again with the same --out it goes on.
"""
import argparse
import json
import os
import time
from pathlib import Path

os.environ.setdefault('OMP_NUM_THREADS', '1')

import numpy as np                                                                                       # noqa: E402

SLOW, SHAKEN, TOGETHER, STEPS = 0.03, 0.2, 10, 500                    # STEPS: 50 s, because the script needs 23 to 29 s; PPO found a faster way and has 30 s
OPEN, LET_GO = -1.0, -2.6                                               # what the network learns for open fingers: half way to 'closed' lies where rl_off's fingers close (0) and, from closed ones, where they open (-0.8)


def drive(u, t, go, robot, way, slow=SLOW, rng=None, shaken=0.0, keep=None, takes='near'):
    """The script takes the sleeve off through the network's hand. ``keep(seen, order)`` gets every moment. Returns how far the hand was behind at the end."""
    from tools.compare import rl_off
    from tools.compare.rl import FAR
    from tools.sleeve_off import run as off
    s, toward = u.sleeve, off.toward
    fingers, wish = rl_off.Fingers(u, t, slow), []
    near = fingers.takes
    senses, own, inside, closed = rl_off.Senses(u, robot, fingers), {k: getattr(s, k) for k in ('hold', 'release', 'let_go')}, False, False

    def goes(_u, _t, goal):                                             # in place of the joints' speeds: the way to the goal, m
        return toward(_u, _t, goal) if inside else np.asarray(goal, float) - fingers.at()

    def says(name):
        def f(*a):
            nonlocal closed
            if inside:
                return own[name](*a)
            closed = bool(a[0]) if name == 'hold' else False if name == 'let_go' else closed
            wish[:] = a[0] if name == 'hold' else wish
        return f

    def moves(way_there):
        nonlocal inside
        seen, order = senses.see(), np.append(np.clip(np.asarray(way_there, float) / FAR, -1, 1), 1.0 if closed else LET_GO if fingers.held else OPEN)
        if keep and senses.on:                                          # with the arm out the network is not asked any more
            keep(seen, order)
        senses.act = np.clip(order + (shaken * np.append(rng.standard_normal(3), 0.0) if shaken else 0.0), -1, 1)
        inside = True
        try:
            go(fingers.joints(senses.act))
        finally:
            inside = False
        senses.k += 1
        senses.force = u.cloth_force_newtons
    def takes_it():                                                     # only to find out what the network's fingers do otherwise than the script's
        n, got = s.N_AROUND, near()
        if takes == 'edge':
            k = np.arange(n) + (0 if wish[0] < n else len(s.positions()) - n)
            j = int(np.argmin(np.linalg.norm(s.positions()[k] - fingers.at(), axis=1)))
            got = [int(k[(j + i) % n]) for i in (-1, 0, 1)]
        elif takes == 'points':
            got = list(wish)
        if os.environ.get('SAY'):
            x = near()
            print('TAKES', robot, 'script', wish, 'fingers', x, 'edge', 'same' if x and (x[0] < n) == (wish[0] < n) else 'OTHER', flush=True)
        return got
    fingers.takes = takes_it
    off.toward = goes
    for k in own:
        setattr(s, k, says(k))
    try:
        return SCRIPT(u, t, moves, **{k: v for k, v in off.way_of(way).items() if k not in ('wrong', 'slow')})
    finally:
        off.toward = toward
        for k in own:
            delattr(s, k)


def script():
    from tools.sleeve_off.run import undress
    return undress


SCRIPT = script()


def undress(name):
    """The method ``through=1|slow=0.03``: the script with the network's hand and fingers."""
    from tools.compare.others import OFF
    v = dict(x.split('=') for x in name.split('|')[1:])
    return lambda u, t, go, robot: drive(u, t, go, robot, OFF, float(v['slow']) if 'slow' in v else None, takes=v.get('takes', 'near'))


def some(job):
    """The runs of a few people with one robot, each start used twice with another measuring error."""
    from assistive_mujoco.envs.dressing import DressingEnv
    from tools.compare import sizes
    from tools.compare.others import OFF
    from tools.compare.rl_off import SleeveOff
    from tools.sleeve_off import run as off
    people, a, out = *job, []
    sizes.finer(a['step'])
    DressingEnv.EVERY_PHYSICS_STEP = True
    env = SleeveOff(people[0] % 5)
    for p in people:
        env.make(p)
        for again in range(a['again']):
            row, S, A = dict(person=p, again=again, robot=env.robot, left=9, peak=99.0, steps=0, error=''), [], []
            if env.kept is None:
                out.append((dict(row, error='no start'), None, None))
                break
            if again:
                env.kept.back()
            u, t, rng, peak = env.u, env.teacher, np.random.default_rng([455, p, again]), 0.0
            assert u.sim.model.opt.cone == 1 and u.sim.model.opt.impratio == 100, 'not the true friction'
            e = rng.normal(size=3)
            u.told_wrong = 0.02 * e / np.linalg.norm(e)
            t.phase = 'pull'

            def go(joints):
                nonlocal peak
                info = u.step(np.clip(joints, -1, 1))[4]
                peak = max(peak, float(info['largest_forces_newtons'][0]))

            def keep(seen, order):
                if not np.isfinite(seen).all():
                    raise FloatingPointError('nonfinite step')
                S.append(seen)
                A.append(order)
            try:
                drive(u, t, go, env.robot, OFF, SLOW, rng, SHAKEN * ((p // 20 + again) % 2), keep)
                row.update(left=off.rings(u), peak=round(peak, 2), steps=len(S))
            except Exception as x:                                                                       # noqa: BLE001
                row['error'] = '%s: %s' % (type(x).__name__, str(x)[:90])
            out.append((row, np.array(S, np.float32), np.array(A, np.float32)))
    return out


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--out', required=True)
    p.add_argument('--people', required=True)
    p.add_argument('--again', type=int, default=2)
    p.add_argument('--step', default='0.005')
    p.add_argument('--workers', type=int, default=8)
    a = p.parse_args()
    import multiprocessing as mp

    import mujoco

    from tools.compare.run import LOCKED
    assert mujoco.__version__ == '4.2.0' and os.environ.get('ASSISTIVE_FRICTION') == 'true' and not os.environ.get('ASSISTIVE_BODY')
    lo, hi = map(int, a.people.split('-'))
    assert not any(lo <= x[-1] and hi >= x[0] for x in LOCKED), 'these people are locked for the final test'
    out, t0 = Path(a.out), time.time()
    out.mkdir(parents=True, exist_ok=True)
    if (out / 'rows.jsonl').exists():                                   # a line that was cut off when it stopped is not a row
        with open(out / 'rows.jsonl', 'rb+') as f:
            f.truncate(f.read().rfind(b'\n') + 1)
    rows = [json.loads(x) for x in open(out / 'rows.jsonl')] if (out / 'rows.jsonl').exists() else []
    have, G = {r['person'] for r in rows}, {}
    for q in range(lo, hi + 1):
        if q not in have:
            G.setdefault(q % 5, []).append(q)
    J = [(P[i:i + TOGETHER], dict(step=a.step, again=a.again)) for i in range(0, max(map(len, G.values()), default=0), TOGETHER) for P in G.values() if P[i:i + TOGETHER]]
    fine = lambda r: not r['error'] and r['left'] == 0 and r['peak'] <= 10                               # noqa: E731
    with mp.get_context('spawn').Pool(a.workers, maxtasksperchild=4) as pool:
        for n, got in enumerate(pool.imap_unordered(some, J)):
            keep = [x for x in got if x[1] is not None and len(x[1]) and not x[0]['error']]
            name = '%d.npz' % got[0][0]['person']
            if keep:                                                    # first the moments, then the rows that say they are there
                np.savez(out / name, S=np.concatenate([x[1] for x in keep]), A=np.concatenate([x[2] for x in keep]), n=[len(x[1]) for x in keep], person=[x[0]['person'] for x in keep], good=[fine(x[0]) for x in keep])
            new = [dict(x[0], file=name if keep else '') for x in got]
            rows += new
            with open(out / 'rows.jsonl', 'a') as f:
                f.writelines(json.dumps(r) + '\n' for r in new)
            if n % 10 == 9 or n == len(J) - 1:
                began = [r for r in rows if r['error'] != 'no start']
                print('%s %d runs, good %.0f %%, over 10 N %d, sleeve still on %d, errors %d, no start %d, %d moments, longest %d, %.0f min' % (
                    time.strftime('%H:%M'), len(began), 100 * np.mean([fine(r) for r in began]), sum(10 < r['peak'] < 99 for r in began), sum(0 < r['left'] < 9 for r in began), sum(bool(r['error']) for r in began),
                    len(rows) - len(began), sum(r['steps'] for r in began), max(r['steps'] for r in began), (time.time() - t0) / 60), flush=True)


if __name__ == '__main__':
    main()
