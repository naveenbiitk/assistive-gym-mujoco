"""Render an annotated rollout GIF with held-out success rate for any task, robot, and RL policy.

    MUJOCO_GL=egl python tools/record_rl_gif.py --pair FeedingPR2 --model runs/.../model.zip \
        --algo ppo --method "BC+PPO" --success-rate 45/100 --out out.gif
"""
import os
os.environ.setdefault('MUJOCO_GL', 'egl')

import argparse
import csv
import hashlib
import json
from pathlib import Path
import sys

import gymnasium as gym
import mujoco
import numpy as np
from PIL import Image, ImageDraw, ImageFont

REPO = Path(__file__).resolve().parent.parent
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

import assistive_mujoco  # noqa: F401
from assistive_mujoco.train_sb3 import (  # noqa: E402
    RetryFailedReset, load_config, load_policy_for_eval, obs_normalizer, register_envs,
)
from tools.rl_teachers import make_teacher  # noqa: E402
from tools.rl_wrappers import HistoryObsWrapper  # noqa: E402

WIDTH, HEIGHT, HEADER, FOOTER = 540, 360, 66, 60
BG, TEXT, MUTED, TEAL, AMBER, BAR_BG = '#111923', '#F1F5F9', '#ABBAC9', '#65E6C4', '#FBBF24', '#354354'


def _font(size):
    for candidate in ('DejaVuSans-Bold.ttf', 'DejaVuSans.ttf'):
        try:
            return ImageFont.truetype(candidate, size)
        except OSError:
            pass
    try:
        return ImageFont.load_default(size=size)
    except TypeError:
        return ImageFont.load_default()


def _camera_for_pair(pair):
    cam = mujoco.MjvCamera()
    if pair == 'FeedingPR2':
        cam.lookat[:] = [-0.30, -0.29, 1.01]
        cam.distance, cam.azimuth, cam.elevation = 2.65, 125.0, -13.0
    elif pair.startswith(('BedBathing', 'ArmManipulation')):
        cam.lookat[:] = [0.0, 0.0, 0.78]
        cam.distance, cam.azimuth, cam.elevation = 2.95, 145.0, -30.0
    else:
        cam.lookat[:] = [-0.15, -0.15, 0.88]
        cam.distance, cam.azimuth, cam.elevation = 2.45, 115.0, -25.0
    return cam


def _progress_display(base, info):
    t = base.task_name
    if t == 'feeding':
        val, target = int(base.task_success), int(base.PARTICLE_COUNT * base.config('task_success_threshold'))
        return f'FOOD {val}/{base.PARTICLE_COUNT}', min(1.0, val / max(target, 1)), bool(info.get('task_success'))
    if t == 'drinking':
        val, target = int(base.task_success), int(base.PARTICLE_COUNT * base.config('task_success_threshold'))
        return f'WATER {val}/{base.PARTICLE_COUNT}', min(1.0, val / max(target, 1)), bool(info.get('task_success'))
    if t == 'bed_bathing':
        tot = max(int(getattr(base, 'total_target_count', 1)), 1)
        val = int(base.task_success)
        target = tot * base.config('task_success_threshold')
        return f'WIPED {val}/{tot}', min(1.0, val / max(target, 1e-6)), bool(info.get('task_success'))
    if t == 'dressing':
        val = float(base.task_success)
        target = float(base.config('task_success_threshold'))
        return f'SLEEVE {val:.2f}/{target:.2f} m', min(1.0, max(0.0, val) / max(target, 1e-6)), bool(info.get('task_success'))
    if t == 'scratch_itch':
        val = int(base.task_success)
        target = int(base.config('task_success_threshold'))
        return f'SCRATCHES {val}/{target}', min(1.0, val / max(target, 1)), bool(info.get('task_success'))
    if t == 'arm_manipulation':
        val = float(base.task_success)
        target = float(base.config('task_success_threshold'))
        # task_success is negative distance (target -0.70; closer to 0 is better)
        frac = float(np.clip((val + 2.0) / (target + 2.0), 0.0, 1.0)) if val != 0 else 0.0
        return f'ARM DIST {val:.2f}/{target:.2f} m', frac, bool(info.get('task_success'))
    return f'PROGRESS {base.task_success}', 0.0, bool(info.get('task_success'))


