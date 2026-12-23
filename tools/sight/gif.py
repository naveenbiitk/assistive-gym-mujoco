"""The picture in RESULTS.md: a person who turns the head. Left the robot that looks once, middle the one that keeps
looking, right what its depth camera sees and where it believes the face is.

``MUJOCO_GL=egl python tools/sight/gif.py --seed 800242 --out out.gif`` (``--stills 60,100,150`` for a quick look)
"""
import argparse
from concurrent.futures import ProcessPoolExecutor

import mujoco
import numpy as np
from PIL import Image, ImageDraw

from tools.drinking.episode import run
from tools.drinking.film import Camera
from tools.drinking.gif import colours, font
from tools.sight.camera import FOCAL, HEIGHT, WIDTH

SIZE = (380, 420)
SKY = np.linspace((214, 228, 240), (243, 247, 250), SIZE[1])[:, None]
DARK = (30, 41, 59)


def label(image, title, words):
    draw = ImageDraw.Draw(image)
    w, h = image.size
    draw.rectangle((0, 0, w, 30), fill=DARK)
    draw.text((10, 7), title, fill='white', font=font(14))
    draw.rectangle((0, h - 30, w, h), fill=DARK)
    draw.text((10, h - 23), words, fill='white', font=font(13))
    return np.array(image)


def depth_colours(z):
    """Near warm, far cool, no reading black."""
    import matplotlib
    c = matplotlib.colormaps['cividis_r'](np.clip((z - 0.35) / 0.75, 0, 1))[..., :3] * 255
    c[z <= 0] = 0
    return c.astype(np.uint8)


def what_it_sees(eyes, height=SIZE[1]):
    """The last depth picture, standing upright, with the head where the robot believes it is."""
    z, place, axes, _ = eyes.views[0]
    picture = depth_colours(np.where(z < 1.6, z, 0))
    f = eyes.finder
    spots = []
    if f.R is not None:
        v, n = f.v[f.bare] @ f.R.T + f.t, f.n[f.bare] @ f.R.T
        front = ((place - v) * n).sum(1) > 0
        c = (np.vstack([v[front][::3], f.mouth()]) - place) @ axes
        spots = np.column_stack([c[:, 0] / -c[:, 2] * FOCAL + WIDTH / 2, -c[:, 1] / -c[:, 2] * FOCAL + HEIGHT / 2])
    # the camera stands on its short side: its x axis points up in the room
    image = Image.fromarray(np.rot90(picture, 1))
    scale = height / image.height
    image = image.resize((int(image.width * scale), height), Image.Resampling.NEAREST)
    draw = ImageDraw.Draw(image)
    for k, (col, row) in enumerate(spots):
        x, y = row * scale, (WIDTH - col) * scale
        r = 6 if k == len(spots) - 1 else 0.8
        draw.ellipse((x - r, y - r, x + r, y + r), fill=(255, 40, 60) if r > 1 else (90, 255, 160))
    return image


def panel(job):
    way, seed, every, title, view = job
    from tools.sight.compare import WAYS
    from tools.sight.person import TurningGripEnv
    from tools.sight.robot import SeeingArm
    env = TurningGripEnv()
    env.EPISODE_STEPS = 300
    shots, sees, made = [], [], []

    def make(e):
        cam = Camera(e, size=SIZE, **view)
        depth = mujoco.Renderer(e.sim.model, SIZE[1], SIZE[0]); depth.enable_depth_rendering()
        made.extend([cam, depth, SeeingArm(e, **WAYS[way][1])])
        return made[2]

    def on(e, k):
        if k % every:
            return
        cam, depth, arm = made
        m = e.sim.model
        before = m.geom_rgba.copy(), m.geom_matid.copy()       # the robot's own camera must not see these colours
        colours(e)
        cam.shoot()
        depth.update_scene(e.sim.data, cam.cam, cam.option)
        nothing = depth.render() > 20
        m.geom_rgba[:], m.geom_matid[:] = before
        picture = cam.shots.pop().astype(float)
        picture[nothing] = np.broadcast_to(SKY, picture.shape)[nothing]
        spilt = 64 - e.task_success - len(e.particles_in_play)
        shots.append(label(Image.fromarray(picture.clip(0, 255).astype(np.uint8)), title,
                           '%4.1f s   drunk %d g, spilled %d g' % (0.1 * (k + 1), e.task_success, spilt)))
        if arm.eyes.pictures:
            image = what_it_sees(arm.eyes)
            sees.append(label(image, 'What it sees', 'red: the mouth'))
        else:
            sees.append(label(Image.new('RGB', (int(HEIGHT * SIZE[1] / WIDTH), SIZE[1])), 'What it sees', ''))
    row = run(env, seed, make, on_step=on)
    return row, shots, sees


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--seed', type=int, required=True); p.add_argument('--out', required=True)
    p.add_argument('--stills'); p.add_argument('--every', type=int, default=2); p.add_argument('--until', type=int, default=300)
    p.add_argument('--azimuth', type=float, default=205); p.add_argument('--elevation', type=float, default=-6)
    p.add_argument('--distance', type=float, default=0.62)
    a = p.parse_args()
    view = dict(azimuth=a.azimuth, elevation=a.elevation, distance=a.distance)
    jobs = [('once', a.seed, a.every, 'Looks once', view), ('sight', a.seed, a.every, 'Keeps looking', view)]
    with ProcessPoolExecutor(2) as pool:
        (once, left, _), (now, middle, right) = pool.map(panel, jobs)
    print({k: once[k] for k in ('drunk', 'lost', 'force_peak', 'gulp')}); print({k: now[k] for k in ('drunk', 'lost', 'force_peak', 'gulp')})
    gap = np.full((SIZE[1], 6, 3), 255, np.uint8)
    frames = [np.hstack([x, gap, y, gap, z]) for x, y, z in zip(left, middle, right)][:a.until // a.every]
    if a.stills:
        Image.fromarray(np.vstack([frames[int(k) // a.every] for k in a.stills.split(',')])).save(a.out)
    else:
        frames += [frames[-1]] * 12
        images = [Image.fromarray(f) for f in frames]
        palette = images[len(images) // 2].quantize(200, method=Image.Quantize.MEDIANCUT)
        images = [i.quantize(palette=palette, dither=Image.Dither.NONE) for i in images]
        images[0].save(a.out, save_all=True, append_images=images[1:], duration=100 * a.every // 2, loop=0, optimize=True)
