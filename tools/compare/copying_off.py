"""Sleeve off, learned by copying our script, with everything else as in learning by trial and error (card 455): PPO's network, its senses, its slow-down rule (rl_off.py).

    python tools/friction/friction.py cone=1,impratio=100 tools.compare.copying_off --out RUNS/0 --people 570000-571499 --workers 8         # the script drives and is written down
    python -m tools.compare.copying fit --fingers --runs RUNS/0 --out copy_0.npz --seed 0                                                          # needs torch, no simulation
    python tools/friction/friction.py cone=1,impratio=100 tools.compare.run --task "sleeve off" --step 0.005 --methods "script;through=1|slow=0.03;copy=copy_0.npz|slow=0.03" --people 446000-446099 --out rows.csv

The script says where its hand would go, when it closes or opens its fingers and where between them it wants the edge; the hand of the network does it. So what is written down is what the network will
meet. That the script loses nothing on this way is seen in the method ``through=1``. In half of the runs its moves are shaken, so that it shows how to come back. Started again with the same --out it goes on.

Card 470: --sizes real, on bodies as thick as US adults have them (ASSISTIVE_BODY=real), with the sleeve put on as in the common command's --start way; the teacher is the script for thick bodies.

One difference to PPO: PPO's fingers take the edge that is nearest to the hand. The script's hand stands 7 cm over the edge it wants, and there the other edge is often nearer: the script through PPO's
hand was good for 54 % of 95 used people instead of 86 % (commit 9a7157d). So this network says four numbers more: how far from
the hand the fingers close, and whether they take 6 to 8 cm of the edge or one point, as the script does on a trembling arm. They take what is within 5 cm of there, the script's own rule.
"""
import argparse
import json
import os
import time
from pathlib import Path

os.environ.setdefault('OMP_NUM_THREADS', '1')

import numpy as np                                                                                       # noqa: E402

from tools.compare import rl_off                                                                         # noqa: E402

SLOW, SHAKEN, TOGETHER, STEPS, REAL_STEPS = 0.03, 0.2, 10, 500, 900                    # STEPS: 50 s, because the script needs 23 to 29 s; PPO found a faster way and has 30 s. The script for thick bodies needs up to 80 s
OPEN, LET_GO = -1.0, -2.6                                               # what the network learns for open fingers: half way to 'closed' lies where rl_off's fingers close (0) and, from closed ones, where they open (-0.8)
NEAR = 0.015                                                            # m: so near to the place where the script closes or opens its fingers the network learns to do the same
FAR_AWAY, REACH, DOES = 0.1, 0.05, 8                                    # m: how far from the hand its fingers can close; how near the edge has to be there


def taught():
    """The way of the script that is copied: ours of the usual body, or the one for thick bodies."""
    from tools.compare.others import OFF, more_ways
    return more_ways()['sleeve off']['script, thick bodies'] if rl_off.real() else OFF


class Fingers(rl_off.Fingers):
    """Orders of eight: the way of the hand, close or open, where from the hand the fingers close, and whether they take one point."""
    place, pinch = np.zeros(3), False

    def takes(self):
        s, at = self.u.sleeve, self.at() + self.place
        found = [s.within([k], at, REACH) for k in (0, len(s.positions()) - s.N_AROUND)]                 # one point of each edge
        found = [f[0] for f in found if f]
        if not found:
            return []
        k, n = min(found, key=lambda k: np.linalg.norm(s.positions()[k] - at)), s.N_AROUND
        first = 0 if k < n else len(s.positions()) - n
        return [first + (k - first + i) % n for i in ((0,) if self.pinch else (-1, 0, 1))]

    def joints(self, a):
        self.place, self.pinch = FAR_AWAY * np.asarray(a[4:7], float), a[7] > 0
        return super().joints(a[:4])


