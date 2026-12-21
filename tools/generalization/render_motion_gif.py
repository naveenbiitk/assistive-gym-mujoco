"""Side-by-side GIF for the moving-person card: the scripted teacher on one seed, still person vs a moving person.

    MUJOCO_GL=egl python tools/generalization/render_motion_gif.py --pair DressingSawyer --seed 174000 \\
        --schedule move- --out tools/generalization/results/dressing-still-vs-move-minus.gif
"""
import argparse
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))

import assistive_mujoco  # noqa: E402,F401
from assistive_mujoco.core.render import FrameRenderer  # noqa: E402
from tools.generalization import motion  # noqa: E402
from tools.generalization.render_pair_gif import CAMERA, label  # noqa: E402
from tools.rl_teachers import make_teacher  # noqa: E402


class Run:
    def __init__(self, pair, schedule, seed, w, h):
        self.name = 'still person' if schedule == 'still' else 'person moves (%s)' % schedule
        self.env = motion.make('assistive_mujoco/%s-v0' % pair, schedule)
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
        return label(self.fr.render(sim.model, sim.data).copy(), txt, size=16)

    def step(self):
        if self.done:
            return
        _, _, term, trunc, self.info = self.env.step(np.clip(self.teacher.action(), -1, 1))
        self.peak = max(self.peak, float(self.info.get('total_force_on_human', 0.0)))
        self.done = term or trunc


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--pair', default='DressingSawyer')
    ap.add_argument('--seed', type=int, default=174000)
    ap.add_argument('--schedule', default='move-')
    ap.add_argument('--out', required=True)
    ap.add_argument('--every', type=int, default=2)
    a = ap.parse_args()
    runs = [Run(a.pair, 'still', a.seed, 400, 340), Run(a.pair, a.schedule, a.seed, 400, 340)]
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
