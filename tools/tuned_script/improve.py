"""Trial and error on top of the network that learned the sleeve script (card 365).

    python -m tools.tuned_script.improve train --base s0/best.pt --out DIR --workers 12 --hours 8
    python -m tools.tuned_script.improve test --base s0/best.pt --fix DIR/best.pt --name rl --people 440000-440299 --out rows.csv --workers 12
    python -m tools.tuned_script.improve same --base s0/best.pt --people 441000-441029 --workers 12      # a correction of zero is the old network

The taught network (policy.py) stays as it is. A small second network adds a correction of at most 0.2 of the full step to each of its
actions, zero at the start, and learns it with PPO. Both see the same; only the critic, used in training alone, sees more (the true place
of the arm, the forces apart, how far up the sleeve is). In training a run ends when it goes over 10 N.
"""
import argparse
import csv
import json
import multiprocessing as mp
import os
import shutil
import time
from pathlib import Path

os.environ.setdefault('OMP_NUM_THREADS', '1')

import numpy as np                                                                                       # noqa: E402

from tools import distill_dagger as dd                                                                   # noqa: E402
from tools.tuned_script.policy import Eyes, by_scene, ok                                                 # noqa: E402
from tools.tuned_script.run import FIELDS, FORCE, ROBOTS, SIX, UP, WRONG, env_of, good, summarize       # noqa: E402

TRAIN, DEV, N_DEV = 450000, 441000, 150
MOST, NOISE = 0.2, 0.04                                                 # of the full step: the largest correction, the spread of the tries
GAMMA, LAMBDA, CLIP, LR, EPOCHS, BATCH = 0.995, 0.97, 0.15, 1e-4, 4, 1024
EXTRA = 7
_W = {}


def nets(n_in, n_act):
    from torch import nn

    def one(n, out):
        return nn.Sequential(nn.Linear(n, 256), nn.Tanh(), nn.Linear(256, 256), nn.Tanh(), nn.Linear(256, out))
    actor, critic = one(n_in, n_act), one(n_in + EXTRA, 1)
    nn.init.zeros_(actor[-1].weight)
    nn.init.zeros_(actor[-1].bias)
    return actor, critic


def actor_of(path, n_in, n_act):
    import torch
    if _W.get('path') != path:
        net = nets(n_in, n_act)[0]
        net.load_state_dict(torch.load(path, map_location='cpu', weights_only=True)['actor'])
        _W.update(path=path, net=net.eval())
    return _W['net']


def rollout(job):
    """One run. ``fix``: weights of the correction, None: without it. ``learn``: with tries, ends over 10 N, gives back what PPO needs."""
    import torch

    from tools.dressing_path.ring import ring_up
    robot, cond, person, learn = job['pair'], job['cond'], job['person'], job.get('learn', False)
    out = dict(pair=robot, cond=cond, person=person, up=0.0, peak=99.0, steps=0, error='')
    most, peak, steps, K = np.zeros(2), 0.0, 0, dict(x=[], e=[], c=[], m=[], r=[])
    try:
        env, base, rng = env_of(robot, cond), dd._policy(job['base']), np.random.default_rng([365, person])
        env.reset(seed=person)
        u, n = env.unwrapped, base.dims[robot][1]
        e = np.random.default_rng([341, person]).normal(size=3)
        wrong = WRONG * e / np.linalg.norm(e)
        eyes, up, forces, force = Eyes(u, wrong), 0.0, np.zeros(2), 0.0
        obs, ended = eyes.see(0.0), False
        fix = actor_of(job['fix'], base.obs_max + len(base.pairs) + base.act_max, base.act_max) if job.get('fix') else None
        while not ended:
            act = base.act(robot, obs)
            if fix is not None:
                x = np.concatenate([base.encode(robot, obs)[0], act, np.zeros(base.act_max - n, np.float32)])
                with torch.no_grad():
                    mean = MOST * np.tanh(fix(torch.as_tensor(x[None]))[0].numpy())
                c = mean + rng.normal(0, NOISE, mean.shape).astype(np.float32) if learn else mean
                if learn:
                    K['x'].append(x)
                    K['e'].append(np.r_[wrong / WRONG, forces / 10, peak / 10, up])
                    K['c'].append(c)
                    K['m'].append(mean)
                act = np.clip(act + c[:n], -1, 1).astype(np.float32)
            _, _, term, trunc, info = env.step(act)
            eyes.act = act
            force = float(info['total_force_on_human_newtons'])
            forces = np.array([info['cloth_force_on_human_newtons'], u.robot_force_newtons])
            peak, steps, most = max(peak, force), steps + 1, np.maximum(most, forces)
            obs = eyes.see(force)
            if not np.isfinite(obs).all():
                raise FloatingPointError('nonfinite step')
            ended = bool(term or trunc)
            if learn:
                now = float(ring_up(u)[0])
                r = 0.5 * (min(now, UP + 0.05) - min(up, UP + 0.05)) - 0.002 * max(0.0, min(force, FORCE) - 4)
                up = now
                if force > FORCE:
                    r, ended = r - 1, True
                elif ended:
                    r += good(now, peak)
                K['r'].append(r)
        out.update(up=round(ring_up(u)[0], 3), peak=round(peak, 2), steps=steps)
        if learn:
            out.update({k: np.array(v, np.float32) for k, v in K.items()}, n=n)
    except Exception as x:                                                                               # noqa: BLE001
        out['error'] = '%s: %s' % (type(x).__name__, str(x)[:90])
        from tools.tuned_script import run
        run._ENVS.pop((robot, cond), None)
    return dict(out, cloth_n=most[0].round(2), robot_n=most[1].round(2))


