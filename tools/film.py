"""Films a simulated run for the README: record it once, then choose lens, light and background without simulating again.

    take = Take(); take.add(model, data, focus_points, title, state, text) ...; take.save('runs/x')       # while the run goes on
    MUJOCO_GL=egl python tools/film.py out.gif --take runs/x --view 90,-12 [--take runs/y ...] [--width 480 --height 440]

The camera (40 degrees, a normal lens; ``env.render()`` has the original's 90) moves as close as it can while every focus point of
the whole run stays in the picture. Light and background are changed in a copy of the model for the pictures only.
"""
import argparse
import copy
import json
import os

import mujoco
import numpy as np
from PIL import Image, ImageDraw, ImageFont

FOVY, FILL, FINER = 40.0, 0.90, 2                      # lens; share of the picture the focus may fill; pictures are drawn this much larger and scaled down
SKY, FLOOR = (232, 239, 247), (0.80, 0.83, 0.86, 1.0)
BARS = dict(plain=(62, 72, 84), good=(28, 128, 60), bad=(176, 42, 42), ask=(32, 92, 176))


class Take:
    def __init__(self):
        self.model, self.rows, self.notes = None, [], []

    def add(self, model, data, focus, title, state, text):
        self.model = copy.copy(model) if self.model is None else self.model
        self.rows.append([np.array(x, dtype=float).copy() for x in (data.qpos, data.mocap_pos, data.mocap_quat, focus)])
        self.notes.append((title, state, text))

    def save(self, path):
        mujoco.mj_saveModel(self.model, path + '.mjb')
        np.savez_compressed(path + '.npz', **{k: np.stack([r[i] for r in self.rows]) for i, k in enumerate(('qpos', 'mocap_pos', 'mocap_quat', 'focus'))})
        with open(path + '.json', 'w') as f:
            json.dump(self.notes, f)


def framing(points, az, el, width, height, fill=FILL):
    """(lookat, distance) of the closest camera in this direction that keeps all points in the picture."""
    az, el = np.radians([az, el])
    f = np.array([np.cos(el) * np.cos(az), np.cos(el) * np.sin(az), np.sin(el)])
    right = np.array([np.sin(az), -np.cos(az), 0.0])
    up, t = np.cross(right, f), np.tan(np.radians(FOVY) / 2)
    look, dist = points.mean(axis=0), 3.0
    for _ in range(60):
        q = points - (look - dist * f)
        z = q @ f
        x, y = q @ right / z / (t * width / height), q @ up / z / t
        look = look + dist * t * (0.5 * (x.max() + x.min()) * width / height * right + 0.5 * (y.max() + y.min()) * up)
        dist *= float(np.clip(max(np.ptp(x), np.ptp(y)) / 2 / fill, 0.8, 1.25))
    return look, dist


