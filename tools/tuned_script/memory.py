"""A network with a memory that learns the sleeve script, and a classical layer below it (card 371).

    python -m tools.tuned_script.memory train --out DIR --workers 12 --threads 12
    python -m tools.tuned_script.memory test --ckpt DIR/best.pt --name memory --people 440000-440299 --out rows.csv --workers 12

What is new against policy.py (card 344):
- the network also gets the first moment and the moments 2 to 32 steps ago. They are pressed into 32 numbers, the latent space, which
  also have to say what the script remembers and what nobody tells the robot (training only)
- the network says where the robot's hand goes; the script's own rule (aside.py) then takes the robot's links aside, with the script's
  distances. So script and network have the same information
Three kinds learn from the same runs: 'both', 'layer' (no memory), 'memory' (no layer: it copies the script's whole movement).
"""
import argparse
import csv
import json
import multiprocessing as mp
import os
import shutil
import time
import types
from pathlib import Path

os.environ.setdefault('OMP_NUM_THREADS', '1')

import numpy as np                                                                                       # noqa: E402

from tools import distill_dagger as dd                                                                   # noqa: E402
from tools.dressing_path.run import ROBOTS, SIX                                                          # noqa: E402
from tools.tuned_script.policy import Eyes, by_scene, ok                                                 # noqa: E402
from tools.tuned_script.run import FIELDS, FORCE, HAND, ROOM, THREAD, WRONG, env_of, summarize, teacher_of      # noqa: E402

TRAIN, DEV = 460000, 441000
AGO, LATENT = (2, 4, 8, 16, 32), 32
KINDS = {'both': dict(memory=True, layer=True), 'layer': dict(memory=False, layer=True), 'memory': dict(memory=True, layer=False)}
HIDDEN = ('over the hand', 'late', 'time on the path', 'behind', 'wrong x', 'wrong y', 'wrong z', 'cloth N', 'robot N')
_W = {}


def tell_apart(teacher):
    """The script keeps what it wants of the hand (``plain``) and how far the hand is behind (``behind``) before the links go aside."""
    import mujoco

    from tools.dressing_path.aside import aside
    from tools.dressing_path.teacher import _damped_pos_ik

    def move(self, err, d):
        b = self.env
        mujoco.mj_jacSite(b.sim.model, d, self.jpos, self.jrot, b.ee_site)
        scale, J = b.ACTION_REPEAT * b.ACTION_SCALE * b.action_scale(), self.jpos[:, b.robot_dofadr]
        act = _damped_pos_ik(J, 2.5 * err, scale)
        self.behind, self.plain = float(np.linalg.norm(err)), np.array(act, np.float32)
        return np.asarray(aside(b, act, J, scale, self.room, self.behind, self.gain), np.float32)
    teacher._move = types.MethodType(move, teacher)
    return teacher


def links_aside(teacher, act, behind):
    """The classical layer: the network's action for the hand, with the links taken aside as the script does it."""
    import mujoco

    from tools.dressing_path.aside import aside
    from tools.dressing_path.teacher import up_the_arm
    b = teacher.env
    if up_the_arm(b.sleeve_state) >= teacher.up:                        # there the script stands still
        return act
    mujoco.mj_jacSite(b.sim.model, b.sim.data, teacher.jpos, teacher.jrot, b.ee_site)
    scale, J = b.ACTION_REPEAT * b.ACTION_SCALE * b.action_scale(), teacher.jpos[:, b.robot_dofadr]
    return np.asarray(aside(b, act, J, scale, teacher.room, max(0.0, behind), teacher.gain), np.float32)


def remembered(teacher, wrong, forces):
    """What the latent numbers have to say: the script's memory, then what nobody tells the robot."""
    u = teacher.env
    if teacher.way_in is None:
        over = 1.0 if not teacher.thread else 0.0
    else:
        over = 1.0 if not teacher.thread else float(teacher.at_in / max(teacher.far_in[-1], 1e-6))
    return np.array([over, teacher.late / 50.0, (u.iteration - teacher.late) / 200.0 if not teacher.thread else 0.0, 10 * getattr(teacher, 'behind', 0.0),
                     *(wrong / WRONG), min(forces[0], 30.0) / 10, min(forces[1], 30.0) / 10], np.float32)


