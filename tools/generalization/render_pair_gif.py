"""Side-by-side GIF: the scripted teacher on one seed, nominal body vs a held-out variant (PLAN.md conditions).

    MUJOCO_GL=egl python tools/generalization/render_pair_gif.py --pair DressingSawyer --seed 172000 \\
        --variant posture- --out tools/generalization/results/dressing-posture.gif
"""
import argparse
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))

import assistive_mujoco  # noqa: E402,F401
from assistive_mujoco.core.render import FrameRenderer  # noqa: E402
from tools.generalization import variants  # noqa: E402
from tools.generalization.run_split import CONDITIONS  # noqa: E402
from tools.rl_teachers import make_teacher  # noqa: E402

CAMERA = dict(lookat=(-0.15, -0.15, 0.95), distance=1.9, azimuth=120.0, elevation=-22.0)


def label(frame, text, size=18):
    im = Image.fromarray(frame).convert('RGB')
    w, h = im.size
    d = ImageDraw.Draw(im, 'RGBA')
    d.rectangle([0, h - 34, w, h], fill=(20, 20, 20, 190))
    try:
        font = ImageFont.truetype('DejaVuSans.ttf', size)
    except OSError:
        font = ImageFont.load_default()
    d.text((10, h - 30), text, fill=(255, 255, 255, 255), font=font)
    return np.asarray(im)


class Run:
    def __init__(self, pair, cond, seed, w, h):
        _, hs, rs, delta = cond
        self.name = cond[0]
        self.env = variants.make('assistive_mujoco/%s-v0' % pair, hs, rs, delta)
        self.env.reset(seed=seed)
        self.teacher = make_teacher(self.env.unwrapped)
        self.fr = FrameRenderer(w, h)
        cam = self.fr.camera
        cam.lookat[:] = CAMERA['lookat']
        cam.distance, cam.azimuth, cam.elevation = CAMERA['distance'], CAMERA['azimuth'], CAMERA['elevation']
        self.done, self.info, self.peak = False, {'task_success': 0}, 0.0

    def frame(self, step):
        sim = self.env.unwrapped.sim
        txt = '%s  step %d  peak %.0f N%s' % (self.name, step, self.peak,
                                              '  SUCCESS' if self.info.get('task_success') else '')
        return label(self.fr.render(sim.model, sim.data).copy(), txt)

    def step(self):
        if self.done:
            return
        _, _, term, trunc, self.info = self.env.step(np.clip(self.teacher.action(), -1, 1))
        self.peak = max(self.peak, float(self.info.get('total_force_on_human', 0.0)))
        self.done = term or trunc


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--pair', default='DressingSawyer')
    ap.add_argument('--seed', type=int, default=172000)
    ap.add_argument('--variant', default='posture-')
    ap.add_argument('--out', required=True)
    ap.add_argument('--every', type=int, default=2)
    a = ap.parse_args()
    held = {c[0]: c for c in CONDITIONS['heldout']}
    runs = [Run(a.pair, held['nominal'], a.seed, 480, 400), Run(a.pair, held[a.variant], a.seed, 480, 400)]
    frames = []
    for step in range(201):
        if step % a.every == 0 or step == 200:
            frames.append(Image.fromarray(np.concatenate([r.frame(step) for r in runs], axis=1)))
        for r in runs:
            r.step()
    frames[0].save(a.out, save_all=True, append_images=frames[1:], duration=100 * a.every, loop=0, optimize=True)
    print('wrote', a.out, len(frames), 'frames;', [(r.name, bool(r.info.get('task_success')), round(r.peak, 1))
                                                    for r in runs])


if __name__ == '__main__':
    main()
