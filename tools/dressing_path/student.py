"""One network for dressing on the five robots, taught by the path of teacher.py on many bodies or on one.

Reuses the network, the fit and the input of tools/distill_dagger.py (card #215). What differs: the teacher's path,
and with ``--bodies varied`` the person's size and posture change from episode to episode.

    python -m tools.dressing_path.student train --bodies varied --path wide --out DIR
    python -m tools.dressing_path.student test --ckpt DIR/best.pt --name varied --out rows.csv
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

import numpy as np

from tools import distill_dagger as dd
from tools.dressing_path import run as R
from tools.generalization.run_split import POSTURE

PAIRS = ['Dressing' + r for r in R.ROBOTS]
# (size, posture factor); the test uses sizes 0.9 and 1.1 and factors -1 and 1, inside this range but not in it
BODIES = {'one': [(1.0, 0.0)],
          'varied': [(1.0, 0.0), (0.88, 0.0), (0.94, 0.0), (1.06, 0.0), (1.12, 0.0), (1.0, -1.1), (1.0, -0.55),
                     (1.0, 0.55), (1.0, 1.1), (0.94, -0.55), (0.94, 0.55), (1.06, -0.55), (1.06, 0.55)]}
# 'free' (card 283): elbow 68 to 114 degrees, upper arm raised 25 to 65 and size 0.88 to 1.12, each in 26 even steps in an
# order of its own (seed chosen for the least correlation, below 0.02); in 'varied' a high arm only came with a straighter elbow
_r = np.random.default_rng(2091)
_u = [(_r.permutation(26) + 0.5) / 26 for _ in range(3)]
BODIES['free'] = [(round(float(0.88 + 0.24 * x), 3), round(float(68 + 46 * y), 1), round(float(25 + 40 * z), 1)) for x, y, z in zip(*_u)]
# 'mix' (card 299): 'free', but 8 of the 26, spread over the sizes, have the usual arm pose
# 90/45, which 'free' has only once; chosen so that size, elbow and arm height of the other 18 stay uncorrelated
_usual = (0.885, 0.931, 0.94, 0.986, 1.014, 1.032, 1.051, 1.088)
BODIES['mix'] = [(b[0], 90.0, 45.0) if b[0] in _usual else b for b in BODIES['free']]
TRAIN, DEV = 190000, 187000
UP = 0.6             # the stricter goal of card 288: this share of the upper arm is in the sleeve at the end, within the limit
_E = {}


def env_of(pair, body):
    from assistive_mujoco.envs import env as port
    from tools.generalization import motion, variants
    from tools.rl_wrappers import HistoryObsWrapper
    if (pair, body) not in _E:
        if len(_E) >= 14:                       # about 50 MB each; not all of it comes back, so the pool renews its workers
            _E.clear()
            port._MODEL_CACHE.clear()
        name = 'assistive_mujoco/%s-v0' % pair
        if isinstance(body, str):               # a test condition of run.py
            c = R.CONDS[body]
            e = motion.make(name, 'move-') if c is None else variants.make(name, *c[1:])
        elif len(body) == 3:                    # size, elbow, raised: as in tools/arm_pose/robots.py
            e = variants.make(name, body[0], body[0], {'j_left_elbow': -np.radians(body[1] - 90.0), 'j_left_shoulder_x': -np.radians(body[2] - 45.0)})
        else:
            e = variants.make(name, body[0], body[0], {j: v * body[1] for j, v in POSTURE.items()})
        _E[pair, body] = HistoryObsWrapper(e)
    return _E[pair, body]


def rollout(job):
    """As distill_dagger.rollout: the teacher labels every state; it acts with probability beta."""
    pair, body, seed = job['pair'], job['body'], job['seed']
    out = dict(pair=pair, body=str(body), seed=seed, success=0, clean=0, up=0, peak=float('nan'), error='')
    try:
        import assistive_mujoco  # noqa: F401
        from tools.dressing_path.teacher import PATHS, PathTeacher, up_the_arm
        env, student, rng = env_of(pair, body), dd._policy(job.get('policy')), np.random.default_rng(seed + 7919)
        obs, _ = env.reset(seed=seed)
        teacher = PathTeacher(env.unwrapped, **PATHS[job['path']]) if job.get('path') else None
        X, Y, peak = [], [], 0.0
        while True:
            label = np.clip(teacher.action(), -1, 1).astype(np.float32) if teacher else None
            if student is None or (teacher and rng.random() < job['beta']):
                act = np.clip(label + rng.normal(0, job.get('noise', 0.0), label.shape), -1, 1).astype(np.float32)
            else:
                act = student.act(pair, obs)
            if teacher:
                X.append(np.asarray(obs, np.float32))
                Y.append(label)
            obs, _, term, trunc, info = env.step(act)
            if not np.isfinite(obs).all():
                raise FloatingPointError('nonfinite step')
            peak = max(peak, float(info['total_force_on_human_newtons']))
            if term or trunc:
                break
        ok = int(info['task_success'])
        out.update(success=ok, clean=int(ok and peak <= R.LIMITS[pair]),
                   up=int(up_the_arm(env.unwrapped.sleeve_state) >= UP and peak <= R.LIMITS[pair]), peak=round(peak, 3))
        if teacher:
            out.update(X=np.array(X), Y=np.array(Y))
    except Exception as e:
        out['error'] = '%s: %s' % (type(e).__name__, str(e)[:90])
        _E.pop((pair, body), None)
    return out


def rate(rows, key):
    return {p: '%d/%d' % (sum(r[key] for r in rows if r['pair'] == p), sum(r['pair'] == p for r in rows)) for p in PAIRS}


def train(a):
    import torch
    torch.manual_seed(a.seed)
    torch.set_num_threads(8)
    dev = 'cuda' if torch.cuda.is_available() else 'cpu'
    out, t0, bodies = Path(a.out), time.time(), BODIES[a.bodies]
    out.mkdir(parents=True)
    from tools.dressing_path.teacher import PATHS
    goal = 'up' if PATHS[a.path].get('up') else 'clean'

    def log(m):
        print('%s %s' % (time.strftime('%H:%M:%S'), m), flush=True)

    with mp.get_context('spawn').Pool(a.workers, maxtasksperchild=12) as pool:
        def go(n, first, **kw):         # grouped by robot and body, so that a worker reuses its models
            jobs = [dict(pair=p, body=bodies[i % len(bodies)], seed=first + i, **kw) for p in PAIRS for i in range(n)]
            for i, j in enumerate(jobs):
                j['noise'] = 0.15 if kw.get('policy') is None and (i % len(bodies) + i // len(bodies)) % 2 else 0.0
            jobs.sort(key=lambda j: (j['pair'], j['body']))
            return list(pool.imap_unordered(rollout, jobs, chunksize=2))
        rows = go(a.teacher_eps, TRAIN, path=a.path, beta=1.0)
        log('teacher dressed %s, errors %d' % (rate(rows, 'success'), sum(bool(r['error']) for r in rows)))
        data = {p: [np.concatenate([r[k] for r in rows if r['pair'] == p and k in r]) for k in 'XY'] for p in PAIRS}
        dims = {p: (data[p][0].shape[1], data[p][1].shape[1]) for p in PAIRS}
        norm = {p: (data[p][0].mean(0), np.maximum(data[p][0].std(0), 1e-3)) for p in PAIRS}
        student, best, hist = dd.Student(PAIRS, dims, norm, 1024, 4), -1, []
        for k in range(a.rounds + 1):
            loss = dd.fit(student, {p: tuple(v) for p, v in data.items()}, 30 if k == 0 else 12, 1024, 1e-3, dev, log)
            ck = str(out / ('r%d.pt' % k))
            torch.save(student.checkpoint(), ck)
            d = go(a.dev_eps, DEV, policy=ck, beta=0.0)
            score = sum(r[goal] for r in d)                          # the best round is chosen by the goal the teacher pulls for
            hist.append(dict(round=k, loss=loss, dev_clean=sum(r['clean'] for r in d), dev_up=sum(r['up'] for r in d), dev_dressed=sum(r['success'] for r in d), n=len(d)))
            log('round %d dev: dressed %d, within limit %d of %d %s; sleeve up within limit %d' % (k, hist[-1]['dev_dressed'], hist[-1]['dev_clean'], len(d), rate(d, 'success'), hist[-1]['dev_up']))
            if score > best:
                best = score
                shutil.copy(ck, out / 'best.pt')
            if k < a.rounds:
                beta = 0.5 ** (k + 1)
                for r in go(a.eps, TRAIN + 1000 * (k + 1), policy=ck, path=a.path, beta=beta if beta >= 0.05 else 0.0):
                    if 'X' in r:
                        for i, q in enumerate('XY'):
                            data[r['pair']][i] = np.concatenate([data[r['pair']][i], r[q]])
            (out / 'summary.json').write_text(json.dumps(dict(args=vars(a), bodies=bodies, rounds=hist, seconds=time.time() - t0), indent=1))
    log('done, best dev %s %d, %.0f s' % (goal, best, time.time() - t0))


def test(a):
    jobs = [dict(pair=p, body=c, seed=186000 + i, policy=a.ckpt, beta=0.0) for p in PAIRS for c in R.SIX for i in range(a.count)]
    new = not os.path.exists(a.out)
    with mp.get_context('spawn').Pool(a.workers, maxtasksperchild=12) as pool, open(a.out, 'a', newline='') as f:
        w = csv.writer(f)
        if new:
            w.writerow(R.FIELDS)
        for r in pool.imap_unordered(rollout, jobs, chunksize=2):
            w.writerow([r['pair'][8:], r['body'], a.name, r['seed'], r['success'], '', '' if r['error'] else r['peak'],
                        R.LIMITS[r['pair']], '', r['error']])
            f.flush()


def main():
    p = argparse.ArgumentParser()
    p.add_argument('what', choices=('train', 'test'))
    p.add_argument('--bodies', choices=BODIES)
    p.add_argument('--path', default='wide')
    p.add_argument('--out', required=True)
    p.add_argument('--rounds', type=int, default=6)
    p.add_argument('--teacher-eps', type=int, default=156)
    p.add_argument('--eps', type=int, default=78)
    p.add_argument('--dev-eps', type=int, default=26)
    p.add_argument('--seed', type=int, default=0)
    p.add_argument('--workers', type=int, default=6)
    p.add_argument('--ckpt')
    p.add_argument('--name')
    p.add_argument('--count', type=int, default=30)
    a = p.parse_args()
    train(a) if a.what == 'train' else test(a)


if __name__ == '__main__':
    main()
