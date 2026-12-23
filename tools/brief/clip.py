"""A clip of the brief being put on, seen from in front and from behind (card 356).

    MUJOCO_GL=egl python -m tools.brief.clip --person 1 --out brief.gif
"""
import argparse

import mujoco
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from tools.brief.scene import draw
from tools.brief.taped import Outline, Taped, put_on, size_for

W, H = 400, 470
SAY = {'settle': 'the open brief lies on a table', 'take': 'the hands take front corners and tabs', 'lift': 'lift', 'carry': 'carry it to the person', 'lower beside the foot': 'lower it beside the foot',
       'leg up': 'the person lifts one foot', 'under the foot': 'slide it under the foot', 'past the foot': 'gather it and lift it past the foot', 'up between the legs': 'up between the legs',
       'up to the waist': 'up to the waist', 'up early': 'pull it up while the thighs are apart', 'leg down': 'the foot goes down', 'open': 'open it at the waist', 'up': 'lift until it feels snug', 'front on': 'front on', 'front snug': 'pull the front snug',
       'round right': 'right wing round the hip', 'snug right': 'pull until snug', 'press right': 'press the right tab on', 'let go right': 'let go', 'round left': 'left wing round the hip',
       'snug left': 'pull until snug', 'press left': 'press the left tab on', 'let go left': 'let go', 'let go of the front': 'let go of the front', 'stay on': 'it stays on by itself'}


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('--person', type=int, default=1)
    a.add_argument('--every', type=int, default=4, help='one picture for so many tenths of a second')
    a.add_argument('--out', required=True)
    a = a.parse_args()
    who = draw(a.person)
    who['apart'] = 3 + 0.6 * who['apart']
    s = Taped(who)
    s = Taped(who, size_for(Outline(s, s.hips[2] + 0.07).long / 2))
    m = s.m
    m.vis.global_.offwidth, m.vis.global_.offheight, m.vis.global_.fovy = W, H, 42
    m.vis.headlight.ambient[:], m.vis.headlight.diffuse[:], m.vis.headlight.specular[:] = 0.55, 0.45, 0.05
    m.vis.quality.shadowsize = 4096
    m.geom_rgba[s.floor] = [0.93, 0.94, 0.95, 1]
    for g in s.human:
        m.geom_rgba[g] = [0.55, 0.66, 0.76, 1]
    r, frames, seen, n, big = mujoco.Renderer(m, H, W), [], [], [0], [0.0]
    views = [('FRONT', 62.0, -8.0), ('BACK', -52.0, -8.0)]
    font, small = ImageFont.truetype('DejaVuSans-Bold.ttf', 17), ImageFont.truetype('DejaVuSans.ttf', 14)
    cam, where = mujoco.MjvCamera(), [None]

    def picture(s, last=False):
        d = s.d
        x = d.flexvert_xpos.mean(axis=0)
        aim = np.array([x[0] * 0.9, 0.05, np.clip(x[2], 0.42, 0.86)])
        where[0] = aim if where[0] is None else where[0] + 0.45 * (aim - where[0])
        both = []
        for name, az, el in views:
            cam.lookat[:], cam.distance, cam.azimuth, cam.elevation = where[0], 1.65, az, el
            r.update_scene(d, cam)
            r.scene.flags[mujoco.mjtRndFlag.mjRND_SKYBOX] = 0
            im = r.render().copy()
            im[(im == 0).all(axis=2)] = 246                             # nothing there: light grey, not black
            im = Image.fromarray(im)
            w = ImageDraw.Draw(im)
            w.text((W - 66, H - 26), name, fill=(70, 80, 90), font=small)
            both.append(np.asarray(im))
        im = Image.fromarray(np.concatenate(both, axis=1))
        w, f = ImageDraw.Draw(im), s.stage_peak.get(s.stage, dict(cloth=0, tab=0))
        big[0] = max(big[0], s.peak['cloth'] + s.peak['tab'])
        w.rectangle([0, 0, 2 * W, 34], fill=(25, 120, 45) if last else (45, 60, 80))
        w.text((12, 7), 'BRIEF ON, both tabs closed, it stays on' if last else SAY.get(s.stage, s.stage), fill=(255, 255, 255), font=font)
        w.text((2 * W - 352, 9), 'force on the person %.0f N (limit 10)   tabs %d+%d of 6' % (f['cloth'] + f['tab'] if not last else big[0], s.closed(0), s.closed(1)), fill=(255, 255, 255), font=small)
        frames.append(im)
        f3 = np.array([np.cos(np.radians(cam.azimuth)), np.sin(np.radians(cam.azimuth)), 0])
        side = np.cross(f3, [0, 0, 1])
        p = d.flexvert_xpos - where[0]
        far, t = cam.distance + p @ f3, np.tan(np.radians(m.vis.global_.fovy / 2))
        seen.append((float(np.abs((p @ side) / far / t * H / W).max()), float(np.abs(p[:, 2] / far / t).max()), float(im.convert('L').resize((1, 1)).getpixel((0, 0)))))

    def watch(s):
        n[0] += 1
        if n[0] % a.every == 0 and s.stage not in ('settle', 'take', 'lift'):
            picture(s)
    ok = put_on(s, {}, watch)
    if ok:
        picture(s, True)
    frames = [f.quantize(72, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE) for f in frames]
    frames[0].save(a.out, save_all=True, append_images=frames[1:], duration=[110] * (len(frames) - 1) + [3000], loop=0, optimize=True)
    seen = np.array(seen)
    print(a.out, len(frames), 'pictures, put on:', ok, getattr(s, 'why', ''), 'most %.1f N' % big[0], '| brief outside the picture (over 1) in', int(((seen[:, 0] > 1) | (seen[:, 1] > 1)).sum()), 'pictures, width and height used up to', seen[:, :2].max(axis=0).round(2).tolist(), '| brightness %.0f to %.0f of 255' % (seen[:, 2].min(), seen[:, 2].max()))


if __name__ == '__main__':
    main()