class Net:
    """One network of one kind for all robots, with each robot's own scale of what it sees."""

    def __init__(self, kind, pairs, dims, norm, width=512, depth=3):
        import torch
        from torch import nn
        self.torch, self.kind, self.pairs, self.dims, self.norm, self.width, self.depth = torch, kind, list(pairs), dims, norm, width, depth
        self.n_obs, self.n_act = max(d[0] for d in dims.values()), max(d[1] for d in dims.values())
        one = self.n_obs + len(self.pairs)
        memory = KINDS[kind]['memory']

        class Block(nn.Module):
            def __init__(self, w):
                super().__init__()
                self.f = nn.Sequential(nn.LayerNorm(w), nn.Linear(w, w), nn.SiLU(), nn.Linear(w, w))

            def forward(self, x):
                return x + self.f(x)

        def tower(n, w, k, out):
            return nn.Sequential(nn.Linear(n, w), nn.SiLU(), *[Block(w) for _ in range(k)], nn.LayerNorm(w), nn.Linear(w, out))
        self.net = nn.ModuleDict(dict(eye=tower(one + (LATENT if memory else 0), width, depth, self.n_act + 1)))      # the last output: how far the hand is behind
        if memory:
            self.net.update(dict(past=tower(one + self.n_obs * (1 + len(AGO)), width, 1, LATENT), says=nn.Linear(LATENT, len(HIDDEN))))

    def scaled(self, pair, obs):
        mean, std = self.norm[pair]
        x = np.zeros((len(obs), self.n_obs), np.float32)
        x[:, :obs.shape[1]] = np.clip((obs - mean) / std, -8.0, 8.0)
        return x

    def forward(self, x, robot, past):
        """``x``: scaled moments (n, n_obs), ``robot``: one-hot, ``past``: (n, (1 + len(AGO)) * n_obs), the first moment and those before."""
        t, z, says = self.torch, None, None
        here = t.cat([x, robot], 1)
        if 'past' in self.net:
            z = t.tanh(self.net['past'](t.cat([here, past], 1)))
            says, here = self.net['says'](z), t.cat([here, z], 1)
        out = self.net['eye'](here)
        return out[:, :-1], out[:, -1], says, z

    def act(self, pair, seen):
        """``seen``: every moment of this run so far, scaled, the newest last. Gives the action and how far the hand is behind (m)."""
        t, n = self.torch, len(seen) - 1
        robot = np.zeros((1, len(self.pairs)), np.float32)
        robot[0, self.pairs.index(pair)] = 1
        past = np.concatenate([seen[0], *[seen[max(0, n - k)] for k in AGO]])[None]
        with t.no_grad():
            a, behind, _, _ = self.forward(t.as_tensor(seen[-1][None]), t.as_tensor(robot), t.as_tensor(past))
        return np.clip(a[0].numpy()[:self.dims[pair][1]], -1, 1).astype(np.float32), float(behind[0]) / 10

    def save(self, path, **more):
        self.torch.save(dict(kind=self.kind, pairs=self.pairs, dims=self.dims, norm=self.norm, width=self.width, depth=self.depth, state={k: v.cpu() for k, v in self.net.state_dict().items()}, **more), path)

    @classmethod
    def load(cls, path):
        import torch
        c = torch.load(path, map_location='cpu', weights_only=False)
        s = cls(c['kind'], c['pairs'], c['dims'], c['norm'], c['width'], c['depth'])
        s.net.load_state_dict(c['state'])
        s.net.eval()
        return s


def net_of(path):
    if path is None:
        return None
    if _W.get('path') != path:
        import torch
        torch.set_num_threads(1)
        _W.update(path=path, net=Net.load(path))
    return _W['net']


