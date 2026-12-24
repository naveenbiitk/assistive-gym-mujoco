"""Drives with perfect foresight, or as the script, and keeps what follows every move at every choice (card 391).

    python tools/friction/friction.py cone=1,impratio=100 tools.foresee.look --people 446000-446059 --drive best,careful --out folder --workers 4

Drive: ``script``; ``best``, the move that brings the sleeve furthest in the next second under the limit; ``careful``, the script unless it would press too hard; ``any``, moves by chance (for data).
``careful:9.5:way:-fast`` gives the limit (N), what decides among the others ("way", or "soft": the least force) and moves it may not take. A careful drive only tries the others when the
script's own move would press too hard (``stuck``: or would not bring the sleeve 3 mm further); the .npz then holds nan for what was not tried.
``any:5`` tries all moves where the script's own would press over 5 N, and goes on with one by chance. ``net:0.1:FILE.npz`` the same, but the network
chooses at that risk, so it learns where its own choices lead. ``watch`` (the script) and ``mixed`` (a move by chance for every second) look
nowhere ahead: they keep what came of the move that was taken, a cheap run.
Writes rows.csv, one line per run, and one .npz per run with the senses, the move, and what followed (cloth N, robot N, place m, for each of 10 steps).
"""
import argparse
import csv
import multiprocessing as mp
import os
import time

os.environ.setdefault('OMP_NUM_THREADS', '1')

import numpy as np                                                                                       # noqa: E402

from tools.dressing_path.run import ROBOTS                                                               # noqa: E402

FIELDS = ('robot', 'cond', 'drive', 'person', 'good', 'up', 'peak_n', 'cloth_n', 'robot_n', 'at', 'other', 'choices', 'seconds', 'error')
LIMIT = 8.0


def tag(drive):
    return '_'.join(os.path.basename(k).replace('.npz', '') for k in drive.replace(',', ':').split(':'))


def choose(peak, far, limit=LIMIT, careful=False, gain=0.002, soft=False):
    """The move with the best progress of those that stay under the limit, the script's own unless another is better by 2 mm; if none does, the gentlest."""
    ok = peak <= limit
    if ok[0] and careful:
        return 0
    if soft or not ok.any():
        return int(np.argmin(peak))
    best = int(np.argmax(np.where(ok, far, -np.inf)))
    return 0 if ok[0] and far[best] < far[0] + gain else best


def watched(job):
    from tools.compare import sleeve
    from tools.dressing_path.ring import ring_up
    from tools.foresee.moves import MOVES, STEPS, Joints, Senses, mover, place
    from tools.tuned_script import run as script
    robot, cond, drive, person, out = job
    row, t0 = dict(robot=robot, cond=cond, drive=drive, person=person, up=0.0, peak_n=99.0, good=0, error=''), time.time()
    try:
        env, way, _ = sleeve.start(robot, cond, person)
        u = env.unwrapped
        t = mover(u, way, person)
        eyes, arm, rng, X, Q, M, K, all_ = Senses(u, t, ROBOTS), Joints(u, t), np.random.default_rng([391, person]), [], [], [], [], []
        eyes.see()
        n, other, act, every = 0, 0, np.ones(1), 3 if drive == 'watch' else STEPS
        for k in range(u.EPISODE_STEPS):
            if t.thread is None and not (k > 60 and not np.any(act)):
                if n % every == 0:
                    if drive == 'mixed':
                        t.move = int(rng.integers(len(MOVES))) if rng.random() < 0.6 else 0
                    other += t.move > 0
                    X.append(eyes.now()), Q.append(arm.room([t.move])), M.append(t.move), K.append(k)
                n += 1
            elif drive == 'mixed':
                t.move = 0
            act = np.clip(t.action(), -1, 1)
            u.step(act)
            eyes.see()
            all_.append((u.cloth_force_newtons, u.robot_force_newtons, place(u, t.wrong)))
        A = np.array(all_)
        keep = [i for i, k in enumerate(K) if k + STEPS <= len(A)]
        F = np.full((len(keep), len(MOVES), STEPS, 3), np.nan, np.float32)
        for j, i in enumerate(keep):
            F[j, M[i]] = A[K[i]:K[i] + STEPS]
        s = A[:, :2].sum(1)
        row.update(up=round(ring_up(u)[0], 3), peak_n=round(float(s.max()), 2), cloth_n=round(float(A[:, 0].max()), 2), robot_n=round(float(A[:, 1].max()), 2), at=int(s.argmax()) + 1, other=other, choices=len(M))
        row['good'] = int(script.good(row['up'], row['peak_n']))
        np.savez_compressed(os.path.join(out, '%s_%d.npz' % (drive, person)), X=np.array(X)[keep], Q=np.array(Q)[keep], F=F, M=np.array(M)[keep], K=np.array(K)[keep])
    except Exception as err:                                                                             # noqa: BLE001
        script._ENVS.clear()
        row['error'] = '%s: %s' % (type(err).__name__, str(err)[:90])
    row['seconds'] = round(time.time() - t0)
    return row


