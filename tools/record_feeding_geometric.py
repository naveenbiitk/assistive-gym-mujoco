"""Render a successful held-out geometric FeedingPR2 run (GIF plus replay trace).

MUJOCO_GL=egl python -m tools.record_feeding_geometric --out feeding-pr2.gif
"""
import argparse
import csv
import hashlib
from pathlib import Path

import gymnasium as gym
import mujoco
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from assistive_mujoco.train_sb3 import RetryFailedReset, register_envs
from tools.feeding_geometric import FeedingPR2Controller, SUCCESS_PIECES

WIDTH, HEIGHT, HEADER, FOOTER = 520, 352, 62, 55
BG, TEXT, MUTED, TEAL = '#111923', '#F1F5F9', '#ABBAC9', '#65E6C4'


def font(size):
    try:
        return ImageFont.truetype('DejaVuSans.ttf', size)
    except OSError:
        return ImageFont.load_default(size=size)


def record(seed, path):
    register_envs('assistive_mujoco')
    env = RetryFailedReset(gym.make('assistive_mujoco/FeedingPR2-v0'), 10)
    frames, rows = [], []
    font_head, font_sub, font_meter = font(23), font(13), font(16)
    try:
        obs, _ = env.reset(seed=seed)
        start = hashlib.sha256(np.asarray(obs, dtype=np.float64).tobytes()).hexdigest()
        b = env.unwrapped
        controller = FeedingPR2Controller(b)
        m, d = b.sim.model, b.sim.data
        m.vis.global_.offwidth = max(m.vis.global_.offwidth, WIDTH)
        m.vis.global_.offheight = max(m.vis.global_.offheight, HEIGHT)
        cam = mujoco.MjvCamera()
        cam.lookat[:] = [-.30, -.29, 1.01]
        cam.distance = 2.65
        cam.azimuth = 125.
        cam.elevation = -13.
        first_success = None

        def frame(renderer, step, count):
            renderer.update_scene(d, camera=cam)
            view = Image.fromarray(renderer.render())
            im = Image.new('RGB', (WIDTH, HEADER + HEIGHT + FOOTER), BG)
            im.paste(view, (0, HEADER))
            draw = ImageDraw.Draw(im)
            draw.text((16, 8), 'FeedingPR2 | Assistive Gym', fill=TEXT, font=font_head)
            draw.text((17, 37), f'GEOMETRIC CONTROL   /   HELD-OUT SEED {seed}', fill=MUTED, font=font_sub)
            y = HEADER + HEIGHT + 8
            draw.text((16, y), f'FOOD DELIVERED  {count}/8', fill=TEAL if count >= 6 else TEXT, font=font_meter)
            draw.text((401, y + 1), f'{step*b.control_dt:4.1f} s sim', fill=MUTED, font=font_sub)
            for i in range(8):
                x = 17 + i*28
                draw.rounded_rectangle((x,y+25,x+22,y+32), 3, fill=TEAL if i < count else '#354354')
            draw.text((263, y + 22), 'SUCCESS' if count >= 6 else 'SUCCESS THRESHOLD: 6', fill=TEAL if count >= 6 else MUTED,
                      font=font_sub)
            frames.append(im)

        with mujoco.Renderer(m, height=HEIGHT, width=WIDTH) as renderer:
            frame(renderer, 0, 0)
            done = False
            while not done:
                _, r, term, trunc, info = env.step(controller.action())
                step, count = b.iteration, b.task_success
                force = info['total_force_on_human_newtons']
                rows.append((seed, step, count, info['task_success'], force, r, start))
                if first_success is None and count >= SUCCESS_PIECES:
                    first_success = step
                if (first_success is None or step <= first_success + 6) and (
                        step % 2 == 0 or step == first_success):
                    frame(renderer, step, count)
                done = term or trunc
        if first_success is None:
            raise RuntimeError(f'seed {seed} did not deliver {SUCCESS_PIECES} pieces')
    finally:
        env.close()
    # Use one palette across the clip so unchanged pixels stay compressible.
    palette = frames[len(frames) // 2].quantize(colors=112, method=Image.Quantize.MEDIANCUT)
    pix = [f.quantize(palette=palette, dither=Image.Dither.NONE) for f in frames]
    # The clip displays 2x simulation time; retain the completion frame briefly.
    durations = [100] * len(pix)
    durations[0], durations[-1] = 400, 1000
    pix[0].save(path, save_all=True, append_images=pix[1:], optimize=True, duration=durations,
                loop=0, disposal=1)
    with path.with_suffix('.csv').open('x', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(['seed','step','food','success','force_n','reward','start_sha256'])
        writer.writerows(rows)
    print(f'{path}: delivered {rows[-1][2]}/8, first success at step {first_success}, '
          f'peak contact force {max(r[4] for r in rows):.3f} N, GIF {path.stat().st_size} bytes')


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    p.add_argument('--seed', type=int, default=130002)
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args()
    if a.out.suffix.lower() != '.gif' or a.out.exists() or a.out.with_suffix('.csv').exists():
        p.error('choose a new .gif destination without an existing trace')
    record(a.seed, a.out)
