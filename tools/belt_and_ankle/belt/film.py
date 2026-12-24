import sys
import mujoco, numpy as np
from PIL import Image, ImageDraw, ImageFont


class Film:
    def __init__(self, cam, size=(720, 540), every=3):
        self.cam, self.size, self.every, self.n, self.ren, self.frames = cam, size, every, 0, None, []

    def __call__(self, s, text=None, force=False):
        self.n += 1
        if (self.n - 1) % self.every and not force:
            return
        if self.ren is None:
            self.ren = mujoco.Renderer(s.m, 810, 1080)
        c = mujoco.MjvCamera()
        c.lookat[:], c.distance, c.azimuth, c.elevation = self.cam if not callable(self.cam) else self.cam(s)
        self.ren.update_scene(s.d, camera=c)
        im = Image.fromarray(self.ren.render()).resize(self.size, Image.LANCZOS)
        dr = ImageDraw.Draw(im)
        dr.rectangle((0, 0, self.size[0], 34), fill=(255, 255, 255))
        dr.text((10, 6), text(s) if callable(text) else text or '%s' % s.stage, font=ImageFont.load_default(size=19), fill=(25, 25, 30))
        self.frames.append(im)

    def save(self, path, ms=90, colors=128):
        pal = self.frames[len(self.frames) // 2].quantize(colors)
        f = [x.quantize(colors, palette=pal, dither=0) for x in self.frames]
        f[0].save(path, save_all=True, append_images=f[1:], duration=[ms] * (len(f) - 1) + [1500], loop=0, optimize=True)


def sheet(frames, path, n=9, cols=3):
    ks = np.linspace(0, len(frames) - 1, n).astype(int)
    W, H = frames[0].size
    S = Image.new('RGB', (cols * W * 2 // 3, -(-n // cols) * H * 2 // 3))
    for q, k in enumerate(ks):
        S.paste(frames[k].convert('RGB').resize((W * 2 // 3, H * 2 // 3)), (q % cols * W * 2 // 3, q // cols * H * 2 // 3))
    S.save(path)