def _load_policy(model_dir, algo=None):
    model_dir = Path(model_dir)
    model_path = model_dir if model_dir.suffix == '.zip' else (model_dir / 'model.zip')
    cfg_path = model_path.parent / 'config.yaml'
    if cfg_path.exists():
        cfg = load_config(cfg_path)
    else:
        cfg = {'algo': algo or 'ppo', 'device': 'cpu', 'normalize': {'obs': (model_path.parent / 'vecnormalize.pkl').exists()}}
    model = load_policy_for_eval(cfg, str(model_path), device='cpu')
    normalize = obs_normalizer(cfg, str(model_path))
    return model, normalize, cfg


def _pick_seed_from_csv(eval_csv, fallback_seed):
    if eval_csv is None or not Path(eval_csv).exists():
        return fallback_seed
    rows = []
    with open(eval_csv, newline='') as f:
        for r in csv.DictReader(f):
            rows.append(r)
    if not rows:
        return fallback_seed
    # Prefer a successful episode with moderate/good return, else highest progress/return
    succ = [r for r in rows if int(float(r.get('task_success', r.get('success', 0)))) > 0]
    pool = succ if succ else rows
    pool.sort(key=lambda r: (float(r.get('task_progress', r.get('food', 0))), float(r.get('return', 0))), reverse=True)
    return int(pool[0]['seed'])


