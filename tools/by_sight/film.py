"""The moving pictures: the scene beside what the robot sees (card 394).

    MUJOCO_GL=egl python tools/friction/friction.py cone=1,impratio=100 tools.by_sight.film frames --task "sleeve on" --person 446036 --out frames.npz
    python tools/by_sight/film.py gif --out sight.gif frames.npz [more.npz]          # needs Pillow, nothing else
"""
import argparse

import numpy as np

SIZE = (360, 320)                                                        # of each picture, width and height
DARK = (30, 41, 59)
VIEWS = {'sleeve on': dict(lookat=(0.2, -0.15, 0.95), distance=1.75, azimuth=125, elevation=-18), 'blanket': dict(lookat=(-0.15, 0.05, 0.95), distance=2.5, azimuth=38, elevation=-30)}


def draw(z, cloth, person, near, far):
    """The depth picture: near bright, person red, cloth in its colour, no reading black."""
    g = np.clip(1.15 - (z - near) / (far - near), 0.12, 1)[..., None] * (z > 0)[..., None]
    im = g * np.array([0.62, 0.66, 0.72])
    im[cloth & (z > 0)] = (g * np.array([0.42, 0.78, 0.35]))[cloth & (z > 0)]
    im[person] = (g * np.array([1.0, 0.45, 0.32]))[person]
    return (255 * im).astype(np.uint8)


def pixels(eye, Q):
    from tools.sight.camera import FOCAL, HEIGHT, WIDTH
    place, axes = eye.at
    c = (np.asarray(Q) - place) @ axes
    return np.column_stack([c[:, 0] / -c[:, 2] * FOCAL + WIDTH / 2, -c[:, 1] / -c[:, 2] * FOCAL + HEIGHT / 2])


def record(task, person, every):
    import importlib

    import mujoco
    from tools.by_sight.run import TASKS, jobs_of
    kept, state = [], {}

    def scene(m, d):
        if 'r' not in state:
            m.vis.global_.offwidth, m.vis.global_.offheight = max(m.vis.global_.offwidth, SIZE[0]), max(m.vis.global_.offheight, SIZE[1])
            state['r'], state['c'] = mujoco.Renderer(m, SIZE[1], SIZE[0]), mujoco.MjvCamera()
            for k, v in VIEWS[task].items():
                setattr(state['c'], k, v)
        state['r'].update_scene(d, state['c'])
        return state['r'].render().copy()

    def keep(m, d, eyes, lines, words, near, far):
        seen = []
        for eye, L in zip(eyes, lines):
            z, cloth, new = eye.picture
            seen.append((draw(z, cloth, new, near, far), [pixels(eye, q) for q in L]))
        kept.append((scene(m, d), seen, words))

    n = [0]

    def sleeve(u, s):
        n[0] += 1
        if n[0] % every == 0:
            off = s.log[-1][:3]
            keep(u.sim.model, u.sim.data, [s.eye], [[s.x]], ('%.0f s' % (0.1 * n[0]), 'arm found, %.1f cm off' % (0.1 * np.mean(off))), 0.35, 1.7)

    def blanket(c, phase):
        n[0] += 1
        a = c.area
        if n[0] % every == 0 and a.now is not None:
            x, y = a.chin_line()
            top = c.area.real.highest(2.0) - 0.05
            X, Y = a.strips
            e = np.column_stack([X, Y, np.full(len(X), top)]) if len(X) else np.zeros((0, 3))
            keep(c.sim.model, c.sim.data, [a.eye, a.other], [[[(x - 0.08, y, top), (x + 0.08, y, top)]], [e] if len(e) else []], ('%.0f s, %s' % (0.1 * n[0], phase), 'chin %.1f cm off' % (0.1 * abs(a.log[-1][1])) if a.heads else 'chin not seen yet'), 0.5, 2.6)
    job = next(j for j in jobs_of(task, ['camera'], [person])[0])
    row = importlib.import_module(TASKS[task]).episode(job[1], sleeve if task == 'sleeve on' else blanket)
    print({k: row[k] for k in ('good', 'up', 'peak_n')}, len(kept), 'pictures')
    return kept


def gif(paths, out, ms, colours=160):
    from PIL import Image, ImageDraw, ImageFont
    font = lambda s: ImageFont.load_default(size=s)                                                      # noqa: E731
    frames = []
    for path in paths:
        K = np.load(path, allow_pickle=True)['kept']
        for scene, seen, (when, what) in K:
            panels = [(Image.fromarray(scene), 'The scene, ' + when)]
            names = ['What the robot sees'] if len(seen) == 1 else ['Right robot looks for the chin', 'Left robot looks for the edge']
            for (im, lines), name in zip(seen, names):
                h, w = im.shape[:2]
                k = SIZE[1] / h
                im = Image.fromarray(im).resize((int(w * k), SIZE[1]), Image.Resampling.NEAREST)
                x0 = (im.size[0] - SIZE[0]) // 2 if len(seen) > 1 else int(0.45 * (im.size[0] - SIZE[0]))
                d = ImageDraw.Draw(im)
                for L in lines:
                    d.line([tuple(p * k) for p in L], fill=(255, 235, 59), width=4)
                panels.append((im.crop((x0, 0, x0 + SIZE[0], SIZE[1])), name))
            W = Image.new('RGB', (len(panels) * (SIZE[0] + 6) - 6, SIZE[1] + 26), (255, 255, 255))
            for i, (im, name) in enumerate(panels):
                W.paste(im, (i * (SIZE[0] + 6), 26))
                d = ImageDraw.Draw(W)
                d.rectangle((i * (SIZE[0] + 6), 0, i * (SIZE[0] + 6) + SIZE[0], 26), fill=DARK)
                d.text((i * (SIZE[0] + 6) + 8, 5), name, fill='white', font=font(14))
            x = SIZE[0] + 6
            d.rectangle((x, W.size[1] - 24, x + 170, W.size[1]), fill=DARK)
            d.text((x + 8, W.size[1] - 20), what, fill=(255, 235, 59), font=font(13))
            frames.append(W)
        frames += [frames[-1]] * 8
    sample = Image.new('RGB', (frames[0].size[0], 3 * frames[0].size[1]))
    for i, f in enumerate((frames[len(frames) // 5], frames[len(frames) // 2], frames[-1])):
        sample.paste(f, (0, i * f.size[1]))
    ImageDraw.Draw(sample).rectangle((0, 40, 90, 130), fill=(255, 235, 59))       # small things keep their colour, too
    palette = sample.quantize(colours, method=Image.Quantize.MEDIANCUT)
    P = [f.quantize(palette=palette, dither=Image.Dither.NONE) for f in frames]
    P[0].save(out, save_all=True, append_images=P[1:], duration=ms, loop=0, optimize=True)


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('what', choices=('frames', 'gif'))
    a.add_argument('--task', default='sleeve on')
    a.add_argument('--person', type=int)
    a.add_argument('--every', type=int, default=4)
    a.add_argument('--ms', type=int, default=130)
    a.add_argument('--out')
    a.add_argument('paths', nargs='*')
    a = a.parse_args()
    if a.what == 'gif':
        return gif(a.paths, a.out, a.ms)
    kept = record(a.task, a.person, a.every)
    K = np.empty(len(kept), object)
    K[:] = kept
    np.savez_compressed(a.out, kept=K)


if __name__ == '__main__':
    main()
