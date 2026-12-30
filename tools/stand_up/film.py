"""Films one or more tries side by side.

    python film.py out.gif "900013|robot|lead|time=5|A set motion" "900013|robot|ours|Feels how the person comes along"

Every try: person, then the way as in run.py, then a title. The orange arrows show the pull on the handles.
"""
import os
import sys

os.environ.setdefault('MUJOCO_GL', 'egl')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import imageio                                                                                           # noqa: E402
import mujoco                                                                                            # noqa: E402
import numpy as np                                                                                       # noqa: E402
from PIL import Image, ImageDraw, ImageFont                                                              # noqa: E402

import run                                                                                               # noqa: E402

FPS, SIZE = 12, (int(os.environ.get('WIDE', 460)), int(os.environ.get('HIGH', 520)))
LOOK = dict(lookat=[0.0, -0.25, 0.93], distance=float(os.environ.get('FAR', 2.6)), azimuth=float(os.environ.get('AZ', 42)), elevation=-9)


def font(size):
    for f in ('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',):
        if os.path.exists(f):
            return ImageFont.truetype(f, size)
    return ImageFont.load_default(size)


def film(text):
    person, *way, title = text.split('|')
    P, r = [], {}

    def shot(s):
        if s.k % int(round(1 / FPS / s.m.opt.timestep)):
            return
        if not r:
            m = s.m
            m.vis.headlight.ambient[:], m.vis.headlight.diffuse[:] = 0.5, 0.45
            m.vis.quality.shadowsize = 4096
            r['r'], r['c'], r['o'] = mujoco.Renderer(m, SIZE[1], SIZE[0]), mujoco.MjvCamera(), mujoco.MjvOption()
            c = r['c']
            c.lookat[:], c.distance, c.azimuth, c.elevation = LOOK['lookat'], LOOK['distance'], LOOK['azimuth'], LOOK['elevation']
        r['r'].update_scene(s.d, r['c'], r['o'])
        sc = r['r'].scene
        for n in (0, 3):
            f = s.pull[n]
            if np.linalg.norm(f) > 8:
                g, p = sc.geoms[sc.ngeom], s.point(n)
                mujoco.mjv_initGeom(g, mujoco.mjtGeom.mjGEOM_ARROW, np.zeros(3), np.zeros(3), np.zeros(9), np.array([1, .45, .05, 1], np.float32))
                mujoco.mjv_connector(g, mujoco.mjtGeom.mjGEOM_ARROW, .016, p, p + f * .0014)
                sc.ngeom += 1
        P.append((r['r'].render().copy(), abs(s.pull[:, 2].sum()) / s.will.weight))
    row = run.episode((int(person), '|'.join(way)), watch=shot)
    print(text, {k: row[k] for k in ('good', 'why', 'stands', 'fell', 'group', 'robot_work', 'time_up', 'error')}, flush=True)
    end = 'falls: the hips are below the seat, stopped here' if row['fell'] else 'stands' if row['stands'] else 'sits again, safe' if row['seat'] and way[0] == 'robot' else ''
    return title, P, end


def main():
    out, S = sys.argv[1], [film(t) for t in sys.argv[2:]]
    n, F = min(max(len(p) for _, p, _ in S) + FPS, int(float(os.environ.get('LAST', 99)) * FPS)), []
    for k in range(n):
        row = []
        for title, p, end in S:
            im, pull = p[min(k, len(p) - 1)]
            im = Image.fromarray(im)
            d = ImageDraw.Draw(im)
            d.rectangle([0, 0, SIZE[0], 30], fill=(255, 255, 255))
            d.text((10, 7), title, fill=(20, 30, 45), font=font(15))
            d.text((10, SIZE[1] - 24), 'the robot carries %d %% of the weight' % round(100 * pull), fill=(200, 85, 5), font=font(13))
            if end and k >= len(p) - FPS:
                d.text((10, 38), end, fill=(170, 30, 30) if end.startswith('falls') else (20, 110, 60), font=font(15))
            row.append(np.asarray(im))
        F.append(np.hstack(row))
    pal = Image.fromarray(np.vstack(F[:: max(len(F) // 6, 1)][:6])).quantize(200, method=Image.Quantize.MEDIANCUT)
    G = [Image.fromarray(f).quantize(palette=pal, dither=Image.Dither.NONE) for f in F]
    G[0].save(out, save_all=True, append_images=G[1:], duration=int(1000 / FPS), loop=0, optimize=True)
    imageio.imwrite(os.path.splitext(out)[0] + '.png', np.vstack([F[int(i)] for i in np.linspace(0, len(F) - 1, 4)]) if len(S) == 1 else np.vstack([F[int(i)] for i in np.linspace(0, len(F) - 1, 4)]))
    print(out, len(F), 'pictures', os.path.getsize(out) // 1000, 'kB')


if __name__ == '__main__':
    main()
