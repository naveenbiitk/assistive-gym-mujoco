"""A film of one turn, with the press on the skin beside it (card #379).

    python film.py 1410001 turn.gif [--way set] [--speed 6]
"""
import argparse
import sys

import mujoco
import numpy as np
from PIL import Image, ImageDraw, ImageFont

import person as P
from foam import MMHG
from robot import RobotTurn
from run import told
from scene import BED, DT, LONG, WIDE

SAY = {'the person lies on the back': 'The person lies on the back and cannot move', 'the lower arm is laid aside': 'The lower arm is laid aside', 'the fork takes the wedge': 'The other robot takes a foam wedge',
       'the arm takes the rod': 'The bar clips on the rod in the sheet\'s edge', 'the sheet turns the person': 'The sheet turns the person', 'the wedge comes': 'The wedge comes',
       'the wedge goes behind the back': 'The wedge goes in behind the back', 'the person comes to lie on the wedge': 'The person comes to lie on the wedge', 'does it hold?': 'Does it hold?',
       'the fork slides out': 'The fork slides out', 'the fork goes away': 'The fork slides out', 'the sheet is drawn over the wedge': 'The sheet is tied tight over the wedge',
       'the arm goes away': 'Both robots let go', 'left alone': 'The person stays on the side', 'the person stirs': 'Shaken, the person stays', 'left alone again': 'The person stays on the side'}
CLOTH = np.array([0.55, 0.70, 0.88, 1.0], np.float32)


def line(scene, a, b, r, rgba):
    if scene.ngeom < scene.maxgeom:
        g = scene.geoms[scene.ngeom]
        mujoco.mjv_initGeom(g, mujoco.mjtGeom.mjGEOM_CAPSULE, np.zeros(3), np.zeros(3), np.zeros(9), rgba)
        mujoco.mjv_connector(g, mujoco.mjtGeom.mjGEOM_CAPSULE, r, a, b)
        scene.ngeom += 1


def draw_sheet(scene, b, n=16, between=9):
    """The strips of the sheet, and the cloth between them as many thin lines."""
    s = b.sheet
    if s is None:
        return
    E, L = s.ends(b.d), []
    G = s.points(b.d, s.rod, s.at) if s.tied else None
    for i in range(s.n):
        if s.count[i]:
            x = np.vstack([s.skin.x[s.path[i, :s.count[i]]] + 0.004 * s.skin.nrm[s.path[i, :s.count[i]]], E[i], *([G[i]] if s.tied else [])])
            t = np.r_[0, np.cumsum(np.linalg.norm(np.diff(x, axis=0), axis=1))]
            u = np.linspace(0, t[-1], n)
            L.append(np.c_[[np.interp(u, t, x[:, k]) for k in range(3)]].T)
    for p, q in zip(L, L[1:]):
        for k in range(between + 1):
            y = p + (q - p) * k / between
            for a, c in zip(y, y[1:]):
                line(scene, a, c, 0.010, CLOTH)


def press_map(b, w, h):
    """The bed from above, coloured by how hard it presses on the skin."""
    c = 0.025
    nx, ny = int(2 * WIDE / c), int(2 * LONG / c)
    F, x, p = np.zeros((ny, nx)), b.skin.x, b.press / MMHG
    k = p > 1
    i, j = ((LONG - x[k, 1]) / c).astype(int), ((x[k, 0] + WIDE) / c).astype(int)
    ok = (i >= 0) & (i < ny) & (j >= 0) & (j < nx)
    np.maximum.at(F, (i[ok], j[ok]), p[k][ok])
    v = np.clip(F / 80, 0, 1)[..., None]
    lo, mid, hi = np.array([246, 247, 250.]), np.array([250, 190, 90.]), np.array([190, 30, 45.])
    rgb = np.where(v < 0.5, lo + (mid - lo) * v * 2, mid + (hi - mid) * (v * 2 - 1))
    return Image.fromarray(rgb.astype(np.uint8)).resize((w, h), Image.BICUBIC)


