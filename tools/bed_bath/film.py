"""Films one washing: python film.py out.gif [person] [robots|hands] . Skin that still has to be washed is shown brown, half washed yellow, washed blue."""
import os
import sys

import mujoco
import numpy as np
from PIL import Image

sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))]

import hook  # noqa: E402
import scene  # noqa: E402
from scene import WIPES  # noqa: E402

COLOR = np.array([[0.42, 0.25, 0.12, 1], [0.72, 0.52, 0.22, 1], [0.93, 0.80, 0.42, 1], [0.35, 0.72, 0.98, 1]])


class Film:
    def __init__(self, b, size=(640, 480), look=(-0.55, 0.28, 0.98), far=1.15, azimuth=62, elevation=-12, every=0.4):
        m = b.m
        self.r = mujoco.Renderer(m, size[1], size[0], max_geom=6000)
        self.cam = mujoco.MjvCamera()
        self.cam.lookat[:], self.cam.distance, self.cam.azimuth, self.cam.elevation = look, far, azimuth, elevation
        self.opt = mujoco.MjvOption()
        self.opt.geomgroup[:] = [1, 1, 1, 0, 0, 0]
        self.every, self.last, self.frames, self.stages = every, -1.0, [], []

    def shot(self, b):
        self.r.update_scene(b.d, self.cam, self.opt)
        s, X = self.r.scene, b.skin_now()
        w = np.minimum(b.wipes + b.counts_now(), WIPES)
        for x, k in zip(X, w):
            if s.ngeom >= s.maxgeom:
                break
            mujoco.mjv_initGeom(s.geoms[s.ngeom], mujoco.mjtGeom.mjGEOM_SPHERE, np.array([0.0062, 0, 0]), x, np.eye(3).ravel(), COLOR[k].astype(np.float32))
            s.ngeom += 1
        return self.r.render().copy()

    def __call__(self, b):
        if b.d.time - self.last >= self.every:
            self.last = b.d.time
            self.frames.append(self.shot(b))
            self.stages.append(b.stage)


def save(frames, path, ms=70, colors=128):
    P = [Image.fromarray(f) for f in frames]
    pal = Image.fromarray(np.vstack([np.asarray(p) for p in P[::max(1, len(P) // 8)]])).quantize(colors)
    P = [p.quantize(palette=pal, dither=Image.Dither.NONE) for p in P]
    P[0].save(path, save_all=True, append_images=P[1:], duration=ms, loop=0, optimize=True)


if __name__ == '__main__':
    out, person, who = sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else -1, sys.argv[3] if len(sys.argv) > 3 else 'robots'
    if who == 'robots':
        import robots
        make = robots.RobotHook
    else:
        make = hook.Hook
    b = make(scene.draw(person) if person >= 0 else None)
    f = Film(b)
    print(b.go(f))
    save(f.frames, out)
