"""The moving picture in RESULTS.md: the same people fed the old way (top) and the new way (bottom), seen from close by.

``python -m tools.hard_bite.gif --people firm:1230100,clamp:1230200,early:1230300 --out tools/hard_bite/bite.gif`` (``--stills 7,9,12``: a quick look, seconds)
"""
import argparse
from concurrent.futures import ProcessPoolExecutor

from tools.hard_bite.run import WAYS

import numpy as np
from PIL import Image

from tools.feed_faces.gif import Film, label, view

NAMES = dict(usual='usual', firm='bites firmly', clamp='clamps, then lets go', early='closes early')
NEAR = dict(azimuth=60, distance=0.30, elevation=-3, up=0.010, back=0.0)


def one(job):
    way, group, seed, size, every = job
    from tools.hard_bite.robot import with_robot
    films, shots = [], []

    def on(env, arm):
        if not films:
            films.append(Film(env, (size, size), view(env, **NEAR)))
        if env.iteration % every == 0:
            e = env.eater
            now = 'bite %2.0f N  ' % e.now_bites if e.bites_on else 'mouth closes  ' if e.state == 'closed' else ''
            shots.append(np.array(label(films[0].shoot(), '%4.1f s  %sin the mouth %d of 8' % (env.iteration * env.control_dt, now, env.task_success))))
    who, w, options = WAYS[way]
    row = with_robot(who, seed, w, group, on_step=on, **options)
    title = ('card 374, told the mouth' if way == 'old' else 'new, by its own camera') + ': ' + NAMES[group]
    return row, [np.array(label(Image.fromarray(s), title, top=True)) for s in shots]


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--people', required=True); p.add_argument('--out', required=True); p.add_argument('--stills'); p.add_argument('--ways', default='old,sight')
    p.add_argument('--every', type=int, default=2); p.add_argument('--size', type=int, default=300); p.add_argument('--start', type=float, default=3.0); p.add_argument('--until', type=float, default=22.0)
    a = p.parse_args()
    people, ways = [x.split(':') for x in a.people.split(',')], a.ways.split(',')
    with ProcessPoolExecutor(4) as pool:
        done = list(pool.map(one, [(w, g, int(s), a.size, a.every) for w in ways for g, s in people]))
    for row, _ in done:
        print({k: row.get(k) for k in ('group', 'seed', 'kind', 'eaten', 'fed', 'added', 'net', 'own', 'ended', 'seconds')})
    per = 0.1 * a.every
    n = min(max(len(s) for _, s in done), int(a.until / per))
    films = [s + [s[-1]] * (n - len(s)) for _, s in done]
    frames = [np.vstack([np.hstack([f[k] for f in films[i:i + len(people)]]) for i in range(0, len(films), len(people))]) for k in range(int(a.start / per), n)]
    if a.stills:
        Image.fromarray(np.vstack([frames[min(int((float(t) - a.start) / per), len(frames) - 1)] for t in a.stills.split(',')])).save(a.out)
    else:
        images = [Image.fromarray(f) for f in frames + [frames[-1]] * 8]
        sample = np.vstack([np.array(images[int(k)])[::2, ::2] for k in np.linspace(0, len(images) - 1, 6)])
        small = [np.array(c) * f for c in ((242, 115, 26), (190, 95, 90), (120, 35, 35), (240, 235, 215)) for f in (0.55, 0.75, 0.95)]          # food, lips, mouth and teeth are small, but keep their colours
        strip = np.repeat(np.repeat(np.array(small)[None], sample.shape[1] // len(small) + 1, 1), sample.shape[0] // 6, 0)[:, :sample.shape[1]]
        palette = Image.fromarray(np.vstack([sample, strip.clip(0, 255).astype(np.uint8)])).quantize(200, method=Image.Quantize.MEDIANCUT)
        images = [i.quantize(palette=palette, dither=Image.Dither.NONE) for i in images]
        images[0].save(a.out, save_all=True, append_images=images[1:], duration=int(1000 * per / 2), loop=0, optimize=True)