def font(size):
    try:
        return ImageFont.truetype('DejaVuSans.ttf', size)
    except OSError:
        return ImageFont.load_default(size)


class Film:
    def __init__(self, b, speed=6.0, fps=12, size=(600, 420)):
        self.b, self.every, self.size, self.frames = b, max(1, int(round(speed / fps / DT))), size, []
        self.r, self.speed, self.ms = mujoco.Renderer(b.m, size[1], size[0], max_geom=6000), speed, int(1000 / fps)
        self.cam = mujoco.MjvCamera()
        self.cam.azimuth, self.cam.elevation, self.cam.distance, self.cam.lookat[:] = 128, -24, 3.0, (-0.10, 0.18, 0.80)
        self.near = mujoco.MjvCamera()                                 # the small picture: along the bed from the head's end, where the wedge can be seen
        self.near.azimuth, self.near.elevation, self.near.distance, self.near.lookat[:] = -90, -8, 1.75, (-0.10, 0.18, 0.88)
        self.small_r = mujoco.Renderer(b.m, 160, 220, max_geom=6000)
        self.big, self.small = font(19), font(13)

    def __call__(self, b):
        if int(round(b.d.time / DT)) % self.every == 0:
            self.frames.append(self.shot())

    def shot(self):
        b, (w, h) = self.b, self.size
        self.r.update_scene(b.d, self.cam)
        draw_sheet(self.r.scene, b)
        im = Image.new('RGB', (w + 190, h + 40), (255, 255, 255))
        im.paste(Image.fromarray(self.r.render()), (0, 40))
        self.small_r.update_scene(b.d, self.near)
        draw_sheet(self.small_r.scene, b)
        im.paste(Image.fromarray(self.small_r.render()), (w - 222, 42))
        im.paste(press_map(b, 150, 350), (w + 20, 66))
        d = ImageDraw.Draw(im)
        d.text((12, 9), SAY.get(b.stage, b.stage), fill=(25, 30, 40), font=self.big)
        d.text((w - 62, h + 18), '%.0f x speed' % self.speed, fill=(60, 65, 75), font=self.small, anchor='mm')
        d.text((w + 20, 12), 'Turned %.0f degrees' % max(0, b.tilt), fill=(25, 30, 40), font=self.small)
        d.text((w + 20, 30), 'Tailbone %.0f mmHg' % (b.press[b.sacrum].mean() / MMHG), fill=(25, 30, 40), font=self.small)
        d.rectangle((w + 20, 66, w + 170, 416), outline=(170, 175, 185))
        d.rectangle((w - 223, 41, w - 2, 202), outline=(255, 255, 255))
        d.text((w - 216, 186), 'from the head', fill=(60, 65, 75), font=font(10))
        d.text((w + 20, 424), 'Press on the skin, from above', fill=(60, 65, 75), font=font(10))
        return im

    def save(self, path):
        first = self.frames[len(self.frames) // 2].quantize(96, dither=Image.Dither.NONE)
        out = [f.quantize(palette=first, dither=Image.Dither.NONE) for f in self.frames]
        out[0].save(path, save_all=True, append_images=out[1:], duration=self.ms, loop=0, optimize=True)


def main():
    p = argparse.ArgumentParser()
    p.add_argument('person', type=int)
    p.add_argument('out')
    p.add_argument('--way', default='feel')
    p.add_argument('--speed', type=float, default=6.0)
    a = p.parse_args()
    b = RobotTurn(P.draw(a.person), way=a.way, told=told(a.person))
    f = Film(b, a.speed)
    ok = b.go(f, long=6.0)
    f.save(a.out)
    print('%.0f kg, %s, lies %s, %d pictures' % (b.mass, 'done' if ok else 'stopped: ' + b.why, getattr(b, 'stays', None), len(f.frames)))
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
