"""Films the whole routine for one person, as a GIF.

    python film.py out.gif 1310007 "robot|ours"

The belt's way is shown faster than it is, the standing up as it is; the speed stands in the picture. Orange arrows: the pull of the hooks.
"""
import os
import sys

os.environ.setdefault('MUJOCO_GL', 'egl')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import mujoco                                                                                            # noqa: E402
import numpy as np                                                                                       # noqa: E402
from PIL import Image, ImageDraw, ImageFont                                                              # noqa: E402

import run                                                                                               # noqa: E402

FPS, SIZE = 10, (int(os.environ.get('WIDE', 560)), int(os.environ.get('HIGH', 440)))
BEHIND, FRONT, NEAR = (215, -26, 3.0, (-0.15, 0.20, 0.75)), (62, -18, 3.0, (-0.08, 0.0, 0.78)), (62, -12, 2.9, (0.0, -0.15, 0.90))
#        stage: caption, how much faster, camera
SCENES = {'pick up': ('takes the belt from the stand', 4, BEHIND), 'bring': ('brings it to the side; the person leans forward', 6, BEHIND), 'behind the back': ('in behind the back', 5, BEHIND),
          'round the waist': ('round the waist', 6, FRONT), 'buckle': ('shuts the buckle', 3, FRONT), 'tighten': ('winds the strap tight', 4, FRONT), 'let go': ('lets go', 4, FRONT),
          'leave': ('takes the gripper away', 10, FRONT), 'put away': ('puts it back on the stand', 10, FRONT), 'cross the arms': ('the person crosses the arms', 4, FRONT), 'take the handles': ('both hooks take the handles', 6, FRONT),
          'tighten again': ('check: winds the strap in again', 3, FRONT), 'test pull': ('check: does the belt hold 150 N?', 3, FRONT), 'stand up 1': ('helps the person up', 1, NEAR), 'rest': ('back on the seat: rests, then once more', 3, NEAR),
          'stand up 2': ('second try, with more lift', 1, NEAR)}


def font(size):
    f = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
    return ImageFont.truetype(f, size) if os.path.exists(f) else ImageFont.load_default(size)


def main():
    out, person, way = sys.argv[1], int(sys.argv[2]), sys.argv[3] if len(sys.argv) > 3 else 'robot|ours'
    F, r = [], dict(next=0.0, cam=None)

    def shot(s):
        name, faster, look = SCENES.get(s.stage, ('', 6, FRONT))
        if s.d.time < r['next']:
            return
        r['next'] = s.d.time + faster / FPS
        if 'r' not in r:
            s.m.vis.headlight.ambient[:], s.m.vis.headlight.diffuse[:] = 0.5, 0.45
            s.m.vis.quality.shadowsize = 2048
            r['r'], r['c'] = mujoco.Renderer(s.m, SIZE[1], SIZE[0]), mujoco.MjvCamera()
        c = r['c']
        if r['cam'] is None or abs(r['cam'][0] - look[0]) > 60:       # a cut; small changes are smooth
            r['cam'] = np.r_[look[:3], look[3]]
        r['cam'] = r['cam'] + 0.12 * (np.r_[look[:3], look[3]] - r['cam'])
        c.azimuth, c.elevation, c.distance, c.lookat[:] = *r['cam'][:3], r['cam'][3:]
        r['r'].update_scene(s.d, c)
        sc, carried = r['r'].scene, 0.0
        if s.stage.startswith(('stand up', 'test pull')):
            for n in (0, 3):
                f = s.pull[n]
                carried += f[2]
                if np.linalg.norm(f) > 8:
                    g, p = sc.geoms[sc.ngeom], s.point(n)
                    mujoco.mjv_initGeom(g, mujoco.mjtGeom.mjGEOM_ARROW, np.zeros(3), np.zeros(3), np.zeros(9), np.array([1, .45, .05, 1], np.float32))
                    mujoco.mjv_connector(g, mujoco.mjtGeom.mjGEOM_ARROW, .016, p, p + f * .0014)
                    sc.ngeom += 1
        im = Image.fromarray(r['r'].render().copy())
        d = ImageDraw.Draw(im)
        d.rectangle([0, 0, SIZE[0], 30], fill=(255, 255, 255))
        d.text((10, 7), name, fill=(20, 30, 45), font=font(15))
        d.text((SIZE[0] - 42, 7), 'x %d' % faster, fill=(120, 130, 145), font=font(14))
        if s.stage.startswith('stand up'):
            d.rectangle([0, SIZE[1] - 30, 310, SIZE[1]], fill=(255, 255, 255))
            d.text((10, SIZE[1] - 24), 'the arms carry %d %% of the weight' % round(100 * max(carried, 0) / s.will.weight), fill=(200, 85, 5), font=font(13))
        F.append(np.asarray(im))
    row = run.episode((person, way), watch=shot)
    print({k: row[k] for k in ('good', 'link', 'why', 'stands', 'fell', 'group', 'robot_work', 'time_up', 'tries', 'time', 'error') if k in row}, len(F), 'pictures', flush=True)
    F += [F[-1]] * FPS
    pal = Image.fromarray(np.vstack(F[:: max(len(F) // 8, 1)][:8])).quantize(128, method=Image.Quantize.MEDIANCUT)
    G = [Image.fromarray(f).quantize(palette=pal, dither=Image.Dither.NONE) for f in F]
    G[0].save(out, save_all=True, append_images=G[1:], duration=int(1000 / FPS), loop=0, optimize=True)
    k = np.linspace(0, len(F) - 1, 12).astype(int)
    Image.fromarray(np.vstack([np.hstack([F[i] for i in k[j:j + 4]]) for j in (0, 4, 8)])).save(os.path.splitext(out)[0] + '.png')
    print(out, os.path.getsize(out) // 1000, 'kB')


if __name__ == '__main__':
    main()
