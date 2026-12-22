"""Side-by-side GIF of the one-arm script and the two grips in one scene. MUJOCO_GL=egl python tools/blanket_two_grips/gif.py 9200 out.gif

Prints how many pixels of the last frame show the right forearm and hand (by segmentation), so that the picture can be checked by numbers.
"""
import json
import sys
from pathlib import Path

import mujoco
import numpy as np
from PIL import Image, ImageDraw

from two_grips import FIELDS, episode

SIZE, EVERY, SECONDS = (300, 300), 4, 25


def camera():
    cam = mujoco.MjvCamera()
    cam.type, cam.lookat[:], cam.distance, cam.azimuth, cam.elevation = mujoco.mjtCamera.mjCAMERA_FREE, (-0.2, -0.1, 0.85), 1.75, 70, -55
    return cam


def film(method, params, seed, title):
    out, own = [], {}

    def frame(env):
        if env.iteration % EVERY != 1:
            return
        if 'r' not in own:
            env.sim.model.vis.global_.fovy = 50
            own['r'] = mujoco.Renderer(env.sim.model, SIZE[1], SIZE[0])
        r = own['r']
        r.update_scene(env.sim.data, camera())
        im = Image.fromarray(r.render())
        ImageDraw.Draw(im).text((6, 4), '%s  %.0f s\nforearm uncovered %.0f %%, rest %.0f %%' % (title, env.iteration / 10, 100 * env.exposed[0], 100 * env.exposed[1]), fill=(255, 255, 0))
        out.append(im)
        if env.iteration + EVERY <= env.EPISODE_STEPS:
            return
        r.enable_segmentation_rendering()
        r.update_scene(env.sim.data, camera())
        s = r.render()
        r.disable_segmentation_rendering()
        geom = np.where(s[:, :, 1] == mujoco.mjtObj.mjOBJ_GEOM, s[:, :, 0], -1)
        own['arm'] = int(np.isin(geom, np.flatnonzero(env.is_arm)).sum())
    row = dict(zip(FIELDS, episode((method, params, seed, SECONDS * 10), frame)))
    print(title, {k: row[k] for k in ('target', 'rest', 'success', 'error')}, 'frames', len(out), 'arm pixels in the last frame', own.get('arm'))
    own['r'].close()
    return out


seed, path = int(sys.argv[1]), Path(sys.argv[2])
two = json.loads(Path(__file__).with_name('path.json').read_text())['paths']['two']['params']
both = []
for method, params, title in (('script', None, 'one-arm script'), ('two', two, 'two ideal grips')):
    kept = path.with_suffix('.%s.npy' % method)            # each half is kept, so that a stopped run goes on
    if not kept.exists():
        np.save(kept, np.stack([np.asarray(im) for im in film(method, params, seed, title)]))
    both.append(np.load(kept))
frames = [Image.fromarray(np.concatenate((a, np.zeros((SIZE[1], 4, 3), np.uint8), b), axis=1)).quantize(96) for a, b in zip(*both)]
frames[0].save(path, save_all=True, append_images=frames[1:], duration=[130] * (len(frames) - 1) + [1500], loop=0, optimize=True)
print(path, path.stat().st_size, 'bytes')
