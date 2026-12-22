"""MUJOCO_GL=egl python -m tools.one_robot_sleeves.render_gif --person 3000 --bend 0 --out baxter.gif"""
import argparse

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from assistive_mujoco.core.render import FrameRenderer
from tools.one_robot_sleeves.run import FIELDS, SIDES, episode

W, H, EVERY = 480, 440, 3
VIEWS = ((90.0, -14.0, 2.35, (0.0, 0.15, 1.0)), (150.0, -20.0, 2.35, (0.0, 0.15, 1.0)))


def main():
    a = argparse.ArgumentParser()
    a.add_argument('--person', type=int, required=True)
    a.add_argument('--bend', type=float, default=0.0)
    a.add_argument('--out', required=True)
    a = a.parse_args()
    font, frames, views, seen = ImageFont.truetype('DejaVuSans.ttf', 15), [], [], []

    def inside(g):
        """Largest share of the half picture that hands, sleeves and the robot's own points need, per view."""
        d, m = g.env.sim.data, g.env.sim.model
        p = np.vstack([d.geom_xpos[[x for x in g.env.robot.geoms if g.kinds[x] in (3, 4)]], *(g.sleeves[s].positions().reshape(-1, 3) for s in SIDES), *(g.hands[s] for s in SIDES)])
        out = []
        for az, el, dist, look in VIEWS:
            az, el = np.radians(az), np.radians(el)
            f = np.array([np.cos(az) * np.cos(el), np.sin(az) * np.cos(el), np.sin(el)])
            r = np.array([np.sin(az), -np.cos(az), 0])
            q = p - (np.array(look) - dist * f)
            z, t = q @ f, np.tan(np.radians(m.vis.global_.fovy) / 2)
            out.append(round(float(max(np.abs(q @ r / z).max() / (t * W / H), np.abs(q @ np.cross(r, f) / z).max() / t)), 2))
        return out

    def watch(g, i, now):
        if i % EVERY and i != 200:
            return
        if not views:
            for az, el, dist, look in VIEWS:
                r = FrameRenderer(W, H)
                r.camera.lookat[:], r.camera.distance, r.camera.azimuth, r.camera.elevation = look, dist, az, el
                views.append(r)
        seen.append(inside(g))
        im = Image.fromarray(np.concatenate([v.render(g.env.sim.model, g.env.sim.data).copy() for v in views], axis=1)).convert('RGB')
        q, both = ImageDraw.Draw(im), all(now[s][1] for s in SIDES)
        q.rectangle([0, 0, 2 * W, 28], fill=(25, 120, 45) if both else (165, 30, 30) if i == 200 else (40, 40, 40))
        text = lambda s: '%s sleeve: %s' % (s, 'on, %.0f %% up' % (100 * now[s][2]) if now[s][2] > 0 else '...')      # noqa: E731
        q.text((8, 5), 'One Baxter, both arms    %s    %s    %.0f s    cloth force, peak %.0f N' % (text('left'), text('right'), i / 10, g.peak), fill=(255, 255, 255), font=font)
        frames.append(im)

    row = dict(zip(FIELDS, episode((a.person, a.bend), watch)))
    print(row)
    print('largest share of the half picture used, per view:', np.max(seen, axis=0), '| picture changes from first to last frame:', round(float(np.abs(np.asarray(frames[0], int) - np.asarray(frames[-1], int)).mean()), 2))
    f = [x.quantize(96) for x in frames]
    f[0].save(a.out, save_all=True, append_images=f[1:], duration=[150] * (len(f) - 1) + [3000], loop=0, optimize=True)
    print(a.out, len(f), 'frames')


if __name__ == '__main__':
    main()
