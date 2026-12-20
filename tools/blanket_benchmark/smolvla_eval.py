"""Run a fine-tuned SmolVLA checkpoint closed-loop on the blanket scene and score it like the scripted methods.

Run with the LeRobot environment. Each worker process loads the policy on the GPU and runs its share of scenes.
"""
from __future__ import annotations

import argparse
import json
import os
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

from grasp_filter import GraspFilter
from smolvla_common import FPS, N_STEPS, TASK, TopCamera, robot_state, trace_episode, unpack_action
from smolvla_record import fingerprint, parse_seeds, score_row

N_ACTION_STEPS = 10           # re-plan the action chunk every 1 s (frozen in SMOLVLA_PLAN.md)
_W = {}


def _load(ckpt):
    import torch
    from lerobot.policies.factory import make_pre_post_processors
    from lerobot.policies.smolvla.modeling_smolvla import SmolVLAPolicy
    policy = SmolVLAPolicy.from_pretrained(ckpt)
    policy.config.n_action_steps = N_ACTION_STEPS
    policy.to('cuda').eval()
    pre, post = make_pre_post_processors(policy.config, pretrained_path=ckpt,
                                         preprocessor_overrides={'device_processor': {'device': 'cuda'}})
    _W.update(policy=policy, pre=pre, post=post, device=torch.device('cuda'))


def run_one(job):
    seed, ckpt, gif_dir = job[:3]
    trace_dir = job[3] if len(job) > 3 else None
    min_hold, max_dist = (job[4], job[5]) if len(job) > 5 else (0.0, None)
    import torch
    torch.manual_seed(seed)          # SmolVLA samples noise when it plans; seed it per scene
    from lerobot.utils.control_utils import predict_action
    from targeted_blanket import TargetedBlanketJacoEnv
    if 'policy' not in _W:
        _load(ckpt)
    policy, pre, post = _W['policy'], _W['pre'], _W['post']
    st = time.monotonic()
    env = TargetedBlanketJacoEnv(target='right_forearm')
    cam = None
    try:
        try:
            _, info = env.reset(seed=seed)
        except ValueError as exc:
            res = dict(seed=seed, method='smolvla', skipped=str(exc))
            print(json.dumps(res), flush=True)
            return res
        fp = fingerprint(env)
        cam = TopCamera(env)
        policy.reset()
        pre.reset()
        post.reset()
        flt = GraspFilter(int(round(min_hold * FPS)), max_dist)
        rows, frames = [], []
        for step in range(N_STEPS):
            img = cam.frame(env)
            if gif_dir:
                frames.append(img)
            obs = {'observation.images.camera1': img, 'observation.state': robot_state(env)}
            act = predict_action(obs, policy, _W['device'], pre, post, use_amp=False, task=TASK,
                                 robot_type='jaco_sim')
            joint, grasp = unpack_action(act.squeeze(0).float().cpu().numpy())
            dist = float(np.linalg.norm(env.vertices() - env.tool_tip(), axis=1).min())
            grasp = flt(grasp, env.grasped is not None, dist, step)     # no stop cue or abort in this scene
            rows.append(env.blanket_step(joint, grasp))
        res = score_row(seed, 'smolvla', rows, info, fp, dict(wall_s=round(time.monotonic() - st, 1), min_hold_s=min_hold,
                        max_regrasp_dist_m=max_dist, ignored_releases=flt.ignored_releases, refused_grasps=flt.refused_grasps))
        if trace_dir:
            (Path(trace_dir) / f'trace_smolvla_{seed}.json').write_text(json.dumps(trace_episode(seed, 'smolvla', rows, fp), allow_nan=False))
        if gif_dir:
            np.savez_compressed(Path(gif_dir) / f'frames_{seed}.npz', frames=np.stack(frames))
        print(json.dumps(res), flush=True)
        return res
    finally:
        if cam is not None:
            cam.close()
        env.close()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--ckpt', required=True, help='.../checkpoints/<step>/pretrained_model')
    p.add_argument('--seeds', required=True)
    p.add_argument('--workers', type=int, default=3, choices=(1, 2, 3))
    p.add_argument('--frames', type=Path, help='save camera frames per scene (for a GIF)')
    p.add_argument('--trace', type=Path, help='directory for per-episode trace JSON')
    p.add_argument('--output', type=Path, required=True)
    p.add_argument('--min-hold', type=float, default=0.0, help='s; a release this soon after a grasp is ignored')
    p.add_argument('--max-regrasp-dist', type=float, help='m; a grasp farther than this from the cloth is refused')
    a = p.parse_args()
    if a.trace:
        a.trace.mkdir(parents=True, exist_ok=True)
    if a.output.exists():
        p.error('output already exists')
    if a.frames:
        a.frames.mkdir(parents=True, exist_ok=True)
    os.environ.setdefault('HF_HUB_OFFLINE', '1')
    st = time.monotonic()
    import multiprocessing as mp
    with ProcessPoolExecutor(max_workers=a.workers, mp_context=mp.get_context('spawn')) as ex:
        results = list(ex.map(run_one, [(s, a.ckpt, str(a.frames) if a.frames else None, str(a.trace) if a.trace else None,
                                         a.min_hold, a.max_regrasp_dist) for s in parse_seeds(a.seeds)]))
    with a.output.open('x') as f:
        json.dump(dict(ckpt=a.ckpt, n_action_steps=N_ACTION_STEPS, n_steps=N_STEPS, min_hold_s=a.min_hold,
                       max_regrasp_dist_m=a.max_regrasp_dist, results=results,
                       wall_s=round(time.monotonic() - st, 1)), f, indent=1, allow_nan=False)


if __name__ == '__main__':
    main()
