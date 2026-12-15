"""DAgger at scale, for one pair or for many pairs in one network.

The all-day batch (``tools/rl_improve.py``) clones 35 teacher episodes into SB3's small PPO network and loses
most of the teacher's success. This tool keeps the same teachers (``tools/rl_teachers.py``), the same observation
(``HistoryObsWrapper``), the same held-out seeds and the same success rule, and changes the amount of data, the
number of DAgger rounds and the network:

* round 0: teacher episodes, half of them with Gaussian noise on the executed action (labels stay clean);
* rounds 1..K: the student acts, with the teacher's action executed instead with probability beta per step
  (beta falls to 0), the teacher labels every visited state, the data is added and the network is trained on;
* one residual MLP for all pairs given: observations and actions are padded to the largest pair, normalised per
  pair, and a one-hot of the pair is appended. With one pair this is a specialist.

The teacher reads simulator state. The student sees the wrapped observation only, and no teacher object exists in
the evaluation rollouts.

    python tools/distill_dagger.py --pairs FeedingJaco,FeedingSawyer --out runs/distill/feeding2 --workers 8
"""
import argparse
import csv
import json
import os
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

TRAIN_SEED_BASE = 60000      # below EVAL_SEED_OFFSET (100000); the batch's own demos use 50000 to 54000
DEV_SEED_BASE = 120000       # as rl_improve's dev evaluation
TEST_SEED_BASE = 130000      # as rl_improve.evaluate_model
EVAL_FIELDS = ('pair', 'seed', 'task_success', 'task_progress', 'return', 'peak_newtons', 'mean_newtons',
               'reset_retries', 'error')

_W = {}  # per-process cache: envs, policy


def _env(pair):
    """One wrapped env per pair per worker process."""
    if pair not in _W.setdefault('envs', {}):
        import gymnasium as gym
        from assistive_mujoco.train_sb3 import RetryFailedReset, register_envs
        from tools.rl_wrappers import HistoryObsWrapper
        register_envs('assistive_mujoco')
        _W['envs'][pair] = HistoryObsWrapper(RetryFailedReset(gym.make(f'assistive_mujoco/{pair}-v0'), 10))
    return _W['envs'][pair]


def pair_dims(pair):
    env = _env(pair)
    return int(np.prod(env.observation_space.shape)), int(np.prod(env.action_space.shape))


def _policy(path):
    """Load (and cache by path) the student in a worker; torch on one thread."""
    if path is None:
        return None
    if _W.get('policy_path') != path:
        import torch
        torch.set_num_threads(1)
        ck = torch.load(path, map_location='cpu', weights_only=False)
        _W['policy'] = Student.from_checkpoint(ck)
        _W['policy_path'] = path
    return _W['policy']


def rollout(job):
    """One episode. job: pair, seed, policy (path or None), beta, noise, label.

    Executed action: the teacher's with probability beta per step (always, without a policy), else the student's;
    Gaussian noise of std `noise` is added to an executed teacher action. With label=False no teacher is built."""
    pair, seed = job['pair'], int(job['seed'])
    out = {'pair': pair, 'seed': seed, 'error': ''}
    try:
        env = _env(pair)
        base = env.unwrapped
        student = _policy(job.get('policy'))
        rng = np.random.default_rng(seed + 7919)
        obs, info = env.reset(seed=seed)
        teacher = None
        if job.get('label', True):
            from tools.rl_teachers import make_teacher
            teacher = make_teacher(base)
        beta, noise = float(job.get('beta', 1.0)), float(job.get('noise', 0.0))
        ep_obs, ep_act, forces = [], [], []
        ret = 0.0
        last = {'task_success': 0}
        while True:
            t_act = None
            if teacher is not None:
                t_act = np.clip(teacher.action(), -1.0, 1.0).astype(np.float32)
            use_teacher = student is None or (teacher is not None and rng.random() < beta)
            if use_teacher:
                act = t_act
                if noise > 0.0:
                    act = np.clip(act + rng.normal(0.0, noise, size=act.shape), -1.0, 1.0).astype(np.float32)
            else:
                act = student.act(pair, obs)
            if teacher is not None:
                ep_obs.append(np.asarray(obs, dtype=np.float32))
                ep_act.append(t_act)
            obs, reward, term, trunc, last = env.step(act)
            f = float(last.get('total_force_on_human_newtons', last.get('total_force_on_human', 0.0)))
            if not (np.isfinite(obs).all() and np.isfinite([f, reward]).all()):
                raise FloatingPointError('nonfinite step')
            forces.append(f)
            ret += float(reward)
            if term or trunc:
                break
        out.update(task_success=int(bool(last['task_success'])), task_progress=float(base.task_success),
                   **{'return': ret}, peak_newtons=float(max(forces)), mean_newtons=float(np.mean(forces)),
                   reset_retries=int(info.get('reset_retries', 0)))
        if teacher is not None:
            out['obs'] = np.asarray(ep_obs, dtype=np.float32)
            out['act'] = np.asarray(ep_act, dtype=np.float32)
    except Exception as e:  # an unstable simulation or a reset without a start pose ends this episode only
        out.update(task_success=0, task_progress=float('nan'), **{'return': float('nan')},
                   peak_newtons=float('nan'), mean_newtons=float('nan'), reset_retries=-1,
                   error='%s: %s' % (type(e).__name__, str(e)[:120]))
        _W.get('envs', {}).pop(pair, None)  # rebuild the env after a failure
    return out


