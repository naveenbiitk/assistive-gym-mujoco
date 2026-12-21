"""Run the frozen multi-task DAgger student (docs/experiments/2026-12-15-dagger-generalist) on the generalization
splits of this folder (PLAN.md), by the rules in STUDENT_PLAN.md.

    python tools/generalization/run_student.py --check FRESH_DIR --ckpt student_r6.pt --out check.csv
    python tools/generalization/run_student.py --split dev --ckpt student_r6.pt --out student_dev_episodes.csv
    python tools/generalization/run_student.py --split heldout --ckpt ... --out student_heldout_episodes.csv

Same variants, seeds, conditions and CSV columns as run_split.py; the policy column is ``dagger_student``. The env
is the variant with the student's own observation wrapper (HistoryObsWrapper) and nothing else, so a reset that
finds no start pose is an error row, as it is for the teacher in run_split.py.
"""
import argparse
import csv
import glob
import os
import sys
import time
from multiprocessing import Pool

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, REPO)
from tools.generalization import run_split as rs  # noqa: E402

_W = {}


def _env(pair, cond):
    key = (pair, cond[0])
    if key not in _W:
        import assistive_mujoco  # noqa: F401
        from tools.generalization import variants
        from tools.rl_wrappers import HistoryObsWrapper
        _, h, r, delta = cond
        _W[key] = HistoryObsWrapper(variants.make('assistive_mujoco/%s-v0' % pair, h, r, delta))
    return _W[key]


def episode(job):
    split, cond, pair, seed, ckpt = job
    out = dict(split=split, condition=cond[0], policy='dagger_student', pair=pair, seed=seed, error='')
    t0 = time.time()
    try:
        from tools import distill_dagger as dd
        env = _env(pair, cond)
        base = env.unwrapped
        student = dd._policy(ckpt)
        obs, info = env.reset(seed=seed)
        forces, ret, steps = [], 0.0, 0
        while True:
            obs, rew, term, trunc, info = env.step(student.act(pair, obs))
            steps += 1
            f = float(info.get('total_force_on_human_newtons', info.get('total_force_on_human', 0.0)))
            if not (np.isfinite(obs).all() and np.isfinite([f, rew]).all()):
                raise FloatingPointError('nonfinite step')
            forces.append(f)
            ret += float(rew)
            if term or trunc:
                break
        out.update(gender=base.gender, task_success=int(bool(info['task_success'])),
                   task_progress=float(base.task_success), **{'return': ret}, peak_newtons=max(forces),
                   mean_newtons=float(np.mean(forces)), steps=steps)
    except Exception as e:  # counted as a failure and listed, as in run_split.py
        out.update(gender='', task_success=0, task_progress=float('nan'), **{'return': float('nan')},
                   peak_newtons=float('nan'), mean_newtons=float('nan'), steps=0,
                   error='%s: %s' % (type(e).__name__, str(e)[:160]))
        _W.pop((pair, cond[0]), None)
    out['seconds'] = round(time.time() - t0, 2)
    return out


def check_jobs(fresh_dir, ckpt, n):
    """The first n earlier student episodes of each seated pair that needed no reset retry (n = 0: all of them).

    fresh_dir is either a folder of <pair>__fresh.csv (the fresh-seed test, local files) or one CSV with a pair
    column, such as the committed docs/experiments/2026-12-15-dagger-generalist/seed1/test_episodes.csv."""
    jobs, want = [], {}
    if not os.path.exists(fresh_dir):
        sys.exit('harness check: no reference episodes at %s' % fresh_dir)
    every = rs.read(fresh_dir) if os.path.isfile(fresh_dir) else None
    for pair in rs.TEACHER_PAIRS:
        if pair in rs.BLOCKED:
            continue
        if every is not None:
            rows = [r for r in every if r['pair'] == pair]
        else:
            rows = [r for p in sorted(glob.glob(os.path.join(fresh_dir, pair + '__fresh.csv'))) for r in rs.read(p)]
        rows = [r for r in rows if r['reset_retries'] == '0' and not r['error']]
        rows = rows[:n] if n else rows
        for r in rows:
            jobs.append(('check', ('nominal', 1.0, 1.0, {}), pair, int(r['seed']), ckpt))
            want[(pair, int(r['seed']))] = r
    if not jobs:  # an empty check must not pass (Codex review of card #241, round 2)
        sys.exit('harness check: no eligible reference episodes in %s' % fresh_dir)
    return jobs, want


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--split', choices=['dev', 'heldout'])
    ap.add_argument('--check', help='earlier student episodes to reproduce: a folder of <pair>__fresh.csv, or one CSV')
    ap.add_argument('--check-n', type=int, default=5)
    ap.add_argument('--ckpt', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--workers', type=int, default=4)
    ap.add_argument('--pairs', default='')
    args = ap.parse_args()
    pairs = [p for p in rs.TEACHER_PAIRS if p not in rs.BLOCKED and (not args.pairs or p in args.pairs.split(','))]
    if args.check:
        todo, want = check_jobs(args.check, args.ckpt, args.check_n)
    else:
        seeds = rs.DEV_SEEDS if args.split == 'dev' else rs.HELDOUT_SEEDS
        order = {'nominal': 0, 'posture-': 1, 'posture+': 2, 'small': 3, 'large': 4}
        todo = [(args.split, cond, pair, s, args.ckpt) for cond in rs.CONDITIONS[args.split] for pair in pairs
                for s in seeds]
        # Dressing first, then by condition (posture before size), so each worker reuses its compiled model
        todo.sort(key=lambda j: (not j[2].startswith('Dressing'), order[j[1][0]], j[2], j[3]))
    t0 = time.time()
    rows = []
    with open(args.out, 'w', newline='') as f, Pool(args.workers, maxtasksperchild=60) as pool:
        w = csv.DictWriter(f, rs.FIELDS)
        w.writeheader()
        for i, row in enumerate(pool.imap(episode, todo, chunksize=10)):
            w.writerow(row)
            rows.append(row)
            if (i + 1) % 50 == 0:
                f.flush()
                print('%d/%d episodes, %.0f s' % (i + 1, len(todo), time.time() - t0), flush=True)
    print('wrote %s (%d episodes, %.0f s)' % (args.out, len(todo), time.time() - t0))
    if args.check:
        bad = 0
        for r in rows:
            c = want[(r['pair'], r['seed'])]
            same = (not r['error'] and int(c['task_success']) == r['task_success']
                    and abs(float(c['return']) - r['return']) < 1e-6
                    and abs(float(c['peak_newtons']) - r['peak_newtons']) < 1e-6)
            bad += not same
            if not same:
                print('DIFFERS', r['pair'], r['seed'], c['task_success'], r['task_success'], c['return'], r['return'],
                      r['error'])
        print('harness check: %d of %d episodes identical to the earlier ones' % (len(rows) - bad, len(rows)))
        sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()
