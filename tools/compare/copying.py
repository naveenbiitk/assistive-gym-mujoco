"""Sleeve on, learned by copying the script ``way``, with everything else as in learning by trial and error (card 444).

The network, what it sees, the way of the hand it says (up to 6 cm in 0.1 s), the classical layer below and the slow-down rule are those of PPO (rl.py). Only the learning differs.

    python -m tools.compare.copying drive --out RUNS/0 --people 470000-471499 --workers 8                                   # the script drives and is written down
    python -m tools.compare.copying drive --out RUNS/1_driven --people 473000-473499 --net copy_0.npz --share 0.5 --workers 8      # the network drives, the script says what it would do (DAgger)
    python -m tools.compare.copying fit --runs RUNS/0 RUNS/1_driven --out copy_1.npz --seed 0                                      # needs torch, no simulation
    python -m tools.compare.run --task "sleeve on" --step 0.005 --methods "way;copy=copy_1.npz|slow=0.03" --people 446000-446099 --out rows.csv

Started again with the same --out, 'drive' goes on where it stopped. In half of the script's own runs its moves are shaken, so that it shows how to come back.
"""
import argparse
import json
import os
import time
from pathlib import Path

os.environ.setdefault('OMP_NUM_THREADS', '1')

import numpy as np                                                                                       # noqa: E402

SLOW, SHAKEN, TOGETHER, RESTS = 0.03, 0.2, 12, 30                      # RESTS: a run ends when the sleeve has been up for 3 s; if it slips before, the hand goes on, as in the common command


def asked(u, person, wrong=None):
    """The script, asked only where its hand would go from here (m)."""
    from tools.compare.by_way import ByWay

    class Asked(ByWay):
        def _move(self, err, d):
            self.err = np.array(err, float)
            return np.zeros(self.env.action_robot_len, np.float32)
    t = Asked(u, person)
    if wrong is not None:
        t.wrong = wrong
    return t


def drive_one(env, way, robot, person, again, a):
    """One run: what the network would see at every moment and what the script would do there."""
    from tools.compare import rl
    from tools.compare.sizes import once_more
    from tools.dressing_path import ring
    if again:
        once_more(env, person)
    u, rng, w = env.unwrapped, np.random.default_rng([444, person, again]), a['net']
    hand = rl.Hand(u, person, way)
    if again:                                                           # the same start, another measuring error
        e = rng.normal(size=3)
        hand.t.wrong = np.linalg.norm(hand.t.wrong) * e / np.linalg.norm(e)
    script = asked(u, person, hand.t.wrong)
    hand.t.slow, u.told_wrong = SLOW, hand.t.wrong
    senses, S, A, peak, up, over = rl.Senses(u, robot, hand.t.wrong, rl.real()), [], [], 0.0, 0, False
    shaken = SHAKEN * ((person + again) % 2) if w is None else 0.0
    while not over:
        with ring.as_told(u):
            seen = senses.see()
            if not np.isfinite(seen).all():
                raise FloatingPointError('nonfinite step')
            up = up + 1 if senses.ring >= rl.UP else 0
            if up:                                                      # stands still, like every method; nothing to learn from that
                joints = np.zeros(u.action_robot_len, np.float32)
            else:
                script.action()
                does = np.clip(script.err / rl.FAR, -1, 1)
                S.append(seen)
                A.append(does)
                act = does if w is None or rng.random() < a['share'] else np.clip(rl.layers(w, seen), -1, 1)
                senses.act = np.clip(act + shaken * rng.standard_normal(3), -1, 1)
                joints = hand.joints(senses.act)
        _, _, term, trunc, info = env.step(joints)
        senses.force, over = float(info['cloth_force_on_human_newtons']), term or trunc or up >= RESTS
        peak = max(peak, info['largest_forces_newtons'][0])
    return dict(person=person, again=again, robot=robot, up=round(float(ring.ring_up(u)[0]), 3), peak=round(float(peak), 2), steps=len(S)), np.array(S, np.float32), np.array(A, np.float32)


