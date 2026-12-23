"""A network that learns the sleeve script, for all five robots (card 344).

    python -m tools.tuned_script.policy train --out DIR --workers 12
    python -m tools.tuned_script.policy test --ckpt DIR/best.pt --name policy --people 402000-402299 --out rows.csv --workers 8

Imitation with corrections (DAgger): the script drives first; then the network drives and the script says what it would have done. The
network and the fit are those of tools/distill_dagger.py. New: it sees what the script is told and nothing better (the arm wrong by the
same 2 cm, the sleeve's opening and middle), and it is judged as the script is (run.py: whole ring, 10 N).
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
from tools.dressing_path.run import ROBOTS, SIX                                                          # noqa: E402
from tools.tuned_script.run import FIELDS, FORCE, HAND, ROOM, THREAD, WRONG, env_of, good, summarize, teacher_of      # noqa: E402

TRAIN, DEV = 410000, 419000


class Eyes:
    """What the network sees: everything from the robot's hand, in the frame of the robot's base."""

    def __init__(self, u, wrong):
        self.u, self.wrong, self.hang, self.act = u, wrong, None, np.zeros(u.action_robot_len, np.float32)
        self.last = None

    def see(self, force):
        from assistive_mujoco.envs.human_params import human_params
        from tools.dressing_path.teacher import up_the_arm
        u, d = self.u, self.u.sim.data
        base, q = u.robot_base_frame()
        w, v = q[0], np.asarray(q[1:])
        turn = lambda x: x + 2 * np.cross(-v, np.cross(-v, x) + w * x)                                   # noqa: E731  into the base's frame
        ee, ee_quat = u.sim.site_pose(u.ee_site)
        P = u.sleeve.positions()
        opening, middle = P[:u.sleeve.N_AROUND].mean(axis=0), np.concatenate(u.sleeve.triangle_points()).mean(axis=0)
        self.hang = ee - opening if self.hang is None else self.hang + 0.05 * (ee - opening - self.hang)
        arm = [d.xpos[i] + self.wrong for i in (u.shoulder_id, u.elbow_id, u.wrist_id)]
        joints = d.qpos[u.robot_obs_qadr]
        R = np.zeros(9)
        import mujoco
        mujoco.mju_quat2Mat(R, ee_quat)
        axes = [turn(R.reshape(3, 3)[:, k]) for k in range(2)]
        now = np.concatenate([np.sin(joints), np.cos(joints), turn(ee - base), *axes, *[turn(a - ee) for a in arm], turn(opening - ee), turn(middle - ee), turn(self.hang)])
        move = now - self.last if self.last is not None else np.zeros_like(now)
        self.last = now
        rest = [human_params(u.gender).hand_radius, up_the_arm(u.sleeve_state), min(force, 30.0) / 10.0, u.iteration / 200.0]
        return np.concatenate([now, move, self.act, rest]).astype(np.float32)


def rollout(job):
    """One run. The script labels every state it is asked for; it acts with probability ``beta``."""
    from tools.dressing_path.ring import ring_up
    robot, cond, person = job['pair'], job['cond'], job['person']
    out = dict(pair=robot, cond=cond, person=person, up=0.0, peak=99.0, steps=0, error='')
    most, peak, steps = np.zeros(2), 0.0, 0
    try:
        env, net, rng = env_of(robot, cond), dd._policy(job.get('policy')), np.random.default_rng([344, person])
        env.reset(seed=person)
        u = env.unwrapped
        e = np.random.default_rng([341, person]).normal(size=3)                                          # the same error as in run.py
        wrong = WRONG * e / np.linalg.norm(e)
        teacher, eyes = None, Eyes(u, wrong)
        if job['teach']:
            teacher = teacher_of(u, HAND)
            teacher.wrong, teacher.room, teacher.thread = wrong, ROOM, THREAD
        X, Y = [], []
        obs = eyes.see(0.0)
        while True:
            label = np.clip(teacher.action(), -1, 1).astype(np.float32) if teacher else None
            if net is None or (teacher and rng.random() < job['beta']):
                act = np.clip(label + rng.normal(0, job.get('noise', 0.0), label.shape), -1, 1).astype(np.float32)
            else:
                act = net.act(robot, obs)
            if teacher:
                X.append(obs)
                Y.append(label)
            _, _, term, trunc, info = env.step(act)
            eyes.act = act
            force = float(info['total_force_on_human_newtons'])
            peak, steps = max(peak, force), steps + 1
            most = np.maximum(most, (info['cloth_force_on_human_newtons'], u.robot_force_newtons))
            obs = eyes.see(force)
            if not np.isfinite(obs).all():
                raise FloatingPointError('nonfinite step')
            if term or trunc:
                break
        out.update(up=round(ring_up(u)[0], 3), peak=round(peak, 2), steps=steps)
        if teacher:
            out.update(X=np.array(X), Y=np.array(Y))
    except Exception as x:                                                                               # noqa: BLE001
        out['error'] = '%s: %s' % (type(x).__name__, str(x)[:90])
        from tools.tuned_script import run
        run._ENVS.pop((robot, cond), None)
    return dict(out, cloth_n=most[0].round(2), robot_n=most[1].round(2))


def several(jobs):
    return [rollout(j) for j in jobs]


def by_scene(jobs, size=8):
    """The runs of one robot and condition together: a worker keeps one scene in memory."""
    G = {}
    for j in jobs:
        G.setdefault((j['pair'], j['cond']), []).append(j)
    return [g[i:i + size] for g in G.values() for i in range(0, len(g), size)]


def ok(r):
    return not r['error'] and good(r['up'], r['peak'])


def train(a):
    import torch
    torch.manual_seed(a.seed)
    dev = 'cuda' if torch.cuda.is_available() else 'cpu'
    out, t0 = Path(a.out), time.time()
    out.mkdir(parents=True)
    scenes = [(b, c) for b in ROBOTS for c in SIX]

    def log(m):
        print('%s %s' % (time.strftime('%H:%M:%S'), m), flush=True)

    def tell(name, rows):
        log('%s: good %.0f %% (%d of %d) %s, not up %d, over 10 N %d, errors %d' % (name, 100 * np.mean([ok(r) for r in rows]), sum(map(ok, rows)), len(rows), {b: sum(ok(r) for r in rows if r['pair'] == b) for b in ROBOTS},
                                                                               sum(r['up'] < 0.6 for r in rows), sum(r['peak'] > FORCE for r in rows), sum(bool(r['error']) for r in rows)))

    first = TRAIN + 2000 * a.seed
    with mp.get_context('spawn').Pool(a.workers, maxtasksperchild=20) as pool:
        def go(n, person, **kw):                                        # every person once
            jobs = [dict(pair=b, cond=c, person=person + i * len(scenes) + k, **kw) for i in range(n) for k, (b, c) in enumerate(scenes)]
            for j in jobs:
                j['noise'] = 0.15 if kw.get('policy') is None and (j['person'] // len(scenes)) % 2 else 0.0
            return [r for some in pool.imap_unordered(several, by_scene(jobs)) for r in some]
        rows = go(a.first, first, teach=True, beta=1.0)
        tell('script', rows)
        data = {p: [np.concatenate([r[k] for r in rows if r['pair'] == p and k in r]) for k in 'XY'] for p in ROBOTS}
        norm = {p: (data[p][0].mean(0), np.maximum(data[p][0].std(0), 1e-3)) for p in ROBOTS}
        dims = {p: (data[p][0].shape[1], data[p][1].shape[1]) for p in ROBOTS}
        torch.set_num_threads(a.workers)
        net, best, hist, used = dd.Student(list(ROBOTS), dims, norm, a.width, 4), -1, [], len(rows)
        for k in range(a.rounds + 1):
            loss = dd.fit(net, {p: tuple(v) for p, v in data.items()}, 30 if k == 0 else 12, 1024, 1e-3, dev, log)
            ck = str(out / ('r%d.pt' % k))
            torch.save(net.checkpoint(), ck)
            d = go(a.dev, DEV, policy=ck, teach=False, beta=0.0)
            score = float(np.mean([ok(r) for r in d]))
            tell('round %d' % k, d)
            hist.append(dict(round=k, loss=loss, good=score, not_up=sum(r['up'] < 0.6 for r in d), too_hard=sum(r['peak'] > FORCE for r in d), n=len(d), runs=used, seconds=round(time.time() - t0)))
            (out / 'rounds.json').write_text(json.dumps(dict(args=vars(a), rounds=hist), indent=1))
            if score > best:
                best = score
                shutil.copy(ck, out / 'best.pt')
            if k >= 3 and best < 0.4:
                log('stopped by the card\'s rule: under 40 %% after round %d' % k)
                break
            if k < a.rounds:
                beta = 0.5 ** (k + 1)
                rows = go(a.more, first + 1000 + 200 * k, policy=ck, teach=True, beta=beta if beta >= 0.05 else 0.0)
                used += len(rows)
                for r in rows:
                    if 'X' in r:
                        for i, q in enumerate('XY'):
                            data[r['pair']][i] = np.concatenate([data[r['pair']][i], r[q]])
    log('done, best round on the practice people %.0f %%, %d runs, %.0f s' % (100 * best, used, time.time() - t0))


def test(a):
    lo, hi = map(int, a.people.split('-'))
    jobs = [dict(pair=ROBOTS[p % 5], cond=SIX[p % 6], person=p, policy=a.ckpt, teach=False, beta=0.0) for p in range(lo, hi + 1)]
    new = not os.path.exists(a.out)
    with open(a.out, 'a', newline='') as f, mp.get_context('spawn').Pool(a.workers, maxtasksperchild=20) as pool:
        w = csv.writer(f)
        if new:
            w.writerow(FIELDS)
        for some in pool.imap_unordered(several, by_scene(jobs)):
            for r in some:
                w.writerow((r['pair'], r['cond'], a.name, r['person'], r['up'], r['peak'], r['steps'], r['error'], r['cloth_n'], r['robot_n']))
            f.flush()
    summarize(a.out)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('what', choices=('train', 'test'))
    p.add_argument('--out', required=True)
    p.add_argument('--first', type=int, default=30, help='runs of the script per scene')
    p.add_argument('--more', type=int, default=6, help='runs per scene and round after that')
    p.add_argument('--dev', type=int, default=5)
    p.add_argument('--rounds', type=int, default=10)
    p.add_argument('--width', type=int, default=1024)
    p.add_argument('--seed', type=int, default=0)
    p.add_argument('--workers', type=int, default=8)
    p.add_argument('--ckpt')
    p.add_argument('--name', default='policy')
    p.add_argument('--people')
    a = p.parse_args()
    train(a) if a.what == 'train' else test(a)


if __name__ == '__main__':
    main()
