"""A network copies the scripts of the two-robot tasks (bib, blanket, towel) and is corrected by them (card 401).

    ASSISTIVE_BODY=real python tools/friction/friction.py cone=1,impratio=100 tools.compare.two_hands --out DIR --workers 8 --fit ~/research/envs/card215-cuda/bin/python
    ASSISTIVE_BODY=real python tools/friction/friction.py cone=1,impratio=100 tools.compare.run --task blanket --methods "script;net=DIR/best.npz" --people 446000-446099 --out rows.csv

Each step the network gives 7 numbers: for each hand its speed along the bed and how far it shall go sideways and up, then whether to let go. What it senses is what the script senses: the person
2 cm from where the person is, the cloth's edge as a camera sees it, the pull on each hand, the time. What happens after letting go is the same for every method. Round 0 is plain copying; in every
later round the network drives, the script says what it would have ordered, and the network learns from that too (DAgger). One network for the five tasks here (three places for the towel), each with
its own scale of what it sees; ``--tasks`` with one name gives a network of its own. The rollouts need no torch: only ``--fit``'s python does.

For the paper (E9): plain copying of today's scripts on the scene of the final test, only good runs, no corrections, people of its own for every training:

    ASSISTIVE_FRICTION=true python -m tools.compare.two_hands --out DIR --tasks "towel chest;towel middle;towel lower legs" --script "script, repaired" --scene final --sizes usual --good --first 300 --rounds 0 --dev 0
        --people 640000 --seed 0 --fit ~/research/envs/card215-cuda/bin/python
    ASSISTIVE_FRICTION=true python -m tools.compare.run --task towel --scene final --methods "script, repaired;net=DIR/net_0.npz" --people 446000-446099 --out rows.csv

The network keeps the name of the script it copied: its cloth, its senses and what happens after letting go are that script's in use too.
"""
import argparse
import importlib
import json
import multiprocessing as mp
import os
import shutil
import subprocess
import time
from pathlib import Path

os.environ.setdefault('OMP_NUM_THREADS', '1')

import numpy as np                                                                                       # noqa: E402

PAIRS = ('bib', 'blanket', 'towel chest', 'towel middle', 'towel lower legs')
TRAIN, DEV, LONGEST = 460000, 441000, 420
AGO = (2, 4, 8, 16, 32)
_W = {}


class Eyes:
    """What the robots sense, all from the place on the person they work towards (as they were told it)."""

    def __init__(self, task):
        self.t, self.last, self.act, self.n = task, None, np.r_[np.zeros(6), -1.0], 0
        self.body, self.zero, self.cloth = (self._sitting if hasattr(task, 'view') else self._lying)()

    def _lying(self):
        t, a = self.t, self.t.area
        end = getattr(a, 'top_end', a.head_y)
        lines = np.linspace(end - 1.5, end + 0.1, 12)                    # the body's outline and height from the feet to the neck
        out = []
        for lo, hi in zip(lines[:-1], lines[1:]):
            k = (a.y >= lo) & (a.y < hi)
            on = a.body[:, k]
            x = a.x[on.any(axis=1)]
            out += [a.top[:, k][on].max() - 0.76, x[0] - a.middle, x[-1] - a.middle] if len(x) else [0.0, 0.0, 0.0]
        zero = np.array([a.middle, end, 0.76]) + t.off
        out += [a.chin.min() - end, a.head_y - end, getattr(a, 'low', end - 1.5) - end, t.way.length, t.way.width, *(zero - [-0.15, 0, 0.76])]
        front = np.linspace(0, t.nx - 1, 7).round().astype(int) * t.ny + t.ny - 1
        return np.array(out), zero, lambda: np.r_[(t.sim.data.flexvert_xpos[front] + t.eye - zero).ravel(), t.gap()]

    def _sitting(self):
        from tools.bib_place.scene import Seen
        t = self.t
        v = Seen(t.view, t.off)
        w = t.way
        z = max(v.neck[2] + w.high, max(v.top(x) for x in v.neck[0] + np.array([-1, 1]) * w.tabs) + 0.03)
        back, front = t.view.room(z - t.off[2])
        out = [*(np.array(v.head_x) - v.neck[0]), *(v.shoulders - v.neck[2]), *[v.top(v.neck[0] + x) - v.neck[2] for x in (-0.36, -0.27, -0.18, -0.09, 0.09, 0.18, 0.27, 0.36)],
               back + t.off[1] - v.neck[1], front + t.off[1] - v.neck[1], v.neck[0], v.neck[1], v.neck[2] - 1.0]
        return np.array(out), v.neck.copy(), lambda: np.r_[(t.tab_tips() - v.neck).ravel(), t.collar(), float(t.caught)]

    def see(self):
        t = self.t
        if t.forces is None:
            t._feel()
        rod = getattr(t, 'rod', 0.0)
        now = np.concatenate([(np.array([b.tip() for b in t.bases]) + rod - self.zero).ravel(), self.cloth()])
        move = 10 * (now - self.last) if self.last is not None else np.zeros_like(now)
        self.last, self.n = now, self.n + 1
        pull = [t.forces.grip([t.grips[i]]) for i in range(2)]
        return np.concatenate([now, move, np.minimum(pull, 30.0) / 10, self.act, [self.n / 300, min(self.n, 10) / 10], self.body]).astype(np.float32)