def rollout(job):
    """One run. The script says what it would do in every state (``teach``); it acts itself with probability ``beta``."""
    from tools.dressing_path.ring import ring_up
    robot, cond, person = job['pair'], job['cond'], job['person']
    out = dict(pair=robot, cond=cond, person=person, up=0.0, peak=99.0, steps=0, error='')
    most, peak, steps, forces = np.zeros(2), 0.0, 0, np.zeros(2)
    try:
        env, net, rng = env_of(robot, cond), net_of(job.get('policy')), np.random.default_rng([371, person])
        env.reset(seed=person)
        u = env.unwrapped
        e = np.random.default_rng([341, person]).normal(size=3)                                          # the same error as in run.py
        wrong = WRONG * e / np.linalg.norm(e)
        teacher, eyes = tell_apart(teacher_of(u, HAND)), Eyes(u, wrong)
        teacher.wrong, teacher.room, teacher.thread = wrong, ROOM, THREAD
        K, seen, obs = dict(X=[], Y=[], P=[], H=[]), [], eyes.see(0.0)
        while True:
            if job['teach']:
                teacher.behind, teacher.plain = 0.0, None
                label = np.clip(teacher.action(), -1, 1).astype(np.float32)
                plain = np.zeros_like(label) if teacher.plain is None else np.clip(teacher.plain, -1, 1)
                for k, v in zip('XYPH', (obs, label, plain, remembered(teacher, wrong, forces))):
                    K[k].append(v)
            if net is not None:
                seen.append(net.scaled(robot, obs[None])[0])
            if net is None or (job['teach'] and rng.random() < job['beta']):
                act = np.clip(label + rng.normal(0, job.get('noise', 0.0), label.shape), -1, 1).astype(np.float32)
            else:
                act, behind = net.act(robot, seen)
                if KINDS[net.kind]['layer']:
                    act = np.clip(links_aside(teacher, act, behind), -1, 1).astype(np.float32)
            _, _, term, trunc, info = env.step(act)
            eyes.act = act
            force = float(info['total_force_on_human_newtons'])
            forces = np.array([info['cloth_force_on_human_newtons'], u.robot_force_newtons])
            peak, steps, most = max(peak, force), steps + 1, np.maximum(most, forces)
            obs = eyes.see(force)
            if not np.isfinite(obs).all():
                raise FloatingPointError('nonfinite step')
            if term or trunc:
                break
        out.update(up=round(ring_up(u)[0], 3), peak=round(peak, 2), steps=steps)
        if job['teach']:
            out.update({k: np.array(v, np.float32) for k, v in K.items()})
    except Exception as x:                                                                               # noqa: BLE001
        out['error'] = '%s: %s' % (type(x).__name__, str(x)[:90])
        from tools.tuned_script import run
        run._ENVS.pop((robot, cond), None)
    return dict(out, cloth_n=most[0].round(2), robot_n=most[1].round(2))


def several(jobs):
    return [rollout(j) for j in jobs]


class Runs:
    """All runs so far, laid end to end; every moment knows where its run began, so that no memory reaches into another run."""

    def __init__(self):
        self.K, self.robot, self.first, self.n = {k: [] for k in 'XYPH'}, [], [], 0

    def add(self, net, rows):
        for r in rows:
            if 'X' not in r:
                continue
            x, n, a = net.scaled(r['pair'], r['X']), len(r['X']), r['Y'].shape[1]
            Y, P = np.zeros((n, net.n_act), np.float32), np.zeros((n, net.n_act), np.float32)
            Y[:, :a], P[:, :a] = r['Y'], r['P']
            for k, v in zip('XYPH', (x, Y, P, r['H'])):
                self.K[k].append(v)
            self.robot.append(np.full(n, net.pairs.index(r['pair'])))
            self.first.append(np.full(n, self.n))
            self.n += n

    def tensors(self):
        import torch
        self.K = {k: [np.concatenate(v)] for k, v in self.K.items()}
        self.robot, self.first = [np.concatenate(self.robot)], [np.concatenate(self.first)]
        return {k: torch.as_tensor(v[0]) for k, v in self.K.items()} | dict(robot=torch.as_tensor(self.robot[0]).long(), first=torch.as_tensor(self.first[0]).long())


