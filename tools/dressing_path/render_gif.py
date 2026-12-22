"""Old path against the bend-aware one on the same person, side by side.

    MUJOCO_GL=egl python -m tools.dressing_path.render_gif --cond posture- --robot Sawyer --seed 186001 --out bent.gif
"""
import argparse

import numpy as np
from PIL import Image, ImageDraw, ImageFont

import assistive_mujoco  # noqa: F401
from assistive_mujoco.core.render import FrameRenderer
from tools.dressing_path import run as R
from tools.dressing_path.teacher import PATHS, PathTeacher, bend
from tools.generalization import motion, variants
from tools.generalization.render_pair_gif import CAMERA, label

W, H = 460, 400


class Side:
    def __init__(self, title, path, a):
        name = 'assistive_mujoco/Dressing%s-v0' % a.robot
        self.env = motion.make(name, 'move-') if R.CONDS[a.cond] is None else variants.make(name, *R.CONDS[a.cond][1:])
        self.env.reset(seed=a.seed)
        self.u, self.title, self.peak, self.won, self.info = self.env.unwrapped, title, 0.0, None, {'task_success': 0}
        self.teacher, self.fr = PathTeacher(self.u, **PATHS[path]), FrameRenderer(W, H)
        self.fr.camera.lookat[:] = CAMERA['lookat']
        self.fr.camera.distance, self.fr.camera.azimuth, self.fr.camera.elevation = (CAMERA[k] for k in ('distance', 'azimuth', 'elevation'))

    def frame(self, step, last):
        d = self.u.sim.data
        angle = bend(*(d.xpos[i] for i in (self.u.shoulder_id, self.u.elbow_id, self.u.wrist_id)))
        im = label(self.fr.render(self.u.sim.model, d).copy(), '%.1f s    elbow %.0f deg    peak force %.0f N' % (step / 10, angle, self.peak), size=15)
        text, colour = (self.title + ': DRESSED', (25, 120, 45)) if self.won is not None else (self.title + ': NOT DRESSED', (165, 30, 30)) if last else (self.title, (40, 40, 40))
        im = Image.fromarray(im)
        draw = ImageDraw.Draw(im)
        draw.rectangle([0, 0, W, 32], fill=colour)
        draw.text((10, 6), text, fill=(255, 255, 255), font=ImageFont.truetype('DejaVuSans.ttf', 17))
        return np.asarray(im)

    def step(self, i):
        self.info = self.env.step(np.clip(self.teacher.action(), -1, 1))[-1]
        self.peak = max(self.peak, self.info['total_force_on_human_newtons'])
        if self.won is None and self.info['task_success']:
            self.won = i + 1

    def in_view(self):
        """Where shoulder, elbow, wrist and sleeve fall in the picture, 0 to 1 from the left and the top."""
        c, m = self.fr.camera, self.u.sim.model
        az, el = np.radians([c.azimuth, c.elevation])
        f = np.array([np.cos(el) * np.cos(az), np.cos(el) * np.sin(az), np.sin(el)])
        right = np.cross(f, [0, 0, 1])
        right /= np.linalg.norm(right)
        up, eye, t = np.cross(right, f), c.lookat - c.distance * f, np.tan(np.radians(m.vis.global_.fovy) / 2)
        p = np.array([*(self.u.sim.data.xpos[i] for i in (self.u.shoulder_id, self.u.elbow_id, self.u.wrist_id)), self.u.sleeve.positions().mean(0)]) - eye
        return np.round(np.c_[0.5 + (p @ right) / (p @ f) / t / 2 * H / W, 0.5 - (p @ up) / (p @ f) / t / 2], 2).tolist()


def main():
    a = argparse.ArgumentParser()
    a.add_argument('--cond', default='posture-')
    a.add_argument('--robot', default='Sawyer')
    a.add_argument('--seed', type=int, default=186001)
    a.add_argument('--out', required=True)
    a = a.parse_args()
    sides, frames = [Side('OLD PATH', 'old', a), Side('NEW PATH', 'adaptive', a)], []
    print('in view at the start', sides[1].in_view())
    for i in range(201):
        if i % 2 == 0:
            frames.append(Image.fromarray(np.concatenate([s.frame(i, i == 200) for s in sides], axis=1)))
        if i < 200:
            for s in sides:
                s.step(i)
    print('in view at the end', sides[1].in_view())
    frames[0].save(a.out, save_all=True, append_images=frames[1:], duration=[100] * (len(frames) - 1) + [2500], loop=0, optimize=True)
    print(a.out, len(frames), 'frames', [(s.title, 'dressed at step %s' % s.won, int(s.info['task_success']), round(s.peak, 3)) for s in sides])


if __name__ == '__main__':
    main()
