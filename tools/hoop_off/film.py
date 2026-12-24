"""A film of one run until the sleeve has come to rest: the whole scene and, beside it, the hoop from near. Needs ffmpeg.

    MUJOCO_GL=glfw xvfb-run -a python -m tools.hoop_off.film 'wrist,front=75,clip,wide=auto' real 446005 out.gif
"""
import os
import subprocess
import sys

import mujoco
import numpy as np


def main():
    from tools.hoop_off import run
    way, kind, person, out = sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4]
    os.environ.update(ASSISTIVE_FRICTION='true', ASSISTIVE_BODY={'usual': 'tubes', 'real': 'real'}[kind], LOUD='1')
    W, H, state = 420, 440, dict(frames=[], still=0)

    def camera(look, dist, az, el):
        c = mujoco.MjvCamera()
        c.lookat[:], c.distance, c.azimuth, c.elevation = look, dist, az, el
        return c

    def watch(u, t):
        m, d = u.sim.model, u.sim.data
        if 'r' not in state:
            m.vis.global_.offwidth, m.vis.global_.offheight, m.vis.global_.fovy = 2 * W, 2 * H, 40
            m.vis.headlight.ambient[:], m.vis.headlight.diffuse[:] = 0.45, 0.45
            state['r'] = mujoco.Renderer(m, 2 * H, 2 * W)
            state['at'] = np.mean([d.xpos[i] for i in (u.shoulder_id, u.elbow_id, u.wrist_id)], axis=0)
        free = not d.eq_active[m.equality(u.sleeve.n('hold%d' % u.sleeve.held[0])).id]
        state['still'] += free
        if u.iteration % 2 or state['still'] > 45:                      # 2 s after the hoop has left
            return
        views = []
        for c in (camera(state['at'] + [0.18, 0, -0.12], 2.6, 118, -14), camera(state['at'] + [0, 0, 0.02], 1.25, 158, -22)):
            state['r'].update_scene(d, c)
            p = state['r'].render().astype(np.uint16)
            p[p.sum(axis=2) == 0] = (232, 239, 247)                     # nothing there: a light background
            views.append(((p[::2, ::2] + p[1::2, ::2] + p[::2, 1::2] + p[1::2, 1::2]) // 4).astype(np.uint8))
        state['frames'].append(np.concatenate(views, axis=1))
    print(run.episode((way, kind, person), watch))
    f = state['frames'] + [state['frames'][-1]] * 12
    p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (2 * W, H), '-r', '12', '-i', '-', '-vf',
                          'split[a][b];[a]palettegen=max_colors=96[p];[b][p]paletteuse=dither=bayer:bayer_scale=4', out], stdin=subprocess.PIPE)
    p.communicate(np.array(f).tobytes())
    if os.environ.get('STILL'):
        n = len(f)
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', out, '-vf', "select='%s',tile=1x5" % '+'.join('eq(n,%d)' % int(k * n) for k in (0.1, 0.35, 0.6, 0.75, 0.93)), '-frames:v', '1', os.environ['STILL']])


if __name__ == '__main__':
    main()
