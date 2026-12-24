"""MUJOCO_GL=egl python -m tools.two_arm_gown.render_gif --person 1003 --out gown.gif      two hands put both arms into the gown"""
import argparse

import mujoco
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from assistive_mujoco.core.render import FrameRenderer
from tools.two_arm_gown.gown import SIDES, Gown

W, H = 620, 480


def main():
    a = argparse.ArgumentParser()
    a.add_argument('--person', type=int, required=True)
    a.add_argument('--front', type=int, default=10)
    a.add_argument('--bend', type=float, default=0.0)
    a.add_argument('--out', required=True)
    a = a.parse_args()
    g = Gown(a.bend, a.front, 0, a.person if a.person >= 1000 else None)
    g.reset(a.person)
    m, d = g.env.sim.model, g.env.sim.data
    m.geom_rgba[list(g.env.robot_geoms), 3] = 0
    for b in range(m.nbody):                      # the parked robot plays no part
        if m.body(b).name.startswith('robot/'):
            m.geom_rgba[m.geom_bodyid == b, 3] = 0
    if a.front:
        m.flex_rgba[g.flexes[2]] = (0.55, 0.75, 0.9, 0.55)
    views, font = [], ImageFont.truetype('DejaVuSans.ttf', 17)
    for az, el, dist, look in ((90.0, -18.0, 1.75, (0.0, -0.1, 0.88)), (35.0, -20.0, 1.6, (0.0, -0.1, 0.88))):
        r = FrameRenderer(W, H)
        r.camera.lookat[:], r.camera.distance, r.camera.azimuth, r.camera.elevation = look, dist, az, el
        views.append(r)
    frames, done = [], dict.fromkeys(SIDES, False)
    for i in range(201):
        if i % 2 == 0:
            im = Image.fromarray(np.concatenate([v.render(m, d).copy() for v in views], axis=1)).convert('RGB')
            q, both = ImageDraw.Draw(im), all(done.values())
            q.rectangle([0, 0, 2 * W, 32], fill=(25, 120, 45) if both else (165, 30, 30) if i == 200 else (40, 40, 40))
            text = 'BOTH ARMS DRESSED' if both else 'left arm: %s    right arm: %s' % tuple('dressed' if done[s] else '...' for s in SIDES)
            q.text((10, 6), '%s    %.1f s    peak force %.0f N' % (text, i / 10, g.peak), fill=(255, 255, 255), font=font)
            frames.append(im)
        if i < 200:
            done = g.step('adaptive')
    frames[0].save(a.out, save_all=True, append_images=frames[1:], duration=[100] * (len(frames) - 1) + [2500], loop=0, optimize=True)
    print(a.out, len(frames), 'frames', done, 'peak %.2f' % g.peak)


if __name__ == '__main__':
    main()
