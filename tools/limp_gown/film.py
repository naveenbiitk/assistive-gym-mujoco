"""A film of a run that one.py recorded: from the front and from behind. Needs ffmpeg.

    python -m tools.limp_gown.one 1000005 robot=1 run.npz '' && MUJOCO_GL=glfw xvfb-run -a python -m tools.limp_gown.film run.mjb run.npz out.gif [every]
"""
import subprocess
import sys

import mujoco
import numpy as np

W, H = 400, 420


def main():
    model, record, out, every = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4]) if len(sys.argv) > 4 else 8
    m, S, frames = mujoco.MjModel.from_binary_path(model), np.load(record)['states'], []
    d = mujoco.MjData(m)
    m.vis.global_.offwidth, m.vis.global_.offheight = 2 * W, 2 * H
    m.vis.headlight.ambient[:], m.vis.headlight.diffuse[:] = 0.45, 0.45
    r, o = mujoco.Renderer(m, 2 * H, 2 * W), mujoco.MjvOption()
    o.flags[mujoco.mjtVisFlag.mjVIS_FLEXSKIN] = True
    for s in S[::every]:
        d.qpos[:] = s[1:]
        mujoco.mj_forward(m, d)
        row = []
        for look, dist, az, el in (([0.05, -0.25, 0.9], 2.3, 40, -16), ([0.0, -0.05, 1.0], 1.9, -75, -28)):
            c = mujoco.MjvCamera()
            c.lookat[:], c.distance, c.azimuth, c.elevation = look, dist, az, el
            r.update_scene(d, c, o)
            p = r.render().astype(np.uint16)
            p[p.sum(axis=2) == 0] = (232, 239, 247)
            row.append(((p[::2, ::2] + p[1::2, ::2] + p[::2, 1::2] + p[1::2, 1::2]) // 4).astype(np.uint8))
        frames.append(np.concatenate(row, axis=1))
    frames += [frames[-1]] * 12
    size = ['-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (2 * W, H), '-r', '10', '-i', '-']
    cmd = ['ffmpeg', '-y', '-loglevel', 'error', *size, '-vf', 'split[a][b];[a]palettegen=max_colors=96[p];[b][p]paletteuse=dither=bayer:bayer_scale=4', out]
    subprocess.Popen(cmd, stdin=subprocess.PIPE).communicate(np.array(frames).tobytes())


if __name__ == '__main__':
    main()