def drive_some(job):
    """The runs of one robot with one kind of arm; with real sizes of one body."""
    from assistive_mujoco.envs.dressing import DressingEnv
    from tools.compare import sizes
    from tools.compare.sleeve import start
    from tools.tuned_script import run as script
    robot, cond, people, a = job
    sizes.finer(a['step'])
    DressingEnv.EVERY_PHYSICS_STEP = True
    if a['sizes'] == 'real':
        DressingEnv.ik_max_restarts = 30                                # as in the training of PPO
    a, out = dict(a, net=dict(np.load(a['net'])) if a['net'] else None), []
    for p in people:
        for k in range(a['again']):
            row = dict(person=p, again=k, robot=robot, up=0.0, peak=99.0, steps=0)
            try:
                if not k:
                    env, way, _ = start(robot, cond, p)
                out.append((*drive_one(env, way, robot, p, k, a), ''))
            except Exception as err:                                                                     # noqa: BLE001
                out.append((row, None, None, '%s: %s' % (type(err).__name__, str(err)[:90])))
                script._ENVS.clear()
                break                                                   # no start for this person: no second run either
    return out


def drive(a):
    import multiprocessing as mp

    import mujoco

    from tools.compare import sizes
    from tools.compare.run import LOCKED
    from tools.dressing_path.run import ROBOTS, SIX
    assert mujoco.__version__ == '4.2.0' and os.environ.get('ASSISTIVE_FRICTION') == 'true'
    lo, hi = map(int, a.people.split('-'))
    assert not any(lo <= x[-1] and hi >= x[0] for x in LOCKED), 'these people are locked for the final test'
    sizes.choose('sleeve on', a.sizes)
    out, t0 = Path(a.out), time.time()
    out.mkdir(parents=True, exist_ok=True)
    if (out / 'rows.jsonl').exists():                                   # a line that was cut off when it stopped is not a row
        with open(out / 'rows.jsonl', 'rb+') as f:
            f.truncate(f.read().rfind(b'\n') + 1)
    rows = [json.loads(x) for x in open(out / 'rows.jsonl')] if (out / 'rows.jsonl').exists() else []
    have, G = {r['person'] for r in rows}, {}
    for p in range(lo, hi + 1):
        if p not in have:
            G.setdefault((ROBOTS[p % 5], SIX[p // 5 % 6], p if a.sizes == 'real' else 0), []).append(p)
    said = dict(step=a.step, sizes=a.sizes, again=a.again, net=a.net, share=a.share)
    J = [(r, c, P[i:i + TOGETHER], said) for (r, c, _), P in G.items() for i in range(0, len(P), TOGETHER)]
    with mp.get_context('spawn').Pool(a.workers, maxtasksperchild=8 if a.sizes == 'real' else 4) as pool:
        for n, some in enumerate(pool.imap_unordered(drive_some, J)):
            keep = [x for x in some if x[1] is not None and len(x[1])]
            name = '%d.npz' % some[0][0]['person']
            if keep:                                                    # first the moments, then the rows that say they are there
                np.savez(out / name, S=np.concatenate([x[1] for x in keep]), A=np.concatenate([x[2] for x in keep]), n=[len(x[1]) for x in keep], person=[x[0]['person'] for x in keep],
                         good=[x[0]['up'] >= 0.6 and x[0]['peak'] <= 10 for x in keep])
            new = [dict(x[0], error=x[3], file=name if keep else '') for x in some]
            rows += new
            with open(out / 'rows.jsonl', 'a') as f:
                f.writelines(json.dumps(r) + '\n' for r in new)
            if n % 10 == 9 or n == len(J) - 1:
                good = sum(r['up'] >= 0.6 and r['peak'] <= 10 for r in rows)
                print('%s %d runs, good %.0f %%, over 10 N %d, no start %d, %d moments, %.0f min' % (time.strftime('%H:%M'), len(rows), 100 * good / len(rows), sum(10 < r['peak'] < 99 for r in rows), sum(bool(r['error']) for r in rows), sum(r['steps'] for r in rows), (time.time() - t0) / 60), flush=True)


def runs_of(folder, only_good, clearer=None):
    """``clearer``: what changes the orders of every single run before they are learned (copying_off.py)."""
    S, A, P = [], [], []
    files = {r['file'] for r in map(json.loads, open(Path(folder) / 'rows.jsonl')) if r['file']}
    for f in sorted(files):
        d = np.load(Path(folder) / f)
        keep = np.repeat(d['good'] if only_good else np.ones(len(d['n']), bool), d['n'])
        S.append(d['S'][keep])
        ends = np.cumsum(d['n'])[:-1]
        A.append((np.concatenate([clearer(*x) for x in zip(np.split(d['S'], ends), np.split(d['A'], ends))]) if clearer else d['A'])[keep])
        P.append(np.repeat(d['person'], d['n'])[keep])
    return np.concatenate(S), np.concatenate(A), np.concatenate(P)


def fit(a):
    """Three layers as in PPO. Of the runs the script drove only the good ones count, of those the network drove all: there the script says how to come back. With --good only the good ones of both."""
    import torch
    torch.manual_seed(a.seed)
    torch.set_num_threads(a.threads)
    from tools.compare import copying_off
    parts = [runs_of(f, a.good or not f.rstrip('/').endswith('driven'), copying_off.clearer if a.fingers else None) for f in a.runs]
    S, A, P = (np.concatenate(x) for x in zip(*parts))
    held = P // 30 % 20 == 7                                            # 30 people in 600 only tell how well it copies: every robot with every kind of arm once
    mean, std = S[~held].mean(0, dtype=float), S[~held].std(0, dtype=float) + 1e-4
    print('the script wants to go further than the hand may in %.1f %% of the moments' % (100 * (np.abs(A[:, :3]) >= 1).any(axis=1).mean()), flush=True)
    dev = 'cuda' if torch.cuda.is_available() else 'cpu'
    X, Y = torch.as_tensor(np.clip((S - mean) / std, -10, 10), dtype=torch.float32, device=dev), torch.as_tensor(A, device=dev)
    held = torch.as_tensor(held, device=dev)
    X, Y, x, y = X[~held], Y[~held], X[held], Y[held]
    net = torch.nn.Sequential(torch.nn.Linear(X.shape[1], a.width), torch.nn.Tanh(), torch.nn.Linear(a.width, a.width), torch.nn.Tanh(), torch.nn.Linear(a.width, Y.shape[1])).to(dev)
    opt, loss = torch.optim.AdamW(net.parameters(), lr=1e-3, weight_decay=1e-4), torch.nn.HuberLoss(delta=0.2)
    steps = a.epochs * (len(X) // 1024 + 1)
    sched = torch.optim.lr_scheduler.OneCycleLR(opt, 1e-3, total_steps=steps, pct_start=0.05)
    for k in range(a.epochs):
        for i in torch.randperm(len(X), device=dev).split(1024):
            opt.zero_grad(set_to_none=True)
            loss(net(X[i]), Y[i]).backward()
            opt.step()
            if sched.last_epoch < steps - 1:
                sched.step()
        if k % 10 == 9 or k == a.epochs - 1:
            with torch.no_grad():
                far = lambda p, q: 6 * float((p.clip(-1, 1) - q)[:, :3].norm(dim=1).mean())              # noqa: E731
                print('epoch %d: %d moments, off by %.2f cm of the hand, people held out %.2f cm' % (k + 1, len(X), far(net(X[:200000]), Y[:200000]), far(net(x), y)), flush=True)
    if a.fingers:
        with torch.no_grad():
            for name, (did, of, else_) in copying_off.changes(S[held.cpu().numpy()], A[held.cpu().numpy()], net(x).cpu().numpy()).items():
                print('people held out: it %s the fingers in %d of %d of the script\'s places, and in %.2f %% of the other moments' % (name, did, of, 100 * else_), flush=True)
    v = {n: p.detach().cpu().numpy() for n, p in zip(('w0', 'b0', 'w1', 'b1', 'w2', 'b2'), net.parameters())}
    np.savez(a.out + '.part.npz', **v, mean=mean, std=std)
    os.replace(a.out + '.part.npz', a.out)                              # a network that is there is whole


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = p.add_subparsers(dest='what', required=True)
    d = s.add_parser('drive')
    d.add_argument('--out', required=True)
    d.add_argument('--people', required=True)
    d.add_argument('--net', default='', help='this network drives; without it the script')
    d.add_argument('--share', type=float, default=0.0, help='share of the moments in which the script drives all the same')
    d.add_argument('--sizes', default='usual', choices=('usual', 'real'))
    d.add_argument('--again', type=int, default=1, help='runs of each person, with another measuring error each time; real sizes: their scene takes long to build')
    d.add_argument('--step', default='0.005')
    d.add_argument('--workers', type=int, default=8)
    f = s.add_parser('fit')
    f.add_argument('--runs', nargs='+', required=True, help="folders of 'drive'; a name that ends with 'driven': the network drove")
    f.add_argument('--good', action='store_true', help='of the runs the network drove, too, only the good ones count')
    f.add_argument('--fingers', action='store_true', help='sleeve off: closing and opening are learned by the place of the hand (copying_off.py: clearer)')
    f.add_argument('--out', required=True)
    f.add_argument('--seed', type=int, default=0)
    f.add_argument('--width', type=int, default=256)
    f.add_argument('--epochs', type=int, default=60)
    f.add_argument('--threads', type=int, default=4)
    a = p.parse_args()
    {'drive': drive, 'fit': fit}[a.what](a)


if __name__ == '__main__':
    main()
