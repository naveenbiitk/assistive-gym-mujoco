"""MUJOCO_GL=egl python -m tools.limp_arm.film 1000200 out.gif [robot=1] [azimuth=150] [from=0] [to=99] [fast=4]

A person's run as a GIF: ``fast`` times real speed, ten pictures a second, from two sides beside each other."""
import sys

import imageio.v3 as iio
import mujoco
import numpy as np

from tools.limp_arm.run import settings
from tools.limp_arm.scene import draw


class Film:
    def __init__(self, sides=(150, 35), size=(430, 480), look=(0.22, -0.30, 0.90), away=1.55, down=-14, fast=4.0, start=0.0, end=1e9):
        self.sides, self.size, self.look, self.away, self.down, self.every, self.due, self.end, self.frames, self.pen = sides, size, look, away, down, fast / 10, start, end, [], None

    def light(self, m):
        m.vis.headlight.ambient[:], m.vis.headlight.diffuse[:], m.vis.headlight.specular[:] = 0.42, 0.55, 0.05
        m.vis.quality.shadowsize = 4096
        for g in range(m.ngeom):                                   # a light floor and a light chair, so that the arm stands out
            n = m.geom(g).name
            if m.geom_type[g] == mujoco.mjtGeom.mjGEOM_PLANE:
                m.geom_matid[g], m.geom_rgba[g] = -1, [0.80, 0.83, 0.86, 1]
            elif n.startswith('human/') and 'cushion' not in n:
                m.geom_rgba[g] = [0.86, 0.68, 0.56, 1]
        self.pen = mujoco.Renderer(m, self.size[1], self.size[0])

    def __call__(self, s):
        if s.d.time < self.due or s.d.time > self.end:
            return
        self.due = s.d.time + self.every
        if self.pen is None:
            self.light(s.m)
        out = []
        for a in self.sides:
            c = mujoco.MjvCamera()
            c.lookat[:], c.distance, c.azimuth, c.elevation = self.look, self.away, a, self.down
            self.pen.update_scene(s.d, c)
            p = self.pen.render().copy()
            dark = (p.max(axis=2) < 6)                             # the sky
            p[dark] = [236, 240, 244]
            out.append(p)
        self.frames.append(np.hstack(out))


def main():
    way = settings(','.join(sys.argv[3:]))
    f = Film(fast=way.pop('fast', 4), start=way.pop('from', 0), end=way.pop('to', 1e9), away=way.pop('away', 1.55))
    if way.pop('robot', 0):
        from tools.limp_arm.robots import Arms as Way
    else:
        from tools.limp_arm.hands import Hands as Way
    h = Way(draw(int(sys.argv[1])), watch=f, **way).run()
    print(h.who['group'], h.row(), len(f.frames), 'pictures')
    iio.imwrite(sys.argv[2], f.frames, duration=100, loop=0) if sys.argv[2].endswith('.gif') else iio.imwrite(sys.argv[2], np.vstack(f.frames[::max(1, len(f.frames) // 8)]))


if __name__ == '__main__':
    main()
