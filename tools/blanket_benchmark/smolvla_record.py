"""Record demonstrations (or score scripted baselines) on the blanket scene.

``--method fixed_two_pull`` with ``--record`` writes one .npz per scene (frames, state, action) for SmolVLA
training. Without ``--record`` it only scores the episodes (used for the scripted baselines on held-out scenes).
Methods come from PR 25's replan_blanket.py, unchanged: fixed_two_pull (teacher) and single_script (Dot's pull).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

from replan_blanket import make_policy
from smolvla_common import N_STEPS, TopCamera, pack_action, robot_state, trace_episode
from targeted_blanket import CONTACT_CAP, TargetedBlanketJacoEnv


def fingerprint(env):
    return hashlib.sha256(np.ascontiguousarray(np.concatenate(
        (env.sim.data.qpos, env.vertices().ravel(), env.body_points().ravel()))).tobytes()).hexdigest()


def score_row(seed, method, rows, info, fp, extra=None):
    last = rows[-1]
    peak = max(r['robot_person_force'] for r in rows)
    peak_head = max(r['head_covered'] for r in rows)
    grasps = sum(1 for a, b in zip([{'grasp': False}] + rows[:-1], rows) if b['grasp'] and not a['grasp'])
    t, o = last['target_exposed'], last['unintended_exposed']
    return dict(seed=seed, method=method, t=t, o=o, h=last['head_covered'], peak_head=peak_head,
                peak_force_n=peak, grasps=grasps,
                completion=bool(t >= .8 and o <= .1 and peak_head == 0 and peak <= CONTACT_CAP),
                reset_sha=fp, steps=len(rows), target_points=info['initially_covered_target'],
                other_points=info['initially_covered_other'], **(extra or {}))


def run_one(job):
    seed, method, out_dir = job[:3]
    trace_dir = job[3] if len(job) > 3 else None
    st = time.monotonic()
    env = TargetedBlanketJacoEnv(target='right_forearm')
    cam = None
    try:
        try:
            _, info = env.reset(seed=seed)
        except ValueError as exc:            # no covered target points in this scene: skipped for every method
            res = dict(seed=seed, method=method, skipped=str(exc))
            print(json.dumps(res), flush=True)
            return res
        fp = fingerprint(env)
        policy = make_policy(method)
        policy.reset(env)
        rec = out_dir is not None
        if rec:
            cam = TopCamera(env)
            frames, states, actions = [], [], []
        rows = []
        for _ in range(N_STEPS):
            if rec:
                frames.append(cam.frame(env))
                states.append(robot_state(env))
            action, grasp = policy.act(env, False)
            if not np.isfinite(action).all():
                raise ValueError('non-finite command')
            if rec:
                actions.append(pack_action(action, grasp))
            rows.append(env.blanket_step(action, grasp))
        res = score_row(seed, method, rows, info, fp, dict(wall_s=round(time.monotonic() - st, 1)))
        if trace_dir:
            (Path(trace_dir) / f'trace_{method}_{seed}.json').write_text(json.dumps(trace_episode(seed, method, rows, fp), allow_nan=False))
        if rec:
            np.savez_compressed(Path(out_dir) / f'demo_{seed}.npz', frames=np.stack(frames),
                                state=np.stack(states), action=np.stack(actions),
                                meta=json.dumps(res))
        print(json.dumps(res), flush=True)
        return res
    finally:
        if cam is not None:
            cam.close()
        env.close()


def parse_seeds(s):
    out = []
    for part in s.split(','):
        lo, _, hi = part.partition('-')
        out += list(range(int(lo), int(hi or lo) + 1))
    return out


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--seeds', required=True)
    p.add_argument('--methods', default='fixed_two_pull')
    p.add_argument('--record', type=Path, help='directory for demo .npz files')
    p.add_argument('--workers', type=int, default=6, choices=range(1, 13))
    p.add_argument('--trace', type=Path, help='directory for per-episode trace JSON')
    p.add_argument('--output', type=Path, required=True)
    a = p.parse_args()
    if a.output.exists():
        p.error('output already exists')
    if a.trace:
        a.trace.mkdir(parents=True, exist_ok=True)
    if a.record:
        a.record.mkdir(parents=True, exist_ok=True)
    jobs = [(s, m, str(a.record) if a.record else None, str(a.trace) if a.trace else None) for s in parse_seeds(a.seeds) for m in a.methods.split(',')]
    st = time.monotonic()
    with ProcessPoolExecutor(max_workers=a.workers) as ex:
        results = list(ex.map(run_one, jobs))
    with a.output.open('x') as f:
        json.dump(dict(results=results, n_steps=N_STEPS, wall_s=round(time.monotonic() - st, 1)), f, indent=1,
                  allow_nan=False)


if __name__ == '__main__':
    main()