class Student:
    """The network with its per-pair normalisation and padding. Numpy in, numpy out."""

    def __init__(self, pairs, dims, norm, width, depth, net=None):
        import torch
        from torch import nn
        self.pairs = list(pairs)
        self.dims = {p: tuple(dims[p]) for p in pairs}
        self.norm = norm
        self.width, self.depth = int(width), int(depth)
        self.obs_max = max(d[0] for d in self.dims.values())
        self.act_max = max(d[1] for d in self.dims.values())
        in_dim = self.obs_max + len(self.pairs)

        class Block(nn.Module):
            def __init__(self, w):
                super().__init__()
                self.f = nn.Sequential(nn.LayerNorm(w), nn.Linear(w, w), nn.SiLU(), nn.Linear(w, w))

            def forward(self, x):
                return x + self.f(x)

        self.net = net or nn.Sequential(nn.Linear(in_dim, width), nn.SiLU(), *[Block(width) for _ in range(depth)],
                                        nn.LayerNorm(width), nn.Linear(width, self.act_max))
        self.torch = torch

    def encode(self, pair, obs):
        """obs (n, obs_dim) -> network input (n, obs_max + n_pairs), float32."""
        obs = np.atleast_2d(np.asarray(obs, dtype=np.float32))
        mean, std = self.norm[pair]
        x = np.zeros((len(obs), self.obs_max + len(self.pairs)), dtype=np.float32)
        x[:, :obs.shape[1]] = np.clip((obs - mean) / std, -8.0, 8.0)
        x[:, self.obs_max + self.pairs.index(pair)] = 1.0
        return x

    def act(self, pair, obs):
        with self.torch.no_grad():
            y = self.net(self.torch.as_tensor(self.encode(pair, obs)))[0].numpy()
        return np.clip(y[:self.dims[pair][1]], -1.0, 1.0).astype(np.float32)

    def n_params(self):
        return int(sum(p.numel() for p in self.net.parameters()))

    def checkpoint(self):
        return {'pairs': self.pairs, 'dims': self.dims, 'norm': self.norm, 'width': self.width, 'depth': self.depth,
                'state': {k: v.cpu() for k, v in self.net.state_dict().items()}}

    @classmethod
    def from_checkpoint(cls, ck):
        s = cls(ck['pairs'], ck['dims'], ck['norm'], ck['width'], ck['depth'])
        s.net.load_state_dict(ck['state'])
        s.net.eval()
        return s