def shoot(path, view, width, height, bar, light=1.0, fill=FILL):
    """The frames of one take from one direction, with title and text; also numbers to check them by."""
    m = mujoco.MjModel.from_binary_path(path + '.mjb')
    d, z = mujoco.MjData(m), np.load(path + '.npz')
    with open(path + '.json') as f:
        notes = json.load(f)
    W, H = width * FINER, (height - 2 * bar) * FINER
    m.vis.global_.fovy, m.vis.global_.offwidth, m.vis.global_.offheight = FOVY, W, H
    m.vis.quality.offsamples, m.vis.quality.shadowsize = 0, 4096       # sharp edges, so that the background can be told from the scene
    m.vis.headlight.ambient[:], m.vis.headlight.diffuse[:], m.vis.headlight.specular[:] = 0.62 * light, 0.42 * light, 0.05
    m.light_diffuse[:], m.light_specular[:] = 0.45 * light, 0.05
    floor = mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_GEOM, 'floor')
    if floor >= 0:
        m.geom_matid[floor], m.geom_rgba[floor] = -1, FLOOR
    cam = mujoco.MjvCamera()
    cam.type, (cam.azimuth, cam.elevation) = mujoco.mjtCamera.mjCAMERA_FREE, view
    cam.lookat[:], cam.distance = framing(z['focus'].reshape(-1, 3), *view, W, H, fill)
    r, font, out, look = mujoco.Renderer(m, H, W), ImageFont.truetype('DejaVuSans.ttf', int(bar * 0.62)), [], []
    for i, (title, state, text) in enumerate(notes):
        d.qpos[:], d.mocap_pos[:], d.mocap_quat[:] = z['qpos'][i], z['mocap_pos'][i], z['mocap_quat'][i]
        mujoco.mj_forward(m, d)
        r.update_scene(d, camera=cam)
        im = r.render().copy()
        r.enable_depth_rendering()
        r.update_scene(d, camera=cam)
        empty = r.render() > 0.98 * m.vis.map.zfar * m.stat.extent
        r.disable_depth_rendering()
        im[empty] = SKY
        look.append((im[~empty].mean(), im.mean(), (im.max(axis=2) < 40).mean(), (im.min(axis=2) > 250).mean()))
        page = Image.new('RGB', (width, height), BARS[state])
        page.paste(Image.fromarray(im).resize((width, height - 2 * bar), Image.LANCZOS), (0, bar))
        q = ImageDraw.Draw(page)
        q.rectangle([0, height - bar, width, height], fill=BARS['plain'])
        for y, words in ((0, title), (height - bar, text)):
            assert font.getlength(words) <= width - 12, 'too long for the picture: ' + words
            q.text((8, y + bar * 0.13), words, fill=(255, 255, 255), font=font)
        out.append(np.asarray(page))
    kinds, r_seg = {}, r
    r_seg.enable_segmentation_rendering()
    for i in (0, len(notes) // 2, len(notes) - 1):
        d.qpos[:], d.mocap_pos[:], d.mocap_quat[:] = z['qpos'][i], z['mocap_pos'][i], z['mocap_quat'][i]
        mujoco.mj_forward(m, d)
        r_seg.update_scene(d, camera=cam)
        seg = r_seg.render()
        ids, geom = seg[..., 0], seg[..., 1] == mujoco.mjtObj.mjOBJ_GEOM
        name = np.array([m.body(b).name.split('/')[0] or 'floor' for b in m.geom_bodyid] + ['?'])
        for k in ('human', 'robot', 'robot2'):
            kinds.setdefault(k, []).append(100 * float((geom & (name[np.where(geom, ids, -1)] == k)).mean()))
        kinds.setdefault('cloth', []).append(100 * float((seg[..., 1] == mujoco.mjtObj.mjOBJ_FLEX).mean()))
    print('  seen at the start, half way and at the end, % of the picture:', {k: [round(x) for x in v] for k, v in kinds.items() if max(v) > 0})
    r.close()
    a = np.mean(look, axis=0)
    print('%s from %s: camera %.2f m away | brightness of the scene %.0f, of the picture %.0f of 255 | nearly black %.1f %%, washed out %.1f %%' % (os.path.basename(path), view, cam.distance, *a[:2], 100 * a[2], 100 * a[3]))
    return out


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('out')
    a.add_argument('--take', action='append', required=True)
    a.add_argument('--view', action='append', required=True, help='azimuth,elevation; one for all takes, or several of one take')
    a.add_argument('--width', type=int, default=480)
    a.add_argument('--height', type=int, default=440)
    a.add_argument('--bar', type=int, default=30)
    a.add_argument('--light', type=float, default=1.0, help='less for a white bed')
    a.add_argument('--fill', type=float, default=FILL, help='less to see more of what is around')
    a.add_argument('--skip', type=int, default=1, help='show every n-th recorded frame')
    a.add_argument('--ms', type=int, default=120)
    a.add_argument('--colours', type=int, default=128)
    a = a.parse_args()
    views = [tuple(map(float, v.split(','))) for v in a.view]
    shots = [(t, v) for t in a.take for v in views] if len(a.take) == 1 else [(t, views[min(i, len(views) - 1)]) for i, t in enumerate(a.take)]
    sides = [shoot(t, v, a.width, a.height, a.bar, a.light, a.fill) for t, v in shots]
    n = max(map(len, sides))
    keep = sorted({*range(0, n, a.skip), n - 1})
    gap = np.full((a.height, 6, 3), 255, np.uint8)
    pages = [np.concatenate([x for s in sides for x in (gap, s[min(i, len(s) - 1)])][1:], axis=1) for i in keep]
    some = np.concatenate([pages[i] for i in np.linspace(0, len(pages) - 1, 6).astype(int)])
    palette = Image.fromarray(some).quantize(a.colours, method=Image.Quantize.MEDIANCUT)
    frames = [Image.fromarray(p).quantize(palette=palette, dither=Image.Dither.NONE) for p in pages]
    frames[0].save(a.out, save_all=True, append_images=frames[1:], duration=[a.ms] * (len(frames) - 1) + [2800], loop=0, optimize=False)
    print(a.out, frames[0].size, len(frames), 'frames, %.2f MB' % (os.path.getsize(a.out) / 1e6))


if __name__ == '__main__':
    main()
