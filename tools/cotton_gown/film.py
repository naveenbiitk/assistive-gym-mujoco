"""Pictures or a film of one run: the whole scene, and beside it from behind. Needs ffmpeg.

    MUJOCO_GL=glfw xvfb-run -a python -m tools.cotton_gown.film 'robot=1' real 518002 out.gif       # or out.png: ten pictures of the run
    MUJOCO_GL=glfw xvfb-run -a python -m tools.cotton_gown.film moves END.npz all out.gif           # the person moves afterwards (moves.py)
"""
import os
import subprocess
import sys

import mujoco
import numpy as np


def main():
    from tools.cotton_gown import moves, run
    later, out = sys.argv[1] == 'moves', sys.argv[4]
    os.environ.update(ASSISTIVE_FRICTION='true', ASSISTIVE_BODY='real')
    W, H, state = 420, 440, dict(frames=[], alone=0)

    def camera(look, dist, az, el):
        c = mujoco.MjvCamera()
        c.lookat[:], c.distance, c.azimuth, c.elevation = look, dist, az, el
        return c

    def watch(t):
        m, d = t.m, t.d
        if 'r' not in state:
            m.vis.global_.offwidth, m.vis.global_.offheight, m.vis.global_.fovy = 2 * W, 2 * H, 40
            m.vis.headlight.ambient[:], m.vis.headlight.diffuse[:] = 0.45, 0.45
            state['r'], state['option'] = mujoco.Renderer(m, 2 * H, 2 * W), mujoco.MjvOption()
            state['option'].flags[mujoco.mjtVisFlag.mjVIS_FLEXSKIN] = True
        state['alone'] += t.phase == 'alone'
        if t.t % 2 or state['alone'] > 45:
            return
        views = []
        for c in (camera([0, -0.25, 0.85], 2.5, 60, -14), camera([0, -0.1, 1.0], 1.7, -70, -28)):
            state['r'].update_scene(d, c, state['option'])
            p = state['r'].render().astype(np.uint16)
            p[p.sum(axis=2) == 0] = (232, 239, 247)
            views.append(((p[::2, ::2] + p[1::2, ::2] + p[::2, 1::2] + p[1::2, 1::2]) // 4).astype(np.uint8))
        state['frames'].append(np.concatenate(views, axis=1))
    if later:
        x = moves.Mover(sys.argv[2])
        x.t = 0

        def look(x, *when):
            x.t += 1
            watch(x)
        x.phase = ''
        print(x.run(sys.argv[3], look))
    else:
        print(run.episode((sys.argv[1], sys.argv[2], int(sys.argv[3])), watch))
    f = state['frames']
    size = ['-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (2 * W, H), '-r', '12', '-i', '-']
    if out.endswith('.png'):
        n = int(os.environ.get('N', 10))
        f = [f[int(k)] for k in np.linspace(0, len(f) - 1, n)]
        cmd = ['ffmpeg', '-y', '-loglevel', 'error', *size, '-vf', 'tile=2x%d' % ((n + 1) // 2), '-frames:v', '1', out]
    else:
        f = f + [f[-1]] * 12
        cmd = ['ffmpeg', '-y', '-loglevel', 'error', *size, '-vf', 'split[a][b];[a]palettegen=max_colors=96[p];[b][p]paletteuse=dither=bayer:bayer_scale=4', out]
    subprocess.Popen(cmd, stdin=subprocess.PIPE).communicate(np.array(f).tobytes())


if __name__ == '__main__':
    main()
