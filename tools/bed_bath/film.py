"""Films one washing: python film.py out.gif [person] [both|robots|hands|lying]. Skin that still has to be washed is shown brown, half washed yellow, washed blue."""
import os
import sys

import mujoco
import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))]

import hook  # noqa: E402
import scene  # noqa: E402
from scene import WIPES  # noqa: E402

COLOR = np.array([[0.42, 0.25, 0.12, 1], [0.72, 0.52, 0.22, 1], [0.93, 0.80, 0.42, 1], [0.35, 0.72, 0.98, 1]])


def font(size):
    for p in ('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 'DejaVuSans.ttf'):
        try:
            return ImageFont.truetype(p, size)
        except OSError:
            pass
    return ImageFont.load_default(size)


class Film:
    """The camera goes slowly round the arm, so that its underside is seen too."""

    def __init__(self, b, size=(560, 420), look=(-0.50, 0.33, 0.97), far=1.25, azimuth=(135, 235), elevation=-28, every=1.4, seconds=205.0, title=''):
        self.r = mujoco.Renderer(b.m, size[1], size[0], max_geom=6000)
        self.r.scene.flags[mujoco.mjtRndFlag.mjRND_SHADOW] = 0
        self.cam = mujoco.MjvCamera()
        self.cam.lookat[:], self.cam.distance, self.cam.elevation = look, far, elevation
        self.opt = mujoco.MjvOption()
        self.opt.geomgroup[:] = [1, 1, 1, 0, 0, 0]
        for g in range(b.m.ngeom):                                     # lighter robots, so that their shape is seen
            if b.m.geom_matid[g] >= 0 and b.m.geom(g).name == '':
                m = b.m.geom_matid[g]
                if b.m.mat_rgba[m][:3].max() < 0.5:
                    b.m.mat_rgba[m][:3] = 0.78
        self.azimuth, self.every, self.seconds, self.title = azimuth, every, seconds, title
        self.last, self.frames, self.stages, self.most = -9.0, [], [], 0.0

    def shot(self, b):
        self.cam.azimuth = np.interp(b.d.time / self.seconds, [0.1, 0.9], self.azimuth)
        self.r.update_scene(b.d, self.cam, self.opt)
        s, X = self.r.scene, b.skin_now()
        w = np.minimum(b.wipes + b.counts_now(), WIPES)
        for x, k in zip(X, w):
            if s.ngeom >= s.maxgeom:
                break
            mujoco.mjv_initGeom(s.geoms[s.ngeom], mujoco.mjtGeom.mjGEOM_SPHERE, np.array([0.0068, 0, 0]), x, np.eye(3).ravel(), COLOR[k].astype(np.float32))
            s.ngeom += 1
        im = Image.fromarray(self.r.render())
        d, (W, H) = ImageDraw.Draw(im), im.size
        d.rectangle([0, H - 30, W, H], fill=(24, 32, 44))
        d.text((10, H - 25), '%swashed %d %%    highest force so far %.1f N' % (self.title, round(100 * np.mean(w >= WIPES)), b.peak), font=font(16), fill=(255, 255, 255))
        return np.asarray(im)

    def __call__(self, b):
        if b.d.time - self.last >= self.every:
            self.last = b.d.time
            self.frames.append(self.shot(b))
            self.stages.append(b.stage)


def save(frames, path, ms=80, colors=160):
    P = [Image.fromarray(f) for f in frames]
    W = P[0].size[0]
    own = np.clip(np.linspace(0.5, 1.15, 8)[:, None, None] * COLOR[None, :, :3] * 255, 0, 255).reshape(-1, 1, 3)                      # the skin's four colours keep their place in the palette
    own = np.repeat(np.repeat(own, 6, 0), W, 1).astype(np.uint8)
    pal = Image.fromarray(np.vstack([np.asarray(p) for p in P[::max(1, len(P) // 8)]] + [own])).quantize(colors)
    P = [p.quantize(palette=pal, dither=Image.Dither.NONE) for p in P]
    P[0].save(path, save_all=True, append_images=P[1:], duration=ms, loop=0, optimize=True)


BED_VIEW = dict(look=(-0.36, 0.19, 0.60), far=1.0, azimuth=(-28, 25), elevation=-28)                                                                  # nothing stands between the camera and an arm on the bed


def shoot(job):
    """One washing as a list of pictures; the camera goes on when it is over."""
    person, who, title = job
    if who == 'robots':
        import robots
        make = robots.RobotHook
    elif who == 'lying':
        import pad
        make = pad.PadLying
    else:
        make = hook.Hook
    b = make(scene.draw(person) if person >= 0 else None)
    f = Film(b, title=title, **(BED_VIEW if who == 'lying' else {}))
    print(who, {k: v for k, v in b.go(f).items() if k != 'how'}, flush=True)
    while title and b.d.time < f.seconds:
        b.d.time += f.every
        f.frames.append(f.shot(b))
    return f.frames


if __name__ == '__main__':
    out, person, who = sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else -1, sys.argv[3] if len(sys.argv) > 3 else 'both'
    if who == 'both':                                                  # left the gym's way, right the two robots, the same person at the same time
        from multiprocessing import get_context
        with get_context('spawn').Pool(2) as p:
            left, right = p.map(shoot, [(person, 'lying', 'Arm on the bed: '), (person, 'robots', 'Two robots: ')], 1)
        n = max(len(left), len(right)) + 14
        left, right = (x + [x[-1]] * (n - len(x)) for x in (left, right))
        save([np.hstack([a, np.full((a.shape[0], 6, 3), 255, np.uint8), b]) for a, b in zip(left, right)], out)
    else:
        save(shoot((person, who, '')), out)