class Net:
    """The trained network, without torch."""
    _seen = {}

    def __init__(self, path):
        if path not in self._seen:
            self._seen.clear()
            c = {k: v.astype(np.float32) if v.dtype == np.float16 else v for k, v in np.load(path, allow_pickle=False).items()}      # kept small on disk
            self._seen[path] = c, json.loads(str(c['about']))
        self.w, self.about = self._seen[path]
        self.pairs, self.n_obs = self.about['pairs'], self.about['n_obs']

    def scaled(self, pair, obs):
        x = np.zeros(self.n_obs, np.float32)
        mean = self.w['mean:' + pair]
        x[:len(mean)] = np.clip((obs - mean) / self.w['std:' + pair], -8, 8)
        return x

    def tower(self, name, x):
        w, silu = self.w, lambda x: x / (1 + np.exp(-np.clip(x, -60, 60)))

        def norm(k, x):
            return (x - x.mean()) / np.sqrt(x.var() + 1e-5) * w[k + '.weight'] + w[k + '.bias']
        x = silu(w[name + '.0.weight'] @ x + w[name + '.0.bias'])
        k = 2
        while name + '.%d.f.0.weight' % k in w:
            b = name + '.%d.f' % k
            x = x + w[b + '.3.weight'] @ silu(w[b + '.1.weight'] @ norm(b + '.0', x) + w[b + '.1.bias']) + w[b + '.3.bias']
            k += 1
        return w[name + '.%d.weight' % (k + 1)] @ norm(name + '.%d' % k, x) + w[name + '.%d.bias' % (k + 1)]

    def act(self, pair, seen):
        n, which = len(seen) - 1, np.eye(len(self.pairs), dtype=np.float32)[self.pairs.index(pair)]
        here = np.concatenate([seen[-1], which])
        if self.about['memory']:
            here = np.concatenate([here, np.tanh(self.tower('past', np.concatenate([here, seen[0], *[seen[max(0, n - k)] for k in AGO]])))])
        return np.clip(self.tower('eye', here)[:7], -1, 1)


def as_done(act):
    """The order as it is carried out: letting go is yes or no. The script says -1 or 1 only, so a network that said -0.97 saw a number in its next moment that it had never met, blown up to the limit of the scale: a bib network lost 29 of 30
    good runs to that."""
    return np.r_[act[:6], 1.0 if act[6] > 0 else -1.0]


class Pilot:
    """A trained network as a method for ``run(pilot=...)``."""

    def __init__(self, path, pair):
        self.net, self.pair, self.eyes, self.seen = Net(path), pair, None, []

    def __call__(self, task, order):
        self.eyes = self.eyes or Eyes(task)
        self.seen.append(self.net.scaled(self.pair, self.eyes.see()))
        if len(self.seen) > LONGEST:
            return None
        self.eyes.act = as_done(self.net.act(self.pair, self.seen))
        return self.eyes.act


def parts(pair):
    from tools.compare.others import TASKS
    task, _, cond = pair.partition(' ')
    t = TASKS[task]
    run = importlib.import_module(t['module'])
    return task, cond, t, run