def several(jobs):
    return [rollout(j) for j in jobs]


def scenes(first, n, **kw):
    """``n`` people, each once, robots and conditions in turn."""
    return [dict(pair=ROBOTS[p % 5], cond=SIX[p % 6], person=p, **kw) for p in range(first, first + n)]


def tell(rows):
    ran = [r for r in rows if not r['error']]
    return dict(good=sum(map(ok, rows)), n=len(rows), errors=len(rows) - len(ran), not_up=sum(r['up'] < UP and r['peak'] <= FORCE for r in ran), over=sum(r['peak'] > FORCE for r in ran),
                cloth_over=sum(float(r['cloth_n']) > FORCE for r in ran), robot_over=sum(float(r['robot_n']) > FORCE for r in ran), by_robot={b: sum(ok(r) for r in rows if r['pair'] == b) for b in ROBOTS})


def learn(actor, critic, opt, rows):
    """One PPO update on complete runs."""
    import torch
    T = lambda x: torch.as_tensor(np.asarray(x, np.float32))                                             # noqa: E731
    X, E, C, M, A, G, N = [], [], [], [], [], [], []
    for r in rows:
        x, e = T(r['x']), T(r['e'])
        with torch.no_grad():
            v = critic(torch.cat([x, e], 1))[:, 0].numpy()
        adv, last = np.zeros(len(v), np.float32), 0.0
        for t in range(len(v) - 1, -1, -1):                             # nothing follows the last step: runs are complete
            last = r['r'][t] + GAMMA * (v[t + 1] if t + 1 < len(v) else 0.0) - v[t] + GAMMA * LAMBDA * last
            adv[t] = last
        w = np.zeros((len(v), r['c'].shape[1]), np.float32)
        w[:, :r['n']] = 1                                               # the joints this robot has
        for a, b in zip((X, E, C, M, A, G, N), (x, e, T(r['c']), T(r['m']), T(adv), T(adv + v), T(w))):
            a.append(b)
    X, E, C, M, A, G, N = (torch.cat(k) for k in (X, E, C, M, A, G, N))
    A = (A - A.mean()) / (A.std() + 1e-6)
    logp = lambda m: (-0.5 * ((C - m) / NOISE) ** 2 * N).sum(1)                                          # noqa: E731
    old, kl, vl = logp(M), 0.0, 0.0
    for k in range(EPOCHS):
        for i in torch.randperm(len(X)).split(BATCH):
            m = MOST * torch.tanh(actor(X[i]))
            ratio = torch.exp((-0.5 * ((C[i] - m) / NOISE) ** 2 * N[i]).sum(1) - old[i])
            pi = -torch.min(ratio * A[i], ratio.clamp(1 - CLIP, 1 + CLIP) * A[i]).mean()
            v = ((critic(torch.cat([X[i], E[i]], 1))[:, 0] - G[i]) ** 2).mean()
            opt.zero_grad(set_to_none=True)
            (pi + 0.5 * v).backward()
            torch.nn.utils.clip_grad_norm_([*actor.parameters(), *critic.parameters()], 0.5)
            opt.step()
            vl = float(v)
        with torch.no_grad():
            m = MOST * torch.tanh(actor(X))
            kl = float((0.5 * ((m - M) / NOISE) ** 2 * N).sum(1).mean())
        if kl > 0.03:
            break
    return dict(steps=len(X), kl=round(kl, 4), epochs=k + 1, critic=round(vl, 4), correction=round(float((m.abs() * N).sum() / N.sum()), 4))


