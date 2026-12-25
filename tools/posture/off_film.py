"""The same person's sleeve comes off with the script and with a planned posture, side by side, as a GIF (card 419). Pictures go to ffmpeg, no other library is needed.

    ASSISTIVE_FRICTION=true MUJOCO_GL=glfw xvfb-run python -m tools.posture.off_film --person 510053 --out film.gif
"""
import argparse
import subprocess

import numpy as np

W, H = 420, 420


def main():
    from assistive_mujoco.core.render import FrameRenderer
    from tools.compare.others import ARMS
    from tools.dressing_path.run import ROBOTS
    from tools.posture import off
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('--person', type=int, required=True)
    a.add_argument('--ways', default='script=Script;plan=Plans its posture first', help='way=title, with ; between')
    a.add_argument('--look', default='1.7,60,-15,0,0,0', help='distance, azimuth, elevation, and the middle moved by x, y, z')
    a.add_argument('--every', type=int, default=4)
    a.add_argument('--still', type=int, help='only the picture of this step')
    a.add_argument('--font', default='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf')
    a.add_argument('--out', required=True)
    a = a.parse_args()
    look, films, texts, names = [float(v) for v in a.look.split(',')], [], [], [m.rsplit('=', 1) for m in a.ways.split(';')]
    for name, _ in names:
        F, T, s, r = [], [], dict(n=0, peak=0.0), FrameRenderer(W, H)
        init = off.Off.__init__

        def begin(self, *x):
            init(self, *x)
            s['off'] = self

        def watch(u):
            if 'off' not in s:                                          # the sleeve is still being put on
                return
            if not s['n']:
                r.camera.lookat[:] = u.sim.data.xpos[u.elbow_id] + look[3:]
                r.camera.distance, r.camera.azimuth, r.camera.elevation = look[:3]
            s['n'] += 1
            s['peak'] = max(s['peak'], u.robot_force_newtons + u.cloth_force_newtons)
            if s['n'] % a.every == 0 and a.still is None or s['n'] == a.still:
                F.append(r.render(u.sim.model, u.sim.data).copy()), T.append((s['n'], s['peak']))
        off.Off.__init__ = begin
        try:
            row = off.episode(ROBOTS[a.person % 5], ARMS[a.person // 5 % 4], name, a.person, watch)
        finally:
            off.Off.__init__ = init
        print(name, {k: row.get(k) for k in ('off_n', 'off_robot_n', 'rings_left', 'off_steps', 'touch', 'error')})
        films.append(F), texts.append(T)
    n = max(map(len, films))                                            # the shorter one waits on its last picture
    films, texts = [F + F[-1:] * (n - len(F)) for F in films], [T + T[-1:] * (n - len(T)) for T in texts]
    draw = []
    for i, ((_, title), T) in enumerate(zip(names, texts)):
        draw.append("drawtext=fontfile=%s:text='%s':x=%d:y=10:fontsize=18:fontcolor=black:box=1:boxcolor=white@0.8:boxborderw=5" % (a.font, title, i * W + 10))
        for j, (k, peak) in enumerate(T):
            draw.append("drawtext=fontfile=%s:text='%.0f s   largest force so far %.0f N':x=%d:y=%d:fontsize=14:fontcolor=%s:box=1:boxcolor=white@0.8:boxborderw=4:enable='eq(n,%d)'" % (
                a.font, k / 10, peak, i * W + 10, H - 28, 'red' if peak > 10 else 'black', j))
    frames = [np.concatenate(p, 1) for p in zip(*films)]
    vf = ','.join(draw) + ('' if a.still else ',tpad=stop_mode=clone:stop_duration=2,split[a][b];[a]palettegen=max_colors=80[p];[b][p]paletteuse=dither=none')
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (len(names) * W, H), '-r', '10', '-i', '-', '-vf', vf, *(['-frames:v', '1'] if a.still else []), a.out],
                   input=b''.join(f.astype(np.uint8).tobytes() for f in frames), check=True)


if __name__ == '__main__':
    main()