def drive(u, t, go, robot, way, slow=SLOW, rng=None, shaken=0.0, book=None):
    """The script takes the sleeve off through the network's hand. ``book``: two lists that get what was seen and what was ordered. Returns how far the hand was behind at the end."""
    from tools.compare.rl import FAR
    from tools.sleeve_off import run as off
    s, toward = u.sleeve, off.toward
    fingers = Fingers(u, t, slow)
    senses, own, inside, closed, place, open_since = rl_off.Senses(u, robot, fingers), {k: getattr(s, k) for k in ('hold', 'release', 'let_go', 'within')}, False, False, np.array([0, 0, 0, -1.0]), 0

    def goes(_u, _t, goal):                                             # in place of the joints' speeds: the way to the goal, m
        return toward(_u, _t, goal) if inside else np.asarray(goal, float) - fingers.at()

    def says(name):
        def f(*a):
            nonlocal closed, place, open_since
            if inside:
                return own[name](*a)
            if name == 'within':                                        # where it closes; so all the moments since the fingers opened were on the way to this place
                place = np.append(np.clip((np.asarray(a[1], float) - fingers.at()) / FAR_AWAY, -1, 1), 1.0 if len(a[0]) == 1 else -1.0)
                for order in book[1][open_since:] if book else ():
                    order[4:] = place
                return own[name](*a)
            closed = bool(a[0]) if name == 'hold' else False if name == 'let_go' else closed
            open_since = len(book[1]) if book and name == 'let_go' else open_since
        return f

    def moves(way_there):
        nonlocal inside
        seen, order = senses.see(), np.concatenate([np.clip(np.asarray(way_there, float) / FAR, -1, 1), [1.0 if closed else LET_GO if fingers.held else OPEN], place])
        if book and senses.on:                                          # with the arm out the network is not asked any more
            if not np.isfinite(seen).all():
                raise FloatingPointError('nonfinite step')
            book[0].append(seen)
            book[1].append(order)
        done = np.clip(order + (shaken * np.append(rng.standard_normal(3), np.zeros(5)) if shaken else 0.0), -1, 1)
        senses.act, inside = done[:4], True
        try:
            go(fingers.joints(done))
        finally:
            inside = False
        senses.k += 1
        senses.force = u.cloth_force_newtons
    off.toward = goes
    for k in own:
        setattr(s, k, says(k))
    try:
        return SCRIPT(u, t, moves, **{k: v for k, v in off.way_of(way).items() if k not in ('wrong', 'slow')})
    finally:
        off.toward = toward
        for k in own:
            delattr(s, k)


HOLDS = 59                                                              # in rl_off.Senses: whether the fingers have the edge


def clearer(S, A, near=None):
    """One run as the network learns it. The script closes its fingers in one moment of about 80, and a network that is taught that says 'open' in all of them: the first one never closed them (card 455).
    So all the moments just before, in which the hand is already nearly there, say the same, and the place where the fingers close is told from where the hand is at each moment.
    ``near``: another distance than NEAR (m)."""
    A, held, there = A.copy(), S[:, HOLDS] > 0.5, S[:, :9].reshape(-1, 3, 3).mean(axis=1)                  # there: from the hand to the arm as told, so it tells how the hand moves
    begin = 0
    for k in range(len(S)):
        if held[k] == (A[k, 3] > 0):                                    # the fingers stay as they are
            continue
        far = there[begin:k + 1] - there[k]                             # from the hand then to where it changes the grip
        there_yet = np.linalg.norm(far, axis=1) < (near or NEAR)
        first = begin + (np.flatnonzero(~there_yet)[-1] + 1 if (~there_yet).any() else 0)
        A[first:k + 1, 3] = A[k, 3]
        if not held[k]:
            A[begin:k + 1, 4:7] = np.clip(A[k, 4:7] + far / FAR_AWAY, -1, 1)
        begin = k + 1
    return A


def changes(S, A, says):
    """Of the grips and of the let-gos of the script: how many the network does too, within the moments in which the hand is nearly there; and how often it does so elsewhere, of all other moments."""
    held, out = S[:, HOLDS] > 0.5, {}
    for name, now, wants, does in (('closes', ~held, A[:, 3] > 0, says[:, 3] > 0), ('opens', held, A[:, 3] < rl_off.OPENS, says[:, 3] < rl_off.OPENS)):
        w = np.append(False, now & wants)
        part = np.cumsum(w[1:] & ~w[:-1]) * w[1:]                       # the moments that belong together
        out[name] = (len({p for p in part[does] if p}), int(part.max(initial=0)), float((does & now & ~wants).sum() / max(1, (now & ~wants).sum())))
    return out


def tell(S, A, says):
    for name, (did, of, else_) in changes(S, A, says).items():
        print('people held out: it %s the fingers in %d of %d of the script\'s places, and in %.2f %% of the other moments' % (name, did, of, 100 * else_), flush=True)


def script():
    from tools.sleeve_off.run import undress
    return undress


SCRIPT = script()


def copied(path):
    from tools.compare.rl import layers
    w = dict(np.load(path))
    assert len(w['mean']) == rl_off.SEES and len(w['b2']) == DOES
    return lambda: lambda x: layers(w, x)