def fit(net, T, epochs, log, batch=1024, lr=1e-3, keep=0.999, share=0.1):
    """Copies the script's action, with what the latent numbers have to say as a small extra. What is kept is a running mean of the weights."""
    import copy

    import torch
    F = torch.nn.functional
    robots, n = torch.eye(len(net.pairs)), len(T['X'])
    many = torch.bincount(T['robot'], minlength=len(net.pairs)).clamp_min(1)
    weight = n / (len(net.pairs) * many[T['robot']].float())            # every robot counts the same
    joints = torch.zeros(len(net.pairs), net.n_act)
    for i, p in enumerate(net.pairs):
        joints[i, :net.dims[p][1]] = 1
    goal, now = T['P' if KINDS[net.kind]['layer'] else 'Y'], torch.arange(n)
    module, mean = net.net.train(), copy.deepcopy(net.net).eval()
    opt = torch.optim.AdamW(module.parameters(), lr=lr, weight_decay=1e-5)
    total = epochs * (n // batch + 1)
    warm = max(1, total // 10)
    sched = torch.optim.lr_scheduler.LambdaLR(opt, lambda k: min(1.0, (k + 1) / warm) * (0.02 + 0.49 * (1 + np.cos(np.pi * min(1.0, k / total)))))
    done, seen = 0, np.zeros(3)
    for _ in range(epochs):
        for i in torch.randperm(n).split(batch):
            f = T['first'][i]
            past = torch.cat([T['X'][f], *[T['X'][torch.maximum(f, now[i] - k)] for k in AGO]], 1)
            a, behind, says, _ = net.forward(T['X'][i], robots[T['robot'][i]], past)
            w, on = weight[i], joints[T['robot'][i]]
            copied = (F.huber_loss(a, goal[i], reduction='none', delta=0.2) * on * w[:, None]).sum() / (on * w[:, None]).sum()
            far = (F.huber_loss(behind, T['H'][i][:, 3], reduction='none', delta=0.5) * w).mean()
            told = F.huber_loss(says, T['H'][i], delta=0.5) if says is not None else torch.zeros(())
            opt.zero_grad(set_to_none=True)
            (copied + 0.01 * far + 0.01 * share * told).backward()
            torch.nn.utils.clip_grad_norm_(module.parameters(), 1.0)
            opt.step()
            sched.step()
            done += 1
            with torch.no_grad():
                r = min(keep, (done + 1) / (done + 10))
                for p, q in zip(mean.parameters(), module.parameters()):
                    p.lerp_(q, 1 - r)
            if done > total - 100:
                seen += (float(copied), float(far), float(told))
    net.net = mean
    log('    %s: %d moments, %d steps, copied %.5f, behind %.4f, latent says %.4f' % (net.kind, n, done, *(seen / min(100, done))))
    return float(seen[0] / min(100, done))


def people(first, n, **kw):
    """``n`` people, each once: robots and conditions in turn."""
    return [dict(pair=ROBOTS[p % 5], cond=SIX[p % 6], person=p, **kw) for p in range(first, first + n)]


def tell(rows):
    ran = [r for r in rows if not r['error']]
    return dict(good=sum(map(ok, rows)), n=len(rows), errors=len(rows) - len(ran), not_up=sum(r['up'] < 0.6 and r['peak'] <= FORCE for r in ran), over=sum(r['peak'] > FORCE for r in ran),
                cloth_over=sum(float(r['cloth_n']) > FORCE for r in ran), robot_over=sum(float(r['robot_n']) > FORCE for r in ran), by_robot={b: sum(ok(r) for r in rows if r['pair'] == b) for b in ROBOTS})


def train(a):
    import torch
    torch.manual_seed(a.seed)
    out, t0, kinds = Path(a.out), time.time(), a.kinds.split(',')
    out.mkdir(parents=True)

    def log(*m):
        print(time.strftime('%H:%M:%S'), *m, flush=True)

    with mp.get_context('spawn').Pool(a.workers, maxtasksperchild=6) as pool:
        def go(jobs, size=6):
            return [r for some in pool.imap_unordered(several, by_scene(jobs, size)) for r in some]
        first, checks, best = TRAIN + 4000 * a.seed, [], -1
        jobs = people(first, a.first, teach=True, beta=1.0)
        for j in jobs:
            j['noise'] = 0.15 if (j['person'] // 30) % 2 else 0.0
        rows = go(jobs)
        log('script', tell(rows))
        got = {p: [r for r in rows if r['pair'] == p and 'X' in r] for p in ROBOTS}
        norm = {p: (np.concatenate([r['X'] for r in v]).mean(0), np.maximum(np.concatenate([r['X'] for r in v]).std(0), 1e-3)) for p, v in got.items()}
        dims = {p: (v[0]['X'].shape[1], v[0]['Y'].shape[1]) for p, v in got.items()}
        torch.set_num_threads(a.threads)
        nets, runs, used = {k: Net(k, ROBOTS, dims, norm, a.width) for k in kinds}, Runs(), len(rows)
        runs.add(nets[kinds[0]], rows)
        for k in range(a.rounds + 1):
            T = runs.tensors()
            for kind, net in nets.items():
                loss = fit(net, T, a.epochs if k == 0 else a.epochs // 2, log)
                ck = str(out / ('%s_%d.pt' % (kind, k)))
                net.save(ck, round=k)
                d = tell(go(people(DEV, a.dev, policy=ck, teach=False, beta=0.0)))
                checks.append(dict(d, kind=kind, round=k, loss=loss, runs=used, hours=round((time.time() - t0) / 3600, 2)))
                (out / 'checks.json').write_text(json.dumps(dict(args=vars(a), checks=checks), indent=1))
                log('CHECK round %d %s: good %.0f %% (%d of %d)' % (k, kind, 100 * d['good'] / d['n'], d['good'], d['n']), d)
                if d['good'] > best:
                    best = d['good']
                    shutil.copy(ck, out / 'best.pt')
            if k >= 3 and best < (a.old + 0.03) * a.dev:
                log('stopped by the card\'s rule: after round %d not 3 points above the old network' % k)
                break
            if k < a.rounds:
                beta = 0.5 ** (k + 1)
                each = a.more // len(kinds)
                rows = [r for i, kind in enumerate(kinds) for r in go(people(first + 1000 + a.more * k + each * i, each, policy=str(out / ('%s_%d.pt' % (kind, k))), teach=True, beta=beta if beta >= 0.05 else 0.0))]
                used += len(rows)
                log('round %d, all kinds drove with the script beside them:' % k, tell(rows))
                runs.add(nets[kinds[0]], rows)
    log('done, best on the practice people %.0f %%, %d runs, %.1f h' % (100 * best / a.dev, used, (time.time() - t0) / 3600))


def test(a):
    lo, hi = map(int, a.people.split('-'))
    new = not os.path.exists(a.out)
    with open(a.out, 'a', newline='') as f, mp.get_context('spawn').Pool(a.workers, maxtasksperchild=6) as pool:
        w = csv.writer(f)
        if new:
            w.writerow(FIELDS)
        for some in pool.imap_unordered(several, by_scene(people(lo, hi - lo + 1, policy=a.ckpt, teach=False, beta=0.0))):
            for r in some:
                w.writerow((r['pair'], r['cond'], a.name, r['person'], r['up'], r['peak'], r['steps'], r['error'], r['cloth_n'], r['robot_n']))
            f.flush()
    summarize(a.out)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('what', choices=('train', 'test'))
    p.add_argument('--out', required=True)
    p.add_argument('--kinds', default='both,layer,memory')
    p.add_argument('--first', type=int, default=900, help='runs of the script')
    p.add_argument('--more', type=int, default=180, help='runs per round after that')
    p.add_argument('--rounds', type=int, default=8)
    p.add_argument('--epochs', type=int, default=24)
    p.add_argument('--width', type=int, default=512)
    p.add_argument('--dev', type=int, default=150, help='practice people of every check')
    p.add_argument('--old', type=float, default=116 / 150, help='share of the practice people the network of card 344 is good for')
    p.add_argument('--seed', type=int, default=0)
    p.add_argument('--workers', type=int, default=8)
    p.add_argument('--threads', type=int, default=8)
    p.add_argument('--ckpt')
    p.add_argument('--name', default='memory')
    p.add_argument('--people')
    a = p.parse_args()
    train(a) if a.what == 'train' else test(a)


if __name__ == '__main__':
    main()
