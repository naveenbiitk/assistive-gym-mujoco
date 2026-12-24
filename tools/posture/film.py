"""The same person with several methods side by side, as a GIF (card 413). Pictures go to ffmpeg, no other library is needed.

    MUJOCO_GL=glfw xvfb-run python tools/friction/friction.py cone=1,impratio=100 tools.posture.film --person 511278 --out film.gif
"""
import argparse
import subprocess

import numpy as np

W, H = 380, 400
THREE = 'script=Script;foresee=joints|least=0.02=Stops before it touches;posture=plan=Plans another posture'


def main():
    from assistive_mujoco.core.render import FrameRenderer
    from tools.compare import sleeve
    from tools.compare.run import jobs_of
    from tools.dressing_path.ring import ring_up
    from tools.tuned_script import run as script
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('--person', type=int, required=True)
    a.add_argument('--methods', default=THREE, help='method=title, with ; between')
    a.add_argument('--look', default='1.6,60,-15,0,0,0', help='distance, azimuth, elevation, and the middle moved by x, y, z')
    a.add_argument('--first', type=int, default=20)
    a.add_argument('--last', type=int, default=260)
    a.add_argument('--every', type=int, default=3)
    a.add_argument('--still', type=int, help='only the picture of this step')
    a.add_argument('--font', default='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf')
    a.add_argument('--out', required=True)
    a = a.parse_args()
    robot, cond = jobs_of('sleeve on', ['script'], [a.person])[0][0][:2]
    look, films, texts, names = [float(v) for v in a.look.split(',')], [], [], [m.rsplit('=', 1) for m in a.methods.split(';')]
    for name, _ in names:
        env, way, _ = sleeve.start(robot, cond, a.person, name)
        u = env.unwrapped
        m, r, peak, F, T = sleeve.method(name, u, way, a.person), FrameRenderer(W, H), 0.0, [], []
        r.camera.lookat[:] = u.sim.data.xpos[u.elbow_id] + look[3:]
        r.camera.distance, r.camera.azimuth, r.camera.elevation = look[:3]
        for k in range(300):
            _, _, _, _, info = env.step(np.clip(m.action(), -1, 1))
            if hasattr(m, 'felt'):
                m.felt(info)
            peak = max(peak, info['total_force_on_human_newtons'])
            if a.first <= k <= a.last and (k - a.first) % a.every == 0 or k == a.still:
                F.append(r.render(u.sim.model, u.sim.data).copy())
                T.append((k, peak))
        print(name, 'largest force %.1f N, sleeve up %.2f' % (peak, ring_up(u)[0]))
        films.append(F), texts.append(T)
        env.close()
        script._ENVS.clear()
    draw = []
    for i, ((_, title), T) in enumerate(zip(names, texts)):
        draw.append("drawtext=fontfile=%s:text='%s':x=%d:y=10:fontsize=18:fontcolor=black:box=1:boxcolor=white@0.8:boxborderw=5" % (a.font, title, i * W + 10))
        for j, (k, peak) in enumerate(T):
            draw.append("drawtext=fontfile=%s:text='%.1f s   largest force so far %.0f N':x=%d:y=%d:fontsize=14:fontcolor=%s:box=1:boxcolor=white@0.8:boxborderw=4:enable='eq(n,%d)'" % (
                a.font, k / 10, peak, i * W + 10, H - 28, 'red' if peak > 10 else 'black', j))
    frames = [np.concatenate(p, 1) for p in zip(*films)]
    frames += [] if a.still else [frames[-1]]
    vf = ','.join(draw) + ('' if a.still else ',tpad=stop_mode=clone:stop_duration=2,split[a][b];[a]palettegen=max_colors=80[p];[b][p]paletteuse=dither=none')
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (len(names) * W, H), '-r', '10', '-i', '-', '-vf', vf, *(['-frames:v', '1'] if a.still else []), a.out],
                   input=b''.join(f.astype(np.uint8).tobytes() for f in frames), check=True)


if __name__ == '__main__':
    main()