def rollout(job):
    """One run. Who drives: the script (``net`` None; with some noise), or the network, with the script now and then (``beta``). The script always says what it would order."""
    pair, person, net = job['pair'], job['person'], job.get('net')
    task, cond, t, run = parts(pair)
    K, state, rng = dict(X=[], Y=[]), {}, np.random.default_rng([401, person])
    noise, drift = job.get('noise', 0.0), np.zeros(6)

    def pilot(scene, order):
        s = state
        if not s:
            s.update(eyes=Eyes(scene), net=Net(net) if net else None, seen=[], held=0)
        obs = s['eyes'].see()
        K['X'].append(obs)
        K['Y'].append(order.astype(np.float32))
        act = order.copy()
        if s['net']:
            s['seen'].append(s['net'].scaled(pair, obs))
            if len(s['seen']) > LONGEST:
                return None
            if rng.random() >= job.get('beta', 0.0):
                act = s['net'].act(pair, s['seen'])
        else:
            s['held'] += order[6] > 0
            act[6] = 1.0 if s['held'] > job.get('hold', 0) else -1.0     # the script holds on for a moment, so that there is enough to learn when to let go
            drift[:] = 0.9 * drift + noise * rng.normal(size=6)
            act[:6] = np.clip(act[:6] + drift, -1, 1)
        s['eyes'].act = as_done(np.clip(act, -1, 1))
        return s['eyes'].act
    row = run.episode(*job_of(task, cond, t, person, job.get('script', 'script')), pilot=pilot)
    ok = False
    try:
        ok = bool(run.good({**dict.fromkeys(run.FIELDS, ''), **row}, force=10.0))
    except (ValueError, KeyError, TypeError):
        pass
    return dict(pair=pair, person=person, good=ok, error=row.get('error', ''), share=row.get(t['share'], 0) or 0, peak=row.get(t['force'], 0) or 0, steps=len(K['X']),
                **({k: np.array(v, np.float32) for k, v in K.items()} if job.get('teach') else {}))


def job_of(task, cond, t, person, script='script'):
    """What the task's episode() wants: the script with the scene and the body of this person, as others.episode has it."""
    from tools.compare.others import scene_text, split
    from tools.compare.sizes import text
    way = split(task, script, cond)[2] + scene_text(task, cond) + text(task, person) + os.environ.get('ASSISTIVE_MORE', '')
    return ((person, cond, way) if task == 'towel' else (person, way),)