def plans(path, person, every=8, grips=False):
    """A run plans at its first moment, and anew whenever 8 orders are carried out. The same person gets the same noise again.
    ``grips``: also when the fingers have closed or opened. The old plan was made for the other grip: its last orders, still on the way to the edge, pull at the cloth that is now held (card 470)."""
    from tools.compare.diffusion import PAIR
    from tools.diffusion.net import Net

    def start():
        net, rng, left, held = Net.load(path), np.random.default_rng([393, person]), [], None
        assert net.n_obs == rl_off.SEES and net.n_act == DOES

        def says(x):
            nonlocal held
            if grips and held not in (None, x[HOLDS] > 0.5):
                left.clear()
            held = x[HOLDS] > 0.5
            if not left:
                left.extend(net.plans(PAIR, np.asarray(x)[None], rng)[0][:every])
            return left.pop(0)
        return says
    return start


def undress(name, person=0):
    """The methods ``through=1|slow=0.03``, the script with the network's hand and fingers, ``copy=net.npz|slow=0.03``, the network, and
    ``diffusion=net.npz|slow=0.03``, Diffusion Policy from the same runs (diffusion.py, card 466): it plans 16 orders, and after 8 of them anew;
    with ``|grips=1`` also after every change of the grip (card 470).
    ``|further=1``: when the arm seems to be out, the hand goes on for a second with its last order, as the script does. It is told the arm 2 cm wrong: in the test of card 455 the networks stood still
    with one to three rings still over the finger tips in 73 of 123 runs with the sleeve still on."""
    (kind, _, path), *more = name.split('|')[0].partition('='), *name.split('|')[1:]
    more = dict(x.split('=') for x in more)
    slow = float(more['slow']) if more.get('slow') else None
    if kind == 'through':
        return lambda u, t, go, robot: drive(u, t, go, robot, taught(), slow)
    further = more.get('further') == '1'
    orders = plans(path, person, grips=more.get('grips') == '1') if kind == 'diffusion' else copied(path)

    def run(u, t, go, robot):
        says = orders()
        fingers = Fingers(u, t, slow)
        senses, clear, t.phase, a = rl_off.Senses(u, robot, fingers), 0, 'pull', np.zeros(DOES)
        for _ in range(REAL_STEPS if rl_off.real() else STEPS):
            x = senses.see()
            clear = clear + 1 if senses.on == 0 else 0                  # as in rl_off.undress: with the arm out it stands still and watches for a second; with ``further`` its hand goes on as the script's does
            if clear > 10:
                break
            a = (np.array([*a[:3], 0, *a[4:]]) if further else np.zeros(DOES)) if clear else np.clip(says(x), -1, 1)      # 0: the fingers stay as they are
            go(np.zeros(u.action_robot_len, np.float32) if clear and not further else fingers.joints(a))
            senses.act = np.append(a[:3], 1.0 if fingers.held else -1.0)          # as in the script's runs, where an order to close never came to nothing
            senses.k += 1
            senses.force = u.cloth_force_newtons
        return 0.0
    return run


def some(job):
    """The runs of a few people with one robot, each start used twice with another measuring error."""
    from assistive_mujoco.envs.dressing import DressingEnv
    from tools.compare import sizes
    from tools.compare.rl_off import SleeveOff
    from tools.sleeve_off import run as off
    people, a, out = *job, []
    way = taught()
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
            try:
                drive(u, t, go, env.robot, way, SLOW, rng, SHAKEN * ((p // 20 + again) % 2), (S, A))
                row.update(left=off.rings(u), peak=round(peak, 2), steps=len(S))
            except Exception as x:                                                                       # noqa: BLE001
                row['error'] = '%s: %s' % (type(x).__name__, str(x)[:90])
            out.append((row, np.array(S, np.float32), np.array(A, np.float32)))
    return out


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--out', required=True)
    p.add_argument('--people', required=True)
    p.add_argument('--again', type=int, default=2, help='runs from each start; real sizes: 6 or more, because every start is a scene of its own')
    p.add_argument('--sizes', default='usual', choices=('usual', 'real'))
    p.add_argument('--step', default='0.005')
    p.add_argument('--workers', type=int, default=8)
    a = p.parse_args()
    import multiprocessing as mp

    import mujoco

    from tools.compare import sizes
    from tools.compare.run import LOCKED
    assert mujoco.__version__ == '4.2.0' and os.environ.get('ASSISTIVE_FRICTION') == 'true' and os.environ.get('ASSISTIVE_BODY', '') == ('real' if a.sizes == 'real' else '')
    sizes.choose('sleeve off', a.sizes)
    os.environ['ASSISTIVE_START'] = 'way' if a.sizes == 'real' else ''
    lo, hi = map(int, a.people.split('-'))
    assert not any(lo <= x <= hi for x in LOCKED), 'these people are locked for the final test'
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
