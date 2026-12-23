"""The moving pictures in RESULTS.md: the robot feeds several people by sight, seen from close by.

``python -m tools.feed_faces.gif --seeds 1210001,1210002 --out out.gif`` (``--stills 7,9,12`` for a quick look, seconds)
"""
import argparse
import os
from concurrent.futures import ProcessPoolExecutor

os.environ.setdefault('MUJOCO_GL', 'egl')
os.environ.setdefault('OMP_NUM_THREADS', '1')
os.environ.setdefault('ASSISTIVE_BODY', 'real')

import mujoco
import numpy as np
from PIL import Image, ImageDraw

from tools.drinking.film import light_up
from tools.drinking.gif import font
from tools.feed_faces.bite import Way
from tools.feed_faces.robot import with_robot
from tools.feed_faces.run import SOFT

DARK, SKY = (30, 41, 59), ((214, 228, 240), (243, 247, 250))


def view(env, azimuth, distance, up=0.0, elevation=-8.0, back=0.0):
    """A camera that looks at the mouth from ``azimuth`` degrees beside the way the face looks."""
    d = env.sim.data
    R = d.xmat[env.head_id].reshape(3, 3)
    out = np.degrees(np.arctan2(-R[1, 1], -R[0, 1]))
    cam = mujoco.MjvCamera()
    cam.type = mujoco.mjtCamera.mjCAMERA_FREE
    cam.lookat[:] = env.target_pos + [0, 0, up] + back * R[:, 1]
    cam.azimuth, cam.elevation, cam.distance = out + 180 + azimuth, elevation, distance
    return cam


class Film:
    def __init__(self, env, size, cam):
        self.env, self.size, self.cam = env, size, cam
        m = env.sim.model
        self.light = m.vis.headlight.ambient.copy(), m.vis.headlight.diffuse.copy(), m.vis.headlight.specular.copy()
        light_up(m)
        m.vis.quality.shadowsize = 8192
        self.now = m.vis.headlight.ambient.copy(), m.vis.headlight.diffuse.copy(), m.vis.headlight.specular.copy()
        self.colour, self.depth = mujoco.Renderer(m, size[1], size[0]), mujoco.Renderer(m, size[1], size[0])
        self.depth.enable_depth_rendering()
        self.option = mujoco.MjvOption()
        self.option.geomgroup[:] = [1, 1, 1, 0, 0, 0]
        self.option.sitegroup[:] = 0
        self.sky = np.linspace(*SKY, size[1])[:, None]
        self.food = [int(g) for g in env.particles.geoms]

    def shoot(self):
        m = self.env.sim.model
        before = m.geom_rgba.copy(), m.geom_matid.copy()
        m.geom_rgba[self.food], m.geom_matid[self.food] = (0.95, 0.45, 0.10, 1), -1
        self.colour.update_scene(self.env.sim.data, self.cam, self.option)
        picture = self.colour.render().astype(float)
        self.depth.update_scene(self.env.sim.data, self.cam, self.option)
        nothing = self.depth.render() > 20
        m.geom_rgba[:], m.geom_matid[:] = before
        picture[nothing] = np.broadcast_to(self.sky, picture.shape)[nothing]
        return Image.fromarray(picture.clip(0, 255).astype(np.uint8))


def label(image, words, top=False):
    draw, (w, h) = ImageDraw.Draw(image), image.size
    y = 0 if top else h - 24
    draw.rectangle((0, y, w, y + 24), fill=DARK)
    draw.text((8, y + 4), words, fill='white', font=font(13))
    return image


def one(job):
    seed, size, views, every, knows = job
    shots, films = [[] for _ in views], []

    def on(env, arm):
        if not films:
            films.extend(Film(env, size, view(env, **v)) for v in views)
        if env.iteration % every == 0:
            t = env.iteration * env.control_dt
            for f, s in zip(films, shots):
                s.append(label(f.shoot(), '%4.1f s   in the mouth: %d of 8' % (t, env.task_success)))
    row = with_robot('Jaco', seed, Way(), spoon=SOFT, knows=knows, on_step=on)
    return row, [[np.array(i) for i in s] for s in shots]


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--seeds', required=True); p.add_argument('--out', required=True); p.add_argument('--stills'); p.add_argument('--keep'); p.add_argument('--knows', default='sight')
    p.add_argument('--every', type=int, default=2); p.add_argument('--across', type=int, default=3); p.add_argument('--size', type=int, default=260)
    p.add_argument('--wide', type=int, default=0, help='n: also one wide picture of the n-th person')
    p.add_argument('--wide-azimuth', type=float, default=35); p.add_argument('--azimuth', type=float, default=55); p.add_argument('--distance', type=float, default=0.33); p.add_argument('--elevation', type=float, default=-4)
    p.add_argument('--start', type=float, default=0.0)
    a = p.parse_args()
    seeds = [int(s) for s in a.seeds.split(',')]
    near = dict(azimuth=a.azimuth, distance=a.distance, elevation=a.elevation, up=0.012, back=0.01)
    jobs = [(s, (a.size, a.size), [near], a.every, a.knows) for s in seeds]
    if a.wide:
        rows = -(-len(seeds) // a.across)
        jobs.append((seeds[a.wide - 1], (a.size * rows, a.size * rows), [dict(azimuth=a.wide_azimuth, distance=1.15, elevation=-10, up=-0.09, back=-0.10)], a.every, a.knows))
    with ProcessPoolExecutor(4) as pool:
        done = list(pool.map(one, jobs))
    for row, _ in done[:len(seeds)]:
        print({k: row[k] for k in ('seed', 'kind', 'impairment', 'eaten', 'good', 'force', 'ended', 'seconds')})
    n = max(len(s[0]) for _, s in done)
    first = int(a.start / (0.1 * a.every))
    films = [s[0] + [s[0][-1]] * (n - len(s[0])) for _, s in done]
    frames = []
    for k in range(first, n):
        rows = [np.hstack([f[k] for f in films[i:i + a.across]]) for i in range(0, len(seeds), a.across)]
        frame = np.vstack(rows)
        frames.append(np.hstack([films[-1][k], frame]) if a.wide else frame)
    if a.keep:
        np.savez_compressed(a.keep, frames=np.array(frames))
    if a.stills:
        Image.fromarray(np.vstack([frames[int(float(t) / (0.1 * a.every)) - first] for t in a.stills.split(',')])).save(a.out)
    else:
        images = [Image.fromarray(f) for f in frames + [frames[-1]] * 8]
        sample = np.vstack([np.array(images[int(k)])[::2, ::2] for k in np.linspace(0, len(images) - 1, 6)])
        small = [np.array(c) * f for c in ((242, 115, 26), (190, 95, 90), (120, 35, 35), (240, 235, 215)) for f in (0.55, 0.75, 0.95)]      # food, lips, mouth and teeth
        strip = np.repeat(np.repeat(np.array(small)[None], sample.shape[1] // len(small) + 1, 1), sample.shape[0] // 6, 0)[:, :sample.shape[1]]      # are small, but keep their colours
        palette = Image.fromarray(np.vstack([sample, strip.clip(0, 255).astype(np.uint8)])).quantize(250, method=Image.Quantize.MEDIANCUT)
        images = [i.quantize(palette=palette, dither=Image.Dither.NONE) for i in images]
        images[0].save(a.out, save_all=True, append_images=images[1:], duration=100 * a.every // 2, loop=0, optimize=True)
