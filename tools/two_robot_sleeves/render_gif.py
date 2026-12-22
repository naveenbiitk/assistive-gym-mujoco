"""MUJOCO_GL=egl python -m tools.two_robot_sleeves.render_gif --who sawyer+sawyer --person 3000 --bend 0 --out success.gif"""
import argparse

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from assistive_mujoco.core.render import FrameRenderer
from tools.two_robot_sleeves.run import FIELDS, episode
from tools.two_robot_sleeves.scene import SIDES

W, H = 480, 400


def main():
    a = argparse.ArgumentParser()
    a.add_argument('--who', required=True)
    a.add_argument('--person', type=int, required=True)
    a.add_argument('--bend', type=float, default=0.0)
    a.add_argument('--out', required=True)
    a = a.parse_args()
    font, frames, views = ImageFont.truetype('DejaVuSans.ttf', 15), [], []

    def watch(g, i):
        if i % 4:
            return
        if not views:
            for az, el, dist, look in ((90.0, -18.0, 2.6, (0.0, 0.0, 0.95)), (40.0, -25.0, 1.9, (0.0, 0.0, 0.95))):
                r = FrameRenderer(W, H)
                r.camera.lookat[:], r.camera.distance, r.camera.azimuth, r.camera.elevation = look, dist, az, el
                views.append(r)
        im = Image.fromarray(np.concatenate([v.render(g.env.sim.model, g.env.sim.data).copy() for v in views], axis=1)).convert('RGB')
        ok = {s: g.best[s] >= g.env.config('task_success_threshold') for s in SIDES}
        q, both = ImageDraw.Draw(im), all(ok.values())
        q.rectangle([0, 0, 2 * W, 28], fill=(25, 120, 45) if both else (165, 30, 30) if i == 200 else (40, 40, 40))
        q.text((8, 5), '%s   left arm: %s   right arm: %s   %.1f s   cloth on the person, peak %.0f N   robots on the person, peak %.0f N' % (
            a.who.replace('+', ' + '), *('dressed' if ok[s] else '...' for s in SIDES), i / 10, g.peak, g.touch['person']), fill=(255, 255, 255), font=font)
        frames.append(im)

    row = dict(zip(FIELDS, episode((a.who, a.bend, a.person), watch)))
    frames = [f.quantize(96) for f in frames]
    frames[0].save(a.out, save_all=True, append_images=frames[1:], duration=[160] * (len(frames) - 1) + [2500], loop=0, optimize=True)
    print(a.out, len(frames), 'frames', {k: row[k] for k in ('left', 'right', 'cloth_n', 'person_n', 'robots_n', 'error')})


if __name__ == '__main__':
    main()
