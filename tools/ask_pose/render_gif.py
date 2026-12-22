"""The old robot and the robot that asks for the arm, on the same person, side by side: the very runs of whole.py, only watched.

    MUJOCO_GL=egl python -m tools.ask_pose.render_gif --person 304000 --joints --out ask.gif
"""
import argparse

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from assistive_mujoco.core.render import FrameRenderer
from tools.ask_pose import whole
from tools.ask_pose.ask import Arm
from tools.dressing_path.ring import ring_up
from tools.generalization.render_pair_gif import CAMERA

W, H, EVERY = 460, 400, 3
GREY, GREEN, RED, BLUE = (40, 40, 40), (25, 120, 45), (165, 30, 30), (30, 80, 160)


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('--person', type=int, required=True)
    a.add_argument('--joints', action='store_true')
    a.add_argument('--out', required=True)
    a = a.parse_args()
    real, sides, font = whole.run, [], ImageFont.truetype('DejaVuSans.ttf', 16)
    names, end = ('OLD ROBOT', 'NEW ROBOT'), ', joints apart' if a.joints else ''

    def draw(fr, u, title, colour, text):
        im = Image.fromarray(fr.render(u.sim.model, u.sim.data).copy()).convert('RGB')
        q = ImageDraw.Draw(im)
        q.rectangle([0, 0, W, 28], fill=colour)
        q.rectangle([0, H - 26, W, H], fill=GREY)
        q.text((8, 4), title, fill=(255, 255, 255), font=font)
        q.text((8, H - 23), text, fill=(255, 255, 255), font=font)
        return im

    def watched(env, p, limit, *args, **kw):
        u, step, frames, seen = env.unwrapped, env.unwrapped.step, [], dict(peak=0.0, first=None, n=0)
        name, asks = names[len(sides)], args[1] > 0
        fr = FrameRenderer(W, H)
        fr.camera.lookat[:] = CAMERA['lookat']
        fr.camera.distance, fr.camera.azimuth, fr.camera.elevation = (CAMERA[k] for k in ('distance', 'azimuth', 'elevation'))

        def shot(last=False):
            now, up = Arm(u).angle(), ring_up(u)[0]
            seen['first'] = now if seen['first'] is None else seen['first']
            good = up >= 0.6 and seen['peak'] <= limit
            moving = asks and seen['n'] < 60 and now > seen['first'] + 2 and up <= 0
            title = name + (': DRESSED' if good else ': NOT DRESSED') if last or good else name + (': "please raise your arm"' if moving else '')
            text = 'sleeve %s    peak force %.0f N (limit %.0f)    %.0f s' % ('%.0f %% up' % (100 * up) if up > 0 else 'not up yet', seen['peak'], limit, seen['n'] / 10)
            frames.append(draw(fr, u, title, GREEN if good else RED if last else BLUE if moving else GREY, text))

        def look(action):
            if seen['n'] % EVERY == 0:
                shot()
            out = step(action)
            seen['n'], seen['peak'] = seen['n'] + 1, max(seen['peak'], float(out[-1]['total_force_on_human_newtons']))
            return out
        u.step = look
        try:
            row = real(env, p, limit, *args, **kw)
        finally:
            del u.step
        shot(last=True)
        sides.append(frames)
        return row
    whole.run = watched
    rows = whole.scene((a.person, [whole.OLD + end, whole.NEW + end], 'usual'))
    whole.run = real
    for r in rows:
        print(dict(zip(whole.FIELDS, r)))
    n = max(map(len, sides))
    frames = [Image.fromarray(np.concatenate([np.asarray(s[min(i, len(s) - 1)]) for s in sides], axis=1)).quantize(96) for i in range(n)]
    frames[0].save(a.out, save_all=True, append_images=frames[1:], duration=[150] * (n - 1) + [3000], loop=0, optimize=True)
    print(a.out, n, 'frames', [len(s) for s in sides])


if __name__ == '__main__':
    main()