def record_gif(pair, out_path, model_dir=None, algo=None, method_label='RL Policy',
               success_rate_text=None, seed=100000, eval_csv=None, stride=2, max_steps=200):
    register_envs('assistive_mujoco')
    chosen_seed = _pick_seed_from_csv(eval_csv, seed)
    policy = normalize = teacher = None
    use_history = False
    if model_dir is not None:
        policy, normalize, cfg = _load_policy(model_dir, algo)
        use_history = bool(cfg.get('history_wrapper', False))
    env = RetryFailedReset(gym.make(f'assistive_mujoco/{pair}-v0'), 10)
    if use_history:
        env = HistoryObsWrapper(env)

    frames, rows = [], []
    font_head, font_sub, font_meter, font_small = _font(21), _font(13), _font(15), _font(12)
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    try:
        obs, info = env.reset(seed=chosen_seed)
        start_sha = hashlib.sha256(np.asarray(obs, dtype=np.float64).tobytes()).hexdigest()
        b = env.unwrapped
        if model_dir is None:
            teacher = make_teacher(b)
        m, d = b.sim.model, b.sim.data
        m.vis.global_.offwidth = max(m.vis.global_.offwidth, WIDTH)
        m.vis.global_.offheight = max(m.vis.global_.offheight, HEIGHT)
        m.vis.global_.fovy = 48.0
        m.vis.headlight.ambient[:] = 0.22
        m.vis.headlight.diffuse[:] = 0.35
        cam = _camera_for_pair(pair)

        peak_force = 0.0
        ep_return = 0.0
        ep_success = False
        first_success_step = None
        last_info = {'task_success': 0}

        def add_frame(renderer, step, cur_info, force_n):
            renderer.update_scene(d, camera=cam)
            view = Image.fromarray(renderer.render())
            im = Image.new('RGB', (WIDTH, HEADER + HEIGHT + FOOTER), BG)
            im.paste(view, (0, HEADER))
            draw = ImageDraw.Draw(im)

            # Header
            draw.text((14, 8), f'{pair} | Assistive Gym MuJoCo', fill=TEXT, font=font_head)
            sr_part = f'  •  SUCCESS RATE: {success_rate_text}' if success_rate_text else ''
            draw.text((15, 36), f'{method_label.upper()}{sr_part}  •  SEED {chosen_seed}',
                      fill=TEAL if success_rate_text and not success_rate_text.startswith('0/') else MUTED,
                      font=font_sub)

            # Footer
            y = HEADER + HEIGHT + 8
            label, frac, is_succ = _progress_display(b, cur_info)
            draw.text((14, y), label, fill=TEAL if is_succ else TEXT, font=font_meter)
            draw.text((255, y + 1), f'FORCE {force_n:4.1f} N (PEAK {peak_force:4.1f} N)', fill=MUTED, font=font_small)
            draw.text((462, y + 1), f'{step * b.control_dt:4.1f} s', fill=MUTED, font=font_small)

            bar_w = 240
            draw.rounded_rectangle((14, y + 26, 14 + bar_w, y + 36), 4, fill=BAR_BG)
            if frac > 0:
                draw.rounded_rectangle((14, y + 26, 14 + max(8, int(bar_w * frac)), y + 36), 4,
                                       fill=TEAL if is_succ else AMBER)
            badge = 'EPISODE: SUCCESS' if is_succ else 'EPISODE: IN PROGRESS'
            draw.text((270, y + 24), badge, fill=TEAL if is_succ else MUTED, font=font_sub)
            frames.append(im)

        with mujoco.Renderer(m, height=HEIGHT, width=WIDTH) as renderer:
            add_frame(renderer, 0, last_info, 0.0)
            for step in range(1, max_steps + 1):
                if policy is not None:
                    act, _ = policy.predict(normalize(obs), deterministic=True)
                else:
                    act = teacher.action()
                obs, reward, term, trunc, last_info = env.step(act)
                force_n = float(last_info.get('total_force_on_human_newtons', last_info.get('total_force_on_human', 0.0)))
                peak_force = max(peak_force, force_n)
                ep_return += float(reward)
                if last_info.get('task_success'):
                    ep_success = True
                    if first_success_step is None:
                        first_success_step = step
                rows.append((chosen_seed, step, float(b.task_success), int(bool(last_info.get('task_success'))),
                             force_n, float(reward), start_sha))
                if step % stride == 0 or step == first_success_step or term or trunc:
                    add_frame(renderer, step, last_info, force_n)
                if term or trunc:
                    break
    finally:
        env.close()

    palette = frames[len(frames) // 2].quantize(colors=128, method=Image.Quantize.MEDIANCUT)
    pix = [f.quantize(palette=palette, dither=Image.Dither.NONE) for f in frames]
    durations = [100] * len(pix)
    durations[0], durations[-1] = 400, 1200
    pix[0].save(out_path, save_all=True, append_images=pix[1:], optimize=True, duration=durations,
                loop=0, disposal=1)

    with out_path.with_suffix('.csv').open('w', newline='') as f:
        w = csv.writer(f)
        w.writerow(['seed', 'step', 'task_progress', 'task_success', 'force_n', 'reward', 'start_sha256'])
        w.writerows(rows)

    meta = {
        'pair': pair,
        'method': method_label,
        'success_rate': success_rate_text,
        'seed': chosen_seed,
        'episode_success': ep_success,
        'first_success_step': first_success_step,
        'final_progress': float(rows[-1][2]) if rows else 0.0,
        'return': ep_return,
        'peak_force_n': peak_force,
        'frames': len(frames),
        'gif_bytes': out_path.stat().st_size,
        'model': str(model_dir) if model_dir else None,
    }
    out_path.with_suffix('.json').write_text(json.dumps(meta, indent=2) + '\n')
    print(f'wrote {out_path} ({len(frames)} frames, {meta["gif_bytes"]} bytes, '
          f'ep_success={ep_success}, peak={peak_force:.2f} N)')
    return meta


def main():
    p = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    p.add_argument('--pair', required=True)
    p.add_argument('--model', default=None, help='Model folder or model.zip; uses geometric teacher if omitted')
    p.add_argument('--algo', default=None)
    p.add_argument('--method', default='RL Policy')
    p.add_argument('--success-rate', default=None, help='e.g. "45/100 (45.0%)"')
    p.add_argument('--seed', type=int, default=100000)
    p.add_argument('--eval-csv', default=None, help='Optional eval CSV to pick a representative episode seed')
    p.add_argument('--stride', type=int, default=2)
    p.add_argument('--out', required=True)
    a = p.parse_args()
    record_gif(a.pair, a.out, model_dir=a.model, algo=a.algo, method_label=a.method,
               success_rate_text=a.success_rate, seed=a.seed, eval_csv=a.eval_csv, stride=a.stride)


if __name__ == '__main__':
    main()
