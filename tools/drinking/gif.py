"""The picture in RESULTS.md: the gym's own script beside the new way, the same person, 20 s played at twice the speed.

``MUJOCO_GL=egl python tools/drinking/gif.py --seed 600190 --out out.gif`` (``--stills 60,100,150`` for a quick look)
"""
import argparse

import mujoco
import numpy as np
from concurrent.futures import ProcessPoolExecutor
from PIL import Image, ImageDraw, ImageFont

from tools.drinking.episode import run
from tools.drinking.film import Camera

SIZE = (440, 400)
SKY = np.linspace((214, 228, 240), (243, 247, 250), SIZE[1])[:, None]


def font(size):
    import matplotlib
    return ImageFont.truetype(matplotlib.get_data_path() + '/fonts/ttf/DejaVuSans-Bold.ttf', size)


def colours(env):
    """A see-through cup and blue water; the physics does not read colours."""
    m = env.sim.model
    cup = {int(m.geom_bodyid[g]) for g in env.tool_geoms}
    for g in range(m.ngeom):
        body = int(m.geom_bodyid[g])
        if body in cup:
            m.geom_rgba[g] = (1.0, 0.8, 0.5, 0.25)
            m.geom_matid[g] = -1
        elif m.geom_type[g] == mujoco.mjtGeom.mjGEOM_SPHERE and m.geom_size[g][0] < 0.006:
            m.geom_rgba[g] = (0.0, 0.35, 1.0, 1.0)
        elif m.body_mocapid[body] == env.target_mocap:
            m.geom_rgba[g] = (0, 0, 0, 0)


def panel(job):
    kind, seed, every, title, view = job
    from tools.drinking.robot import Arm, env_class
    from tools.rl_teachers import DrinkingTeacher
    env = env_class('Jaco', 'round' if kind == 'old' else 'fingers')()
    shots, peak = [], [0.0]

    def make(e):
        colours(e)
        cam = Camera(e, size=SIZE, **view)
        depth = mujoco.Renderer(e.sim.model, SIZE[1], SIZE[0]); depth.enable_depth_rendering()
        make.tools = cam, depth
        return DrinkingTeacher(e).action if kind == 'old' else Arm(e)

    def on(e, k):
        if k % every:
            return
        cam, depth = make.tools
        cam.shoot()
        depth.update_scene(e.sim.data, cam.cam, cam.option)
        picture = cam.shots.pop().astype(float)
        nothing = depth.render() > 20
        picture[nothing] = np.broadcast_to(SKY, picture.shape)[nothing]
        image = Image.fromarray(picture.clip(0, 255).astype(np.uint8))
        draw = ImageDraw.Draw(image)
        draw.rectangle((0, 0, SIZE[0], 30), fill=(30, 41, 59))
        draw.text((10, 7), title, fill='white', font=font(14))
        draw.rectangle((0, SIZE[1] - 30, SIZE[0], SIZE[1]), fill=(30, 41, 59))
        draw.text((10, SIZE[1] - 23), '%4.1f s   drunk %d g, spilled %d g' % (0.1 * (k + 1), e.task_success, 64 - e.task_success - len(e.particles_in_play)), fill='white', font=font(14))
        shots.append(np.array(image))
    row = run(env, seed, make, on_step=on)
    return row, shots


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--seed', type=int, default=600190); p.add_argument('--out', required=True)
    p.add_argument('--stills'); p.add_argument('--every', type=int, default=2)
    p.add_argument('--azimuth', type=float, default=205); p.add_argument('--elevation', type=float, default=-6)
    p.add_argument('--distance', type=float, default=0.6)
    a = p.parse_args()
    view = dict(azimuth=a.azimuth, elevation=a.elevation, distance=a.distance)
    jobs = [('old', a.seed, a.every, "The gym's own script, round cup", view),
            ('new', a.seed, a.every, 'Now: slanted cup, sips, own fingers', view)]
    with ProcessPoolExecutor(2) as pool:
        (old, left), (new, right) = pool.map(panel, jobs)
    print(old); print(new)
    frames = [np.hstack([x, np.full((SIZE[1], 6, 3), 255, np.uint8), y]) for x, y in zip(left, right)]
    if a.stills:
        Image.fromarray(np.vstack([frames[int(k) // a.every] for k in a.stills.split(',')])).save(a.out)
    else:
        frames += [frames[-1]] * 12
        images = [Image.fromarray(f) for f in frames]
        palette = images[len(images) // 2].quantize(160, method=Image.Quantize.MEDIANCUT)
        images = [i.quantize(palette=palette, dither=Image.Dither.NONE) for i in images]
        images[0].save(a.out, save_all=True, append_images=images[1:], duration=100 * a.every // 2, loop=0, optimize=True)
