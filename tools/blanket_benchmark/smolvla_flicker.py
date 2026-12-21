"""Why does the fine-tuned SmolVLA switch its grasp so often? A rerun of the held-out scenes that logs, at every step,
the policy's raw grasp output, the grasp flag, the tool's height and distance to the cloth, and the exposure, so that each
toggle can be timed against the state of the cloth. Same seeding as the seeded rerun in SMOLVLA_RESULT.md.

Run with the LeRobot environment:  python smolvla_flicker.py --ckpt ... --seeds 4000-4019 --out DIR
"""
from __future__ import annotations

import argparse
import json
import os
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

from smolvla_common import GRASP_THRESHOLD, N_STEPS, TASK, TopCamera, robot_state
from smolvla_eval import N_ACTION_STEPS, _W, _load
from smolvla_record import fingerprint, parse_seeds, score_row


def run_one(job):
    seed, ckpt, out = job
    import torch
    torch.manual_seed(seed)
    from lerobot.utils.control_utils import predict_action
    from targeted_blanket import TargetedBlanketJacoEnv
    if 'policy' not in _W:
        _load(ckpt)
    policy, pre, post = _W['policy'], _W['pre'], _W['post']
    env = TargetedBlanketJacoEnv(target='right_forearm')
    cam = None
    try:
        _, info = env.reset(seed=seed)
        fp = fingerprint(env)
        cam = TopCamera(env)
        policy.reset(); pre.reset(); post.reset()
        rows, log = [], []
        for i in range(N_STEPS):
            obs = {'observation.images.camera1': cam.frame(env), 'observation.state': robot_state(env)}
            act = predict_action(obs, policy, _W['device'], pre, post, use_amp=False, task=TASK, robot_type='jaco_sim')
            a = np.asarray(act.squeeze(0).float().cpu().numpy(), dtype=np.float64)
            joint, grasp = np.clip(a[:-1], -1.0, 1.0), bool(a[-1] > GRASP_THRESHOLD)
            was = env.grasped
            tip = env.tool_tip()
            dist = float(np.linalg.norm(env.vertices() - tip, axis=1).min())      # tool to the nearest cloth vertex
            row = env.blanket_step(joint, grasp)
            rows.append(row)
            log.append(dict(i=i, raw_grasp=float(a[-1]), grasp=bool(grasp), held_before=was, held_after=env.grasped,
                            chunk_start=i % N_ACTION_STEPS == 0, tip_z=float(tip[2]), cloth_dist=round(dist, 4),
                            target=row['target_exposed'], other=row['unintended_exposed'], force=row['robot_person_force']))
        res = score_row(seed, 'smolvla', rows, info, fp)
        (Path(out) / f'flicker_{seed}.json').write_text(json.dumps(dict(result=res, steps=log), allow_nan=False))
        print(json.dumps({k: res[k] for k in ('seed', 't', 'grasps', 'peak_force_n')}), flush=True)
        return res
    finally:
        if cam is not None:
            cam.close()
        env.close()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--ckpt', required=True)
    p.add_argument('--seeds', required=True)
    p.add_argument('--workers', type=int, default=3, choices=(1, 2, 3))
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    os.environ.setdefault('HF_HUB_OFFLINE', '1')
    import multiprocessing as mp
    st = time.monotonic()
    with ProcessPoolExecutor(max_workers=a.workers, mp_context=mp.get_context('spawn')) as ex:
        results = list(ex.map(run_one, [(s, a.ckpt, str(a.out)) for s in parse_seeds(a.seeds)]))
    (a.out / 'summary.json').write_text(json.dumps(dict(ckpt=a.ckpt, results=results, wall_s=round(time.monotonic() - st, 1)), indent=1))


if __name__ == '__main__':
    main()