def fit(student, data, epochs, batch, lr, device, log):
    """Masked Huber regression of the teacher's action on all aggregated data."""
    torch = student.torch
    xs, ys, ms = [], [], []
    for pair, (obs, act) in data.items():
        xs.append(student.encode(pair, obs))
        y = np.zeros((len(act), student.act_max), dtype=np.float32)
        y[:, :act.shape[1]] = act
        m = np.zeros_like(y)
        m[:, :act.shape[1]] = 1.0
        # each pair weighs the same whatever its number of samples
        m *= (sum(len(o) for o, _ in data.values()) / (len(data) * len(act)))
        ys.append(y)
        ms.append(m)
    x = torch.as_tensor(np.concatenate(xs)).to(device)
    y = torch.as_tensor(np.concatenate(ys)).to(device)
    m = torch.as_tensor(np.concatenate(ms)).to(device)
    net = student.net.to(device)
    net.train()
    opt = torch.optim.AdamW(net.parameters(), lr=lr, weight_decay=1e-5)
    steps = max(1, epochs * (len(x) // batch + 1))
    warm = max(1, steps // 10)
    sched = torch.optim.lr_scheduler.LambdaLR(opt, lambda k: min(1.0, (k + 1) / warm) * (
        0.02 + 0.98 * 0.5 * (1.0 + np.cos(np.pi * min(1.0, k / steps)))))
    gen = torch.Generator(device='cpu').manual_seed(len(x))
    done, loss_sum, loss_n = 0, 0.0, 0
    while done < steps:
        perm = torch.randperm(len(x), generator=gen).to(device)
        for i in range(0, len(x), batch):
            idx = perm[i:i + batch]
            err = torch.nn.functional.huber_loss(net(x[idx]), y[idx], reduction='none', delta=0.2)
            loss = (err * m[idx]).sum() / m[idx].sum().clamp_min(1.0)
            opt.zero_grad(set_to_none=True)
            loss.backward()
            torch.nn.utils.clip_grad_norm_(net.parameters(), 1.0)
            opt.step()
            sched.step()
            done += 1
            if done > steps - 50:
                loss_sum += loss.item()
                loss_n += 1
            if done >= steps:
                break
    net.to('cpu').eval()
    log('    fit: %d samples, %d steps, final loss %.5f' % (len(x), steps, loss_sum / max(loss_n, 1)))
    return loss_sum / max(loss_n, 1)


def summarise(rows):
    """Per-pair success and force summary of rollout rows (episodes with an error count as failures)."""
    out = {}
    for pair in sorted({r['pair'] for r in rows}):
        rs = [r for r in rows if r['pair'] == pair]
        ok = [r for r in rs if not r['error']]
        peaks = [r['peak_newtons'] for r in ok]
        out[pair] = {
            'episodes': len(rs), 'errors': len(rs) - len(ok),
            'successes': int(sum(r['task_success'] for r in rs)),
            'success_rate': float(np.mean([r['task_success'] for r in rs])),
            'mean_return': float(np.mean([r['return'] for r in ok])) if ok else float('nan'),
            'mean_peak_n': float(np.mean(peaks)) if ok else float('nan'),
            'p95_peak_n': float(np.percentile(peaks, 95)) if ok else float('nan'),
        }
    return out


def write_rows(path, rows):
    with open(path, 'w', newline='') as f:
        w = csv.writer(f)
        w.writerow(EVAL_FIELDS)
        for r in sorted(rows, key=lambda r: (r['pair'], r['seed'])):
            w.writerow([r[k] for k in EVAL_FIELDS])


def main():
    p = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    p.add_argument('--pairs', required=True, help='comma-separated, e.g. FeedingJaco,DressingPanda')
    p.add_argument('--out', required=True)
    p.add_argument('--rounds', type=int, default=8, help='DAgger rounds after the teacher round')
    p.add_argument('--teacher-eps', type=int, default=80, help='teacher episodes per pair in round 0')
    p.add_argument('--eps', type=int, default=60, help='student episodes per pair per DAgger round')
    p.add_argument('--dev-eps', type=int, default=20)
    p.add_argument('--test-eps', type=int, default=50)
    p.add_argument('--noise', type=float, default=0.15, help='action noise std on half of the teacher episodes')
    p.add_argument('--beta0', type=float, default=0.5, help='teacher mixing in DAgger round 1, halved each round')
    p.add_argument('--width', type=int, default=1024)
    p.add_argument('--depth', type=int, default=4)
    p.add_argument('--epochs', type=int, default=30, help='epochs in round 0; later rounds use --epochs-later')
    p.add_argument('--epochs-later', type=int, default=12)
    p.add_argument('--batch', type=int, default=1024)
    p.add_argument('--lr', type=float, default=1e-3)
    p.add_argument('--workers', type=int, default=8)
    p.add_argument('--train-threads', type=int, default=8)
    p.add_argument('--seed', type=int, default=0)
    p.add_argument('--device', default='auto')
    args = p.parse_args()

    import multiprocessing as mp
    import torch
    torch.manual_seed(args.seed)
    torch.set_num_threads(args.train_threads)
    device = ('cuda' if torch.cuda.is_available() else 'cpu') if args.device == 'auto' else args.device
    pairs = [s for s in args.pairs.split(',') if s]
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    logf = open(out / 'log.txt', 'a')

    def log(msg):
        line = '%s %s' % (time.strftime('%H:%M:%S'), msg)
        print(line, flush=True)
        logf.write(line + '\n')
        logf.flush()

    t0 = time.time()
    ctx = mp.get_context('spawn')
    pool = ctx.Pool(args.workers)
    dims = dict(zip(pairs, pool.map(pair_dims, pairs)))
    log('pairs %s' % ', '.join('%s obs %d act %d' % (q, *dims[q]) for q in pairs))

    def run(jobs):
        # longest envs first would need timings; a chunk size of 1 keeps the pool balanced
        return list(pool.imap_unordered(rollout, jobs, chunksize=1))

    def seeds(round_idx, n):
        return [TRAIN_SEED_BASE + args.seed * 20000 + round_idx * 1000 + i for i in range(n)]

    history = {'args': vars(args), 'device': device, 'dims': dims, 'rounds': []}

    # round 0: the teacher alone
    jobs = [{'pair': q, 'seed': s, 'policy': None, 'noise': args.noise if i % 2 else 0.0}
            for q in pairs for i, s in enumerate(seeds(0, args.teacher_eps))]
    rows = run(jobs)
    clean = [r for r, j in ((r, next(j for j in jobs if j['pair'] == r['pair'] and j['seed'] == r['seed']))
                            for r in rows) if j['noise'] == 0.0]
    teacher = summarise(clean)
    for r in rows:
        if r['error']:
            log('  round 0 error: %s seed %d: %s' % (r['pair'], r['seed'], r['error']))
    log('round 0 teacher (clean episodes): ' + ', '.join('%s %d/%d' % (q, teacher[q]['successes'],
                                                                      teacher[q]['episodes']) for q in pairs))
    data = {}
    for q in pairs:
        eps = [r for r in rows if r['pair'] == q and 'obs' in r]
        data[q] = (np.concatenate([r['obs'] for r in eps]), np.concatenate([r['act'] for r in eps]))
    norm = {q: (data[q][0].mean(0), np.maximum(data[q][0].std(0), 1e-3)) for q in pairs}
    student = Student(pairs, dims, norm, args.width, args.depth)
    log('student: %d parameters, device %s' % (student.n_params(), device))
    history['teacher'] = teacher
    history['n_params'] = student.n_params()

    best = (-1.0, None)
    for rnd in range(args.rounds + 1):
        loss = fit(student, data, args.epochs if rnd == 0 else args.epochs_later, args.batch, args.lr, device, log)
        ck_path = str(out / ('student_r%d.pt' % rnd))
        torch.save(student.checkpoint(), ck_path)
        dev_rows = run([{'pair': q, 'seed': DEV_SEED_BASE + i, 'policy': ck_path, 'beta': 0.0, 'label': False}
                        for q in pairs for i in range(args.dev_eps)])
        dev = summarise(dev_rows)
        mean_dev = float(np.mean([dev[q]['success_rate'] for q in pairs]))
        log('round %d dev: mean %.3f | %s' % (rnd, mean_dev, ', '.join(
            '%s %d/%d' % (q, dev[q]['successes'], dev[q]['episodes']) for q in pairs)))
        entry = {'round': rnd, 'loss': loss, 'samples': int(sum(len(o) for o, _ in data.values())),
                 'dev': dev, 'dev_mean': mean_dev, 'elapsed_s': time.time() - t0}
        if mean_dev > best[0]:
            best = (mean_dev, ck_path)
        if rnd < args.rounds:
            beta = args.beta0 * (0.5 ** rnd)
            beta = beta if beta >= 0.05 else 0.0
            col = run([{'pair': q, 'seed': s, 'policy': ck_path, 'beta': beta}
                       for q in pairs for s in seeds(rnd + 1, args.eps)])
            entry['collect'] = {'beta': beta, 'summary': summarise(col)}
            for q in pairs:
                eps = [r for r in col if r['pair'] == q and 'obs' in r]
                if eps:
                    data[q] = (np.concatenate([data[q][0]] + [r['obs'] for r in eps]),
                               np.concatenate([data[q][1]] + [r['act'] for r in eps]))
        history['rounds'].append(entry)
        (out / 'summary.json').write_text(json.dumps(history, indent=1, default=float))

    # held-out test of the round with the best mean dev success (ties: the earliest)
    log('best dev %.3f at %s' % best)
    test_rows = run([{'pair': q, 'seed': TEST_SEED_BASE + i, 'policy': best[1], 'beta': 0.0, 'label': False}
                     for q in pairs for i in range(args.test_eps)])
    write_rows(out / 'test_episodes.csv', test_rows)
    test = summarise(test_rows)
    history.update(best_checkpoint=os.path.basename(best[1]), test=test, wall_seconds=time.time() - t0)
    (out / 'summary.json').write_text(json.dumps(history, indent=1, default=float))
    for q in pairs:
        log('TEST %-24s teacher %2d/%d  student %2d/%d  peak %.1f N' % (
            q, teacher[q]['successes'], teacher[q]['episodes'], test[q]['successes'], test[q]['episodes'],
            test[q]['mean_peak_n']))
    log('TEST mean success %.3f over %d pairs, %.0f s' % (
        float(np.mean([test[q]['success_rate'] for q in pairs])), len(pairs), time.time() - t0))
    pool.close()


if __name__ == '__main__':
    main()