def fit_main(a):
    """In the python with torch: reads the runs, trains, writes the network."""
    import torch
    from torch import nn
    F, dev = torch.nn.functional, 'cuda' if torch.cuda.is_available() else 'cpu'
    torch.manual_seed(a.seed)
    files = sorted(Path(a.out).glob('runs_*.npz'))
    pairs, X, Y, which, first, weight, n = a.tasks.split(';'), {}, {}, [], [], [], 0
    got = {p: ([], [], []) for p in pairs}
    for f in files:
        z = dict(np.load(f))                                            # once: every z[...] of the open file is a new copy of all runs, and a run's part of it keeps it alive (20 GB with 900 runs)
        for i, p in enumerate(z['pair']):
            lo, hi = z['at'][i], z['at'][i + 1]
            got[str(p)][0].append(z['X_' + str(p)][z['in'][i]:z['in'][i] + hi - lo])
            got[str(p)][1].append(z['Y'][lo:hi])
    n_obs = max(v[0][0].shape[1] for v in got.values())
    norm, rows, orders, k = {}, [], [], 0
    base = json.loads(Path(a.out, 'norm.json').read_text()) if Path(a.out, 'norm.json').exists() else None
    for i, p in enumerate(pairs):
        x = np.concatenate(got[p][0])
        mean, std = (np.array(base[p][0], np.float32), np.array(base[p][1], np.float32)) if base else (x.mean(0), np.maximum(x.std(0), 1e-3))
        norm[p] = mean, std
        full = np.zeros((len(x), n_obs), np.float32)
        full[:, :x.shape[1]] = np.clip((x - mean) / std, -8, 8)
        rows.append(full)
        orders.append(np.concatenate(got[p][1]))
        for r in got[p][0]:
            first.append(np.full(len(r), k))
            k += len(r)
        which.append(np.full(len(x), i))
        weight.append(np.full(len(x), 1.0 / len(x)))
    if not base:
        Path(a.out, 'norm.json').write_text(json.dumps({p: [m.tolist(), s.tolist()] for p, (m, s) in norm.items()}))
    X, Y = torch.as_tensor(np.concatenate(rows), device=dev), torch.as_tensor(np.concatenate(orders), device=dev)
    which, first = torch.as_tensor(np.concatenate(which), device=dev).long(), torch.as_tensor(np.concatenate(first), device=dev).long()
    weight = torch.as_tensor(np.concatenate(weight), device=dev).float()
    weight, n, one = weight * len(X) / len(pairs), len(X), torch.eye(len(pairs), device=dev)

    class Block(nn.Module):
        def __init__(self, w):
            super().__init__()
            self.f = nn.Sequential(nn.LayerNorm(w), nn.Linear(w, w), nn.SiLU(), nn.Linear(w, w))

        def forward(self, x):
            return x + self.f(x)

    def tower(i, w, k, o):
        return nn.Sequential(nn.Linear(i, w), nn.SiLU(), *[Block(w) for _ in range(k)], nn.LayerNorm(w), nn.Linear(w, o))
    here = n_obs + len(pairs)
    net = nn.ModuleDict(dict(eye=tower(here + (32 if a.memory else 0), a.width, 3, 7)))
    if a.memory:
        net['past'] = tower(here + n_obs * (1 + len(AGO)), a.width, 1, 32)
    net.to(dev)
    import copy
    mean, opt = copy.deepcopy(net), torch.optim.AdamW(net.parameters(), lr=1e-3, weight_decay=1e-4)
    total, done, now, seen = a.steps, 0, torch.arange(n, device=dev), []
    sched = torch.optim.lr_scheduler.LambdaLR(opt, lambda k: min(1.0, (k + 1) / 200) * (0.02 + 0.49 * (1 + np.cos(np.pi * min(1.0, k / total)))))
    each = torch.tensor([1, 1, 1, 1, 1, 1, 2.0], device=dev)              # letting go counts twice
    opening = torch.where(Y[:, 6] > 0, 5.0, 1.0)
    for done in range(total):
        i = torch.randint(n, (2048,), device=dev)
        x = torch.cat([X[i], one[which[i]]], 1)
        if a.memory:
            f = first[i]
            x = torch.cat([x, torch.tanh(net['past'](torch.cat([x, X[f], *[X[torch.maximum(f, now[i] - k)] for k in AGO]], 1)))], 1)
        loss = (F.huber_loss(net['eye'](x), Y[i], reduction='none', delta=0.2) * each * weight[i][:, None] * torch.stack([*[torch.ones_like(opening[i])] * 6, opening[i]], 1)).mean()
        opt.zero_grad(set_to_none=True)
        loss.backward()
        nn.utils.clip_grad_norm_(net.parameters(), 1.0)
        opt.step()
        sched.step()
        with torch.no_grad():
            r = min(0.999, (done + 1) / (done + 10))
            for p, q in zip(mean.parameters(), net.parameters()):
                p.lerp_(q, 1 - r)
        if done >= total - 200:
            seen.append(float(loss.detach()))
    about = dict(pairs=pairs, n_obs=n_obs, memory=bool(a.memory), moments=n, runs=sum(len(got[p][0]) for p in pairs), loss=float(np.mean(seen)), script=a.script, scene=a.scene, sizes=a.sizes, seed=a.seed)
    np.savez_compressed(a.net, about=json.dumps(about), **{k: v.cpu().numpy().astype(np.float16) for k, v in mean.state_dict().items()}, **{'mean:' + p: m for p, (m, _) in norm.items()}, **{'std:' + p: s for p, (_, s) in norm.items()})
    print('learned from %d moments on %s, copied %.5f' % (n, dev, about['loss']), flush=True)


def keep(path, rows):
    """The runs of one round in one file: moments end to end, per task what was seen, for all what the script ordered."""
    rows = [r for r in rows if r['steps'] and 'X' in r and np.isfinite(r['X']).all()]
    at, inside, count, X = [0], [], {}, {}
    for r in rows:
        inside.append(count.get(r['pair'], 0))
        count[r['pair']] = inside[-1] + len(r['X'])
        X.setdefault('X_' + r['pair'], []).append(r['X'])
        at.append(at[-1] + len(r['X']))
    np.savez(path, pair=np.array([r['pair'] for r in rows]), at=np.array(at), Y=np.concatenate([r['Y'] for r in rows]), **{'in': np.array(inside)}, **{k: np.concatenate(v) for k, v in X.items()})


def tell(rows, pairs):
    return {p: '%d of %d' % (sum(r['good'] for r in rows if r['pair'] == p), sum(r['pair'] == p for r in rows)) for p in pairs} | dict(good=sum(r['good'] for r in rows), n=len(rows), errors=sum(bool(r['error']) for r in rows))


