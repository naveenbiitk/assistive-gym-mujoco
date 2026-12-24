"""Films the Stretch robot.   python film_robot.py 2002 out          one person (-1: Dot's), the whole task
                             python film_robot.py 13 out 'stretch|aside=0.12'      another way
                             python film_robot.py "2002:Tall;2024:Broad;..." out      up to four people beside each other, from the lifting of the leg on"""
import os
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from film import Film                                                                                    # noqa: E402
from run import episode                                                                                  # noqa: E402

WORDS = {'settle': 'The towel lies on a ribbed board', 'tray under the towel': 'The robot slides a thin smooth tray under it', 'lift': '... and lifts it: nothing is glued or tied',
         'back': '... and lifts it: nothing is glued or tied', 'along the bed': 'It drives along the bed', 'low beside the leg': 'It waits beside the leg', 'leg up': 'The person lifts the leg',
         'under the leg': 'The towel goes in under the ankle', 'down': 'The towel goes in under the ankle', 'leg down on the towel': 'The leg comes down on the towel', 'tray out': 'The tray slides out',
         'leg rests': 'The leg rests with its whole weight', 'stays': 'The towel stays under the ankle'}
AT_THE_LEG = list(WORDS)[5:]


def whole(person, way='stretch'):
    look = [None]
    words = {**WORDS, **({'leg up': 'The person lifts the leg, a little to the outside'} if 'aside' in way else {})}

    def camera(s):
        t = s.tray_at()
        goal = np.array([s.heel0[0] - 0.10, s.heel0[1] - 0.02, 0.80, 0.98, 126, -19] if s.stage in AT_THE_LEG else [t[0] - 0.12, t[1] + 0.10, 0.80, 1.55, 132, -20])
        look[0] = goal if look[0] is None else look[0] + (goal - look[0]) * 0.10
        return look[0][:3], *look[0][3:]
    f = Film(camera, size=(640, 480), every=2)
    print(episode((person, way), watch=lambda s: f(s, text=lambda s: words[s.stage])))
    return f


def close(person, label):
    f = Film(lambda s: (np.array([s.heel0[0] - 0.08, s.heel0[1], 0.80]), 0.86, 124, -19), size=(420, 315), every=2)
    print(episode((person, 'stretch'), watch=lambda s: f(s, text=label) if s.stage in AT_THE_LEG[1:] else None))
    return f.frames


if __name__ == '__main__':
    who, out = sys.argv[1:3]
    if ':' not in who:
        film = whole(int(who), *sys.argv[3:4])
    else:
        four, film = [close(int(p), x) for p, x in (w.split(':') for w in who.split(';'))], Film(None)
        for k in range(max(map(len, four))):
            film.frames.append(Image.new('RGB', (844, 634), 'white'))
            for i, f in enumerate(four):
                film.frames[-1].paste(f[min(k, len(f) - 1)], (i % 2 * 424, i // 2 * 319))
    film.save(out + '.gif', ms=100, colors=96)
