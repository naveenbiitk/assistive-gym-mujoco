"""Is the second scene (second.py) the same as the first?

    ASSISTIVE_FRICTION=true ASSISTIVE_BODY=real python -m tools.let_go.check same blanket 3100-3103
    ASSISTIVE_FRICTION=true ASSISTIVE_BODY=real python -m tools.let_go.check drag "towel, chest" 3100

'same': 10 s more in the task's own scene, robots parked, against 10 s in the second one with a person who does nothing.
'drag': the whole person is moved 5 cm along the bed in 2 s. How far does the cloth over the body go along? With the right speed, and with bodies that are only put somewhere else.
"""
import sys

import numpy as np

from tools.let_go import run, second
from tools.let_go.moves import Person, share


def main():
    what, task, people = sys.argv[1:]
    for p in run.people_of(people):
        got, s = run.STAGES[task](p)
        scene = second.Second(s.model, s.data, getattr(s, 'compiled', None))
        who, before = Person(scene, p, s.lying, s.dressed), s.data.flexvert_xpos.copy()
        if what == 'same':
            scene.lead(who.path('still'), 10.0)
            here = s.look(scene, False)[0]
            two = scene.data.flexvert_xpos.copy()
            one, there = s.longer(10.0)
            print('%s %d (%s): in place at 10 s %.3f; at 20 s, own scene %.3f, second scene %.3f | the cloth moved %.1f and %.1f mm (mean); between the two %.1f mm' % (
                task, p, got['kind'], got['place_10s'], there, here, *(1000 * np.linalg.norm(a - b, axis=1).mean() for a, b in ((one, before), (two, before), (one, two)))), flush=True)
            continue

        def path(t):
            P, Q = who.path('still')(t)
            return P + share(t)[:, None, None] * [0, 0.05, 0], Q
        over = before[:, 2] > 0.76 + 0.12                                # cloth that lies on the body, not on the mattress
        for name, speed in (('with the right speed', True), ('only put there', False)):
            scene.back()
            if speed:
                scene.lead(path, 2.0)
            else:
                m, d, h = scene.model, scene.data, scene.model.opt.timestep
                import mujoco
                P, Q = path(h * np.arange(round(2 / h)))
                for a, b in zip(P, Q):
                    scene._put(a, b)
                    d.qvel[(scene.v0[:, None] + np.arange(6)).ravel()] = 0
                    mujoco.mj_step(m, d)
            print('%s %d, %s: the person moved 50 mm, the cloth over the body %.0f mm (middle)' % (task, p, name, 1000 * np.median((scene.data.flexvert_xpos - before)[over, 1])), flush=True)


if __name__ == '__main__':
    main()