def train(a):
    import torch
    torch.manual_seed(a.seed)
    out, t0 = Path(a.out), time.time()
    out.mkdir(parents=True)
    base = torch.load(a.base, map_location='cpu', weights_only=False)
    n_obs, n_act = max(d[0] for d in base['dims'].values()), max(d[1] for d in base['dims'].values())
    torch.set_num_threads(8)
    actor, critic = nets(n_obs + len(base['pairs']) + n_act, n_act)
    opt = torch.optim.Adam([dict(params=actor.parameters(), lr=LR), dict(params=critic.parameters(), lr=3 * LR)])
    checks, best, start = [], -1, None

    def log(*m):
        print(time.strftime('%H:%M:%S'), *m, flush=True)
    with mp.get_context('spawn').Pool(a.workers, maxtasksperchild=12) as pool:
        def go(jobs):
            return [r for some in pool.imap_unordered(several, by_scene(jobs, 4)) for r in some]
        for k in range(10 ** 6):
            hours = (time.time() - t0) / 3600
            ck = str(out / ('w%05d.pt' % k))
            torch.save(dict(actor=actor.state_dict(), critic=critic.state_dict(), round=k), ck)
            if k:
                (out / ('w%05d.pt' % (k - 1))).unlink()
            if k % a.every == 0:
                d = tell(go(scenes(DEV, N_DEV, base=a.base, fix=ck)))
                start = d['good'] if start is None else start
                checks.append(dict(d, round=k, runs=k * a.runs, hours=round(hours, 2)))
                (out / 'checks.json').write_text(json.dumps(dict(args=vars(a), checks=checks), indent=1))
                log('CHECK round %d: good %.0f %% (%d of %d)' % (k, 100 * d['good'] / d['n'], d['good'], d['n']), d)
                if d['good'] > best:
                    best = d['good']
                    shutil.copy(ck, out / 'best.pt')
                if hours > a.patience and best < start + 0.03 * N_DEV:
                    log('stopped by the card\'s rule: after %.1f hours not 3 points above the start' % hours)
                    break
            if hours > a.hours:
                log('time is up')
                break
            rows = go(scenes(TRAIN + 100000 * a.seed + k * a.runs, a.runs, base=a.base, fix=ck, learn=True))
            d, ran = tell(rows), [r for r in rows if 'x' in r and len(r['x'])]
            log('round %d: with tries good %d of %d, over %d (cloth %d, robot %d), not up %d, errors %d; return %.2f;' % (k, d['good'], d['n'], d['over'], d['cloth_over'], d['robot_over'], d['not_up'], d['errors'],
                                                                                                                         np.mean([r['r'].sum() for r in ran])), learn(actor, critic, opt, ran))
    log('done, practice people %.0f %% to %.0f %%' % (100 * start / N_DEV, 100 * best / N_DEV))


def test(a):
    lo, hi = map(int, a.people.split('-'))
    new = not os.path.exists(a.out)
    with open(a.out, 'a', newline='') as f, mp.get_context('spawn').Pool(a.workers, maxtasksperchild=6) as pool:
        w = csv.writer(f)
        if new:
            w.writerow(FIELDS)
        for some in pool.imap_unordered(several, by_scene(scenes(lo, hi - lo + 1, base=a.base, fix=a.fix))):
            for r in some:
                w.writerow((r['pair'], r['cond'], a.name, r['person'], r['up'], r['peak'], r['steps'], r['error'], r['cloth_n'], r['robot_n']))
            f.flush()
    summarize(a.out)


def same(a):
    """A correction of zero gives the old network's runs, number for number."""
    import tempfile

    import torch
    from tools.tuned_script import policy
    base = torch.load(a.base, map_location='cpu', weights_only=False)
    n_obs, n_act = max(d[0] for d in base['dims'].values()), max(d[1] for d in base['dims'].values())
    lo, hi = map(int, a.people.split('-'))
    with tempfile.TemporaryDirectory() as t, mp.get_context('spawn').Pool(a.workers) as pool:
        torch.save(dict(actor=nets(n_obs + len(base['pairs']) + n_act, n_act)[0].state_dict()), t + '/zero.pt')
        J = scenes(lo, hi - lo + 1, base=a.base, fix=t + '/zero.pt')
        new = {r['person']: r for r in pool.imap_unordered(rollout, J)}
        old = {r['person']: r for r in pool.imap_unordered(policy.rollout, [dict(j, policy=a.base, teach=False, beta=0.0) for j in J])}
    bad = [p for p in old if any(new[p][k] != old[p][k] for k in ('up', 'peak', 'steps', 'error'))]
    print('%d people, %d differ' % (len(old), len(bad)), [(p, new[p], old[p]) for p in bad[:3]])
    raise SystemExit(bool(bad))


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('what', choices=('train', 'test', 'same'))
    p.add_argument('--base', required=True)
    p.add_argument('--out')
    p.add_argument('--fix')
    p.add_argument('--name', default='rl')
    p.add_argument('--people')
    p.add_argument('--runs', type=int, default=240)
    p.add_argument('--every', type=int, default=10)
    p.add_argument('--hours', type=float, default=8)
    p.add_argument('--patience', type=float, default=2)
    p.add_argument('--seed', type=int, default=0)
    p.add_argument('--workers', type=int, default=8)
    a = p.parse_args()
    dict(train=train, test=test, same=same)[a.what](a)


if __name__ == '__main__':
    main()
