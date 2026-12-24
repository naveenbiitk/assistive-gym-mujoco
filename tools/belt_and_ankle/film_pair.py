"""Films ways side by side on one person, with the force on the person.
    python film_pair.py ankle 6013 out.gif "Before=stretch|aside=0.12|rules=1|wrong=0.02|lift=0.03" "Now=stretch|aside=0.12|rules=1|wrong=0.02|lift=0.03|touchy=1"
    python film_pair.py belt 4035 out.gif "The robot was told the waist 2 cm and its girth 5 % wrong=robot|rules=1|..." """
import os
import sys

import mujoco
import numpy as np
from PIL import Image, ImageDraw, ImageFont

FROM = {'ankle': 'leg up', 'belt': 'in behind the back'}                   # what comes before is left out
SAY = {'leg up': 'The person lifts the leg, only 3 cm', 'under the leg': 'The towel goes in under the heel', 'down': 'The towel goes in under the heel', 'leg down on the towel': 'The leg comes down', 'tray out': 'The tray slides out',
       'leg rests': 'The leg rests with its whole weight', 'stays': 'The end', 'back out': 'It feels the towel is held back: out again', 'leg down again': 'The leg comes down on the bed', 'leg rests between': 'The leg rests, then once more',
       'in behind the back': 'In between back and backrest', 'round the waist': 'The gripper bends round the waist', 'close the buckle': 'The buckle closes on touch', 'down to the waist': 'Down to the waist',
       'tighten': 'A motor in the buckle pulls the strap tight', 'let go': 'The magnets let go', 'open': 'The gripper opens', 'back round the waist': 'The gripper opens', 'out': 'The robot moves away',
       'hands away': 'The belt stays on', 'stays on': 'The belt stays on', 'pull': '150 N pull on the handles', 'stop pulling': 'The belt still holds'}


def shoot(task, person, title, way, size, every):
    import run
    frames, font, big, state = [], ImageFont.load_default(size=17), ImageFont.load_default(size=19), dict(n=0, ren=None, on=False)

    def watch(s):
        state['on'] = state['on'] or s.stage == FROM[task]
        state['n'] += 1
        if not state['on'] or state['n'] % every:
            return
        if state['ren'] is None:
            state['ren'] = mujoco.Renderer(s.m, 810, 1080)
        c = mujoco.MjvCamera()
        c.lookat[:], c.distance, c.azimuth, c.elevation = ([s.heel0[0] - 0.08, s.heel0[1], 0.79], 0.80, 124, -14) if task == 'ankle' else ([-0.08, -0.08, 0.76], 1.35, 142, -20)
        state['ren'].update_scene(s.d, camera=c)
        im = Image.fromarray(state['ren'].render()).resize(size, Image.LANCZOS)
        most = s.peak['person'] if task == 'ankle' else s.person
        d = ImageDraw.Draw(im)
        d.rectangle((0, 0, size[0], 54), fill='white')
        d.text((8, 4), title, font=big, fill=(20, 20, 25))
        d.text((8, 29), SAY.get(s.stage, s.stage), font=font, fill=(70, 70, 80))
        d.rectangle((0, size[1] - 30, size[0], size[1]), fill='white')
        d.text((8, size[1] - 26), ('Hardest press so far: %.0f N' if task == 'ankle' else 'Hardest press of robot and open belt: %.0f N') % most, font=font, fill=(190, 30, 30) if most > 10 else (30, 110, 50))
        frames.append(im)
    print({k: v for k, v in run.episode((person, way), watch).items() if v != ''}, flush=True)
    return frames


if __name__ == '__main__':
    task, person, out = sys.argv[1], int(sys.argv[2]), os.path.abspath(sys.argv[3])
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), task))
    size, every = ((440, 330), 3) if task == 'ankle' else ((560, 420), 5)
    parts = [shoot(task, person, *w.split('=', 1), size, every) for w in sys.argv[4:]]
    films = []
    for k in range(max(map(len, parts))):
        f = Image.new('RGB', (len(parts) * (size[0] + 6) - 6, size[1]), 'white')
        for i, p in enumerate(parts):
            f.paste(p[min(k, len(p) - 1)], (i * (size[0] + 6), 0))
        films.append(f)
    pal = films[len(films) // 2].quantize(120)
    films = [f.quantize(120, palette=pal, dither=0) for f in films]
    films[0].save(out, save_all=True, append_images=films[1:], duration=[110] * (len(films) - 1) + [2500], loop=0, optimize=True)