def train(a):
    out, t0, pairs = Path(a.out), time.time(), a.tasks.split(';')
    assert not (out / 'net_0.npz').exists(), 'there is a finished network in ' + a.out
    out.mkdir(parents=True, exist_ok=True)                              # a training that was stopped before it had a network writes the same files again

    def log(*m):
        print(time.strftime('%H:%M:%S'), *m, flush=True)
    with mp.get_context('spawn').Pool(a.workers, maxtasksperchild=10) as pool:         # every person is a scene of their own and stays in memory: a worker grew by 30 MB a run
        def go(first, each, **kw):
            jobs = [dict(pair=p, person=first + k, noise=a.noise if k % 2 else 0.0, script=a.script, **kw) for k in range(each) for p in pairs]
            return list(pool.imap_unordered(rollout, jobs))
        rows, checks, best = go(a.people, a.first, teach=True, hold=4), [], -1
        log('script, every second run with noise:', tell(rows, pairs))
        keep(out / 'runs_0.npz', [r for r in rows if r['good'] or not a.good])
        script = go(DEV, a.dev, teach=False)
        log('script on the practice people (every second with noise):', tell(script, pairs))
        for k in range(a.rounds + 1):
            net = str(out / ('net_%d.npz' % k))
            subprocess.run([os.path.expanduser(a.fit), '-m', 'tools.compare.two_hands', '--what', 'fit', '--out', a.out, '--net', net, '--tasks', a.tasks, '--steps', str(a.steps), '--width', str(a.width), '--memory', str(a.memory), '--seed', str(a.seed),
                            '--script', a.script, '--scene', a.scene, '--sizes', a.sizes], check=True)
            if not a.dev:                                               # the practice people are run with tools.compare.run, beside the script
                continue
            d = tell(go(DEV, a.dev, net=net, teach=False), pairs)
            checks.append(dict(d, round=k, hours=round((time.time() - t0) / 3600, 2)))
            (out / 'checks.json').write_text(json.dumps(dict(args=vars(a), checks=checks), indent=1))
            log('CHECK round %d: good %.0f %% (%d of %d)' % (k, 100 * d['good'] / d['n'], d['good'], d['n']), d)
            if d['good'] > best:
                best = d['good']
                shutil.copy(net, out / 'best.npz')
            if k < a.rounds:
                rows = go(a.people + 5000 + a.more * k, a.more, net=net, teach=True, beta=0.5 ** (k + 1) if k < 4 else 0.0)
                log('round %d, the network drove with the script beside it:' % k, tell(rows, pairs))
                keep(out / ('runs_%d.npz' % (k + 1)), rows)
    log('done, best on the practice people %.0f %%, %.1f h' % (100 * best / max(1, a.dev * len(pairs)), (time.time() - t0) / 3600))


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--what', choices=('train', 'fit'), default='train')
    p.add_argument('--out', required=True)
    p.add_argument('--net')
    p.add_argument('--fit', default='python', help='a python with torch')
    p.add_argument('--tasks', default=';'.join(PAIRS))
    p.add_argument('--first', type=int, default=120, help="runs of the script for each task")
    p.add_argument('--more', type=int, default=24, help='runs for each task and round after that')
    p.add_argument('--rounds', type=int, default=6)
    p.add_argument('--dev', type=int, default=30, help='practice people for each task and check')
    p.add_argument('--steps', type=int, default=12000)
    p.add_argument('--width', type=int, default=512)
    p.add_argument('--memory', type=int, default=1)
    p.add_argument('--noise', type=float, default=0.08)
    p.add_argument('--workers', type=int, default=8)
    p.add_argument('--script', default='script', help="the script it copies: 'script', or 'script, repaired' (cards 415, 424)")
    p.add_argument('--scene', default='', choices=('', 'final'))
    p.add_argument('--sizes', default='usual', choices=('usual', 'real'))
    p.add_argument('--good', action='store_true', help='learns only from good runs of the script')
    p.add_argument('--people', type=int, default=TRAIN, help='the first person of the training')
    p.add_argument('--seed', type=int, default=0)
    a = p.parse_args()
    assert not (a.good and a.rounds), 'in the rounds of correction the runs that fail are the ones to learn from'
    from tools.compare import sizes
    for t in {x.partition(' ')[0] for x in a.tasks.split(';')}:
        sizes.choose(t, a.sizes)
        os.environ['ASSISTIVE_BODY'] = sizes.BODY[t] if a.scene else os.environ.get('ASSISTIVE_BODY', '')
    os.environ['ASSISTIVE_SCENE'], os.environ['ASSISTIVE_MORE'] = a.scene, ''
    (fit_main if a.what == 'fit' else train)(a)


if __name__ == '__main__':
    main()