def episode(job):
    if job[2] in ('watch', 'mixed'):
        return watched(job)
    from tools.compare import sleeve
    from tools.dressing_path.ring import ring_up
    from tools.foresee.net import Many, with_move
    from tools.foresee.moves import EVERY, MOVES, NAMES, STEPS, Ahead, Joints, Senses, mover
    from tools.tuned_script import run as script
    robot, cond, drive, person, out = job
    kind, *more = drive.split(':')
    net = Many.load(more[1]) if kind == 'net' else None
    limit, soft, without = float((more + [LIMIT])[0]), 'soft' in more, [m[1:] for m in more if m[0] == '-']
    row, t0 = dict(robot=robot, cond=cond, drive=drive, person=person, up=0.0, peak_n=99.0, good=0, error=''), time.time()
    try:
        env, way, _ = sleeve.start(robot, cond, person)
        u = env.unwrapped
        t = mover(u, way, person)
        ahead, eyes, arm, rng = Ahead(u, t), Senses(u, t, ROBOTS), Joints(u, t), np.random.default_rng([391, person])
        X, Q, F, M, K, most, peak, at, n, other, act = [], [], [], [], [], np.zeros(2), 0.0, 0, 0, 0, np.ones(1)
        eyes.see()
        for k in range(u.EPISODE_STEPS):
            if t.thread is None and n % EVERY == 0 and not (k > 60 and not np.any(act)):
                x, q = eyes.now(), arm.room(range(len(MOVES)))
                ahead.keep()
                f = np.full((len(MOVES), STEPS, 3), np.nan)
                f[0] = ahead.follow(0)
                if net:
                    says = net(with_move(x, q))
                    mine = choose(says['over'][:, 1], says['way'], limit, True)
                stuck = 'stuck' in more and f[0, -1, 2] - eyes.past[-1]['place'] < 0.003 and np.any(t.last_err)
                if kind == 'best' or f[0, :, :2].sum(1).max() > (5.0 if net else limit) or stuck or (net and mine):
                    for m in range(1, len(MOVES)):
                        f[m] = ahead.follow(m)
                if net:
                    m = mine
                elif kind == 'any':
                    m = int(rng.integers(len(MOVES))) if rng.random() < 0.5 else 0
                else:
                    P = np.where([m in without for m in NAMES], np.inf, np.nan_to_num(f[:, :, :2].sum(2).max(1), nan=np.inf))
                    m = 0 if drive == 'script' else choose(P, f[:, -1, 2], limit, kind == 'careful' and not stuck, soft=soft)
                t.move, other = m, other + (m > 0)
                X.append(x), Q.append(q), F.append(f), M.append(m), K.append(k)
            n += t.thread is None
            act = np.clip(t.action(), -1, 1)
            u.step(act)
            eyes.see()
            now = np.array([u.cloth_force_newtons, u.robot_force_newtons])
            if now.sum() > peak:
                peak, at = now.sum(), k + 1
            most = np.maximum(most, now)
        row.update(up=round(ring_up(u)[0], 3), peak_n=round(float(peak), 2), cloth_n=round(float(most[0]), 2), robot_n=round(float(most[1]), 2), at=at, other=other, choices=len(M))
        row['good'] = int(script.good(row['up'], row['peak_n']))
        np.savez_compressed(os.path.join(out, '%s_%d.npz' % (tag(drive), person)), X=np.array(X), Q=np.array(Q), F=np.array(F, np.float32), M=np.array(M), K=np.array(K))
    except Exception as err:                                                                             # noqa: BLE001
        script._ENVS.clear()
        row['error'] = '%s: %s' % (type(err).__name__, str(err)[:90])
    row['seconds'] = round(time.time() - t0)
    return row


def several(jobs):
    return [episode(j) for j in jobs]


def main():
    from tools.compare.run import LOCKED, jobs_of
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('--people', required=True)
    a.add_argument('--drive', default='script')
    a.add_argument('--worth', help='rows of the script: leave out the people whose script run never presses harder than --above; a careful drive does the same as the script there')
    a.add_argument('--only', help='only these people, comma between')
    a.add_argument('--above', type=float, default=8.0)
    a.add_argument('--out', required=True)
    a.add_argument('--workers', type=int, default=4)
    a = a.parse_args()
    lo, hi = map(int, a.people.split('-'))
    assert not (lo <= LOCKED[-1] and hi >= LOCKED[0]), 'these people are locked for the final test'
    os.makedirs(a.out, exist_ok=True)
    people = range(lo, hi + 1)
    if a.only:
        people = [int(p) for p in a.only.split(',')]
    if a.worth:
        with open(a.worth) as f:
            hard = {int(r['person']) for r in csv.DictReader(f) if float(r['peak_n']) > a.above}
        people = [p for p in people if p in hard]
    jobs = [[(*j, a.out) for j in some[i:i + 3]] for some in jobs_of('sleeve on', a.drive.split(','), people) for i in range(0, len(some), 3)]
    with open(os.path.join(a.out, 'rows_%s_%s.csv' % (tag(a.drive), a.people)), 'x', newline='') as f, mp.get_context('spawn').Pool(a.workers, maxtasksperchild=10) as pool:
        w = csv.DictWriter(f, FIELDS, restval='')
        w.writeheader()
        for rows in pool.imap_unordered(several, jobs):
            w.writerows(rows)
            f.flush()


if __name__ == '__main__':
    main()
