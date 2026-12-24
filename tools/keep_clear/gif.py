"""The moving picture in RESULTS.md: the person whose hand card 399's robot pressed, fed by it (left) and by the new robot (right).

``python -m tools.keep_clear.gif --person 1220406:clamp --out tools/keep_clear/clear.gif`` (``--stills 10,18``: a quick look)"""
import argparse
from concurrent.futures import ProcessPoolExecutor

from tools.keep_clear.episode import NEW, Card
from tools.hard_bite.robot import with_robot
from tools.hard_bite.run import DROP

import mujoco
import numpy as np
from PIL import Image

from tools.feed_faces.gif import Film, label


def one(job):
    name, title, seed, group, size, every, look, more = job
    films, shots, card = [], [], Card(name + more)

    def on(env, arm):
        if not films:
            cam = mujoco.MjvCamera()
            cam.type = mujoco.mjtCamera.mjCAMERA_FREE
            cam.lookat[:], cam.azimuth, cam.elevation, cam.distance = look[:3], look[3], look[4], look[5]
            films.append(Film(env, size, cam))
        if env.iteration % every == 0:
            now = max(card.push.arm[-20 * every:], default=0.0)
            near = card.push.near['body'][0]
            words = '%4.1f s   %d of 8 pieces eaten   ' % (env.iteration * env.control_dt, env.task_success)
            image = label(films[0].shoot(), words + ('ARM PRESSES: %.0f N' % now if now > 0.5 else 'arm nearest so far %.0f cm' % (100 * near) if near < 0.25 else ''))
            shots.append(np.array(label(image, title, top=True)))
    row = with_robot('Jaco', seed, card.way, group, card=card, spoon=DROP, knows='sight', on_step=on)
    return row, shots


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--person', default='1220406:clamp'); p.add_argument('--out', required=True); p.add_argument('--stills'); p.add_argument('--more', default='')
    p.add_argument('--every', type=int, default=2); p.add_argument('--start', type=float, default=4.0); p.add_argument('--width', type=int, default=420); p.add_argument('--height', type=int, default=440)
    p.add_argument('--look', default='-0.17,-0.22,0.96,115,-12,1.35', help='x,y,z it looks at, azimuth, elevation, distance')
    a = p.parse_args()
    seed, group = a.person.split(':')
    look = [float(x) for x in a.look.split(',')]
    with ProcessPoolExecutor(2) as pool:
        done = list(pool.map(one, [(w, t, int(seed), group, (a.width, a.height), a.every, look, a.more) for w, t in (('before', 'before (card 399)'), (NEW, 'now: the arm keeps clear'))]))
    for row, _ in done:
        print({k: row.get(k) for k in ('seed', 'eaten', 'fed', 'arm', 'arm_on', 'near_body_mm', 'seconds')})
    per = 0.1 * a.every
    n = max(len(s) for _, s in done)
    films = [s + [s[-1]] * (n - len(s)) for _, s in done]
    frames = [np.hstack([f[k] for f in films]) for k in range(int(a.start / per), n)]
    if a.stills:
        Image.fromarray(np.vstack([frames[min(int((float(t) - a.start) / per), len(frames) - 1)] for t in a.stills.split(',')])).save(a.out)
    else:
        images = [Image.fromarray(f) for f in frames + [frames[-1]] * 8]
        sample = np.vstack([np.array(images[int(k)])[::2, ::2] for k in np.linspace(0, len(images) - 1, 6)])
        palette = Image.fromarray(sample).quantize(200, method=Image.Quantize.MEDIANCUT)
        images = [i.quantize(palette=palette, dither=Image.Dither.NONE) for i in images]
        images[0].save(a.out, save_all=True, append_images=images[1:], duration=int(1000 * per / 2), loop=0, optimize=True)
