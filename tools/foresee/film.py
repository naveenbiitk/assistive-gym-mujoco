"""The script and a method on the same person, side by side, as a GIF (card 391). Pictures go to ffmpeg, no other library is needed.

    MUJOCO_GL=glfw xvfb-run python tools/friction/friction.py cone=1,impratio=100 tools.foresee.film --person 446048 --method "foresee=joints|least=0.02" --out film.gif
"""
import argparse
import subprocess

import numpy as np

W, H = 440, 400


def main():
    from assistive_mujoco.core.render import FrameRenderer
    from tools.compare import sleeve
    from tools.compare.run import jobs_of
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('--person', type=int, required=True)
    a.add_argument('--method', required=True)
    a.add_argument('--look', default='1.3,60,-15,0,0,0', help='distance, azimuth, elevation, and the middle moved by x, y, z')
    a.add_argument('--first', type=int, default=70)
    a.add_argument('--last', type=int, default=170)
    a.add_argument('--still', type=int, help='only the picture of this step')
    a.add_argument('--font', default='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf')
    a.add_argument('--out', required=True)
    a = a.parse_args()
    robot, cond = jobs_of('sleeve on', ['script'], [a.person])[0][0][:2]
    look, films, texts = [float(v) for v in a.look.split(',')], [], []
    for name in ('script', a.method):
        env, way, _ = sleeve.start(robot, cond, a.person, name)
        u = env.unwrapped
        m, r, peak, own, F, T = sleeve.method(name, u, way, a.person), FrameRenderer(W, H), 0.0, 0.0, [], []
        r.camera.lookat[:] = u.sim.data.xpos[u.elbow_id] + look[3:]
        r.camera.distance, r.camera.azimuth, r.camera.elevation = look[:3]
        for k in range(a.last + 1):
            _, _, _, _, info = env.step(np.clip(m.action(), -1, 1))
            if hasattr(m, 'felt'):
                m.felt(info)
            peak, own = max(peak, info['total_force_on_human_newtons']), max(own, u.robot_force_newtons)
            if k >= a.first and k % 2 == 0 or k == a.still:
                F.append(r.render(u.sim.model, u.sim.data).copy())
                T.append((k, peak, own))
        films.append(F), texts.append(T)
        print(name, 'largest force %.1f N, of the robot itself %.1f N' % (peak, own))
        env.close()
        from tools.tuned_script import run as script
        script._ENVS.clear()
    draw = []
    for x, title, T in zip((0, W), ('Script', 'Robot foresees where its arm goes'), texts):
        draw.append("drawtext=fontfile=%s:text='%s':x=%d:y=10:fontsize=18:fontcolor=black:box=1:boxcolor=white@0.8:boxborderw=5" % (a.font, title, x + 10))
        for i, (k, peak, own) in enumerate(T):
            draw.append("drawtext=fontfile=%s:text='%.1f s   largest force so far %.0f N':x=%d:y=%d:fontsize=15:fontcolor=%s:box=1:boxcolor=white@0.8:boxborderw=4:enable='eq(n,%d)'" % (
                a.font, k / 10, peak, x + 10, H - 28, 'red' if peak > 10 else 'black', i))
    frames = [np.concatenate(p, 1) for p in zip(*films)]
    frames += [] if a.still else [frames[-1]]
    vf = ','.join(draw) + ('' if a.still else ',tpad=stop_mode=clone:stop_duration=2,split[a][b];[a]palettegen=max_colors=96[p];[b][p]paletteuse=dither=none')
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (2 * W, H), '-r', '8', '-i', '-', '-vf', vf, *(['-frames:v', '1'] if a.still else []), a.out],
                   input=b''.join(f.astype(np.uint8).tobytes() for f in frames), check=True)


if __name__ == '__main__':
    main()
