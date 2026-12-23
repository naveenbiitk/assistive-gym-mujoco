"""Films the simulated person's parts close up, the old body on the left, the new one on the right (card #375).

    MUJOCO_GL=egl python tools/body/film.py <folder> [male|female] [part ...]
"""
import os
import sys

import mujoco
import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from assistive_mujoco.envs.human_creation import BodySize, human_spec                                    # noqa: E402
from measure import REAL, measure                                                                        # noqa: E402

W, H, N, MS = 440, 470, 60, 90
LEG = ('right_thigh', 'right_shin', 'right_foot')
# part: (title, bodies to show (None: all), where to look (joint, and up from it, m), camera distance, looks down by, joints that move (from, to), measure)
PARTS = {
    'whole': ('The whole body', None, ('j_right_hip_x', -0.07), 2.75, -6, {}, None),
    'hips': ('Hips and buttocks', ('hips', 'waist', 'right_thigh', 'left_thigh', 'right_shin', 'left_shin'), ('j_right_hip_x', -0.06), 0.95, -10, {'j_right_hip_x': (0, -55), 'j_right_knee': (0, 60)}, None),
    'thigh': ('Thigh', LEG[:2] + ('hips',), ('j_right_hip_x', -0.22), 0.85, -8, {}, 'thigh'),
    'knee': ('Knee, bending', LEG[:2], ('j_right_knee', -0.03), 0.72, -8, {'j_right_knee': (0, 95)}, 'knee'),
    'calf': ('Calf', LEG, ('j_right_knee', -0.19), 0.80, -8, {}, 'calf'),
    'ankle': ('Ankle, moving', LEG[1:], ('j_right_ankle_x', 0.03), 0.60, -10, {'j_right_ankle_x': (-30, 30)}, 'ankle'),
    'foot': ('Foot', LEG[1:], ('j_right_ankle_x', -0.02), 0.70, -28, {}, 'foot_long')}


def scene(gender, size):
    s = human_spec(gender, size, rgba=(0.86, 0.66, 0.53, 1.0))
    s.body('chest').pos = [0, 0, 1.2]
    s.visual.headlight.ambient, s.visual.headlight.diffuse, s.visual.headlight.specular = [0.42] * 3, [0.38] * 3, [0.05] * 3
    s.visual.global_.offwidth, s.visual.global_.offheight, s.visual.global_.fovy = W * 2, H * 2, 40
    s.visual.map.znear = 0.005
    s.add_texture(name='sky', type=mujoco.mjtTexture.mjTEXTURE_SKYBOX, builtin=mujoco.mjtBuiltin.mjBUILTIN_GRADIENT, rgb1=[0.97, 0.98, 1.0], rgb2=[0.86, 0.90, 0.94], width=64, height=384)
    s.worldbody.add_light(pos=[1.5, -2.0, 3.0], dir=[-0.4, 0.55, -0.75], diffuse=[0.45] * 3, specular=[0.1] * 3, type=mujoco.mjtLightType.mjLIGHT_DIRECTIONAL, castshadow=False)
    m = s.compile()
    return m, mujoco.MjData(m)


def font(size):
    try:
        return ImageFont.truetype('DejaVuSans.ttf', size)
    except OSError:
        return ImageFont.load_default()


def film(part, gender, folder):
    title, show, (joint, up), far, tilt, moves, number = PARTS[part]
    sizes, shots = (BodySize(), BodySize(shape='real')), []
    says = ['', '']
    if number:
        real = REAL[gender][number]
        says = ['%s %.0f cm' % ('long' if number == 'foot_long' else 'around', measure(gender, s)[number]) for s in sizes]
        says = [x + (', real people %.0f' % real[0] if real and i else '') for i, x in enumerate(says)]
    seen = []
    for size in sizes:
        m, d = scene(gender, size)
        if show:
            for g in range(m.ngeom):
                if m.body(m.geom_bodyid[g]).name not in show:
                    m.geom_rgba[g, 3] = 0
        out, opt = [], mujoco.MjvOption()
        opt.geomgroup[:] = [1, 1, 1, 0, 0, 0]
        with mujoco.Renderer(m, H * 2, W * 2) as r:
            for k in range(N):
                u = 0.5 - 0.5 * np.cos(2 * np.pi * k / N)
                for j, (a, b) in moves.items():
                    d.qpos[m.jnt_qposadr[m.joint(j).id]] = np.radians(a + (b - a) * u)
                mujoco.mj_forward(m, d)
                if k == 0:
                    p = d.xanchor[m.joint(joint).id] + [0, 0, up]
                    p[0] = 0 if part in ('whole', 'hips') else p[0]
                    p[1] -= 0.09 if part == 'foot' else 0
                cam = mujoco.MjvCamera()
                cam.lookat, cam.distance, cam.elevation, cam.azimuth = p, far, tilt, 60 + 360 * k / N
                r.update_scene(d, cam, opt)
                out.append(Image.fromarray(r.render()).resize((W, H), Image.LANCZOS))
                if k % 15 == 0:
                    r.enable_segmentation_rendering()
                    r.update_scene(d, cam, opt)
                    seg = r.render()[:, :, 0]
                    r.disable_segmentation_rendering()
                    ys, xs = np.where(seg >= 0)
                    seen.append(((seg >= 0).mean(), xs.min() / seg.shape[1], xs.max() / seg.shape[1], ys.min() / seg.shape[0], ys.max() / seg.shape[0]))
        shots.append(out)
    frames = []
    for a, b in zip(*shots):
        f = Image.new('RGB', (2 * W + 6, H + 62), 'white')
        f.paste(a, (0, 62)), f.paste(b, (W + 6, 62))
        t = ImageDraw.Draw(f)
        t.text((10, 6), title, fill=(20, 30, 45), font=font(22))
        t.text((10, 36), 'Before' + (': ' + says[0] if says[0] else ''), fill=(150, 60, 40), font=font(17))
        t.text((W + 16, 36), 'Now' + (': ' + says[1] if says[1] else ''), fill=(20, 110, 70), font=font(17))
        frames.append(f)
    path = os.path.join(folder, '%s.gif' % part if gender == 'male' else '%s-%s.gif' % (part, gender))
    pal = frames[0].quantize(128, method=Image.Quantize.MEDIANCUT)
    q = [f.quantize(128, palette=pal, dither=Image.Dither.NONE) for f in frames]
    q[0].save(path, save_all=True, append_images=q[1:], duration=MS, loop=0, optimize=True)
    seen, light = np.array(seen), np.mean([np.asarray(f.convert('L')).mean() for f in frames[::10]])
    print('%-8s %5.0f kB  fills %2.0f %%  left %.2f right %.2f top %.2f bottom %.2f  brightness %.0f  %s | %s' % (part, os.path.getsize(path) / 1e3, 100 * seen[:, 0].mean(), seen[:, 1].min(), seen[:, 2].max(), seen[:, 3].min(), seen[:, 4].max(), light, *says))


if __name__ == '__main__':
    folder, rest = sys.argv[1], sys.argv[2:]
    gender = rest.pop(0) if rest and rest[0] in REAL else 'male'
    os.makedirs(folder, exist_ok=True)
    for part in rest or PARTS:
        film(part, gender, folder)
