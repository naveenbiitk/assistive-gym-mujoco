"""Records what happens after letting go, for tools/film.py:

    python -m tools.let_go.film_runs <task> <person> <movement>          (writes runs/film/letgo_<task>_<person>_<movement>)

The sleeve is filmed in its own scene, from the last second in the robot's hand on; the others in the second scene (second.py, without the robots), from 10 s after letting go."""
import os
import sys

import numpy as np

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from film import Take                                                    # noqa: E402

from tools.let_go import run, second                                     # noqa: E402
from tools.let_go.moves import HELD, SECONDS, THERE, Person              # noqa: E402

NAMES = dict(arm='raises an arm', knee='draws up a knee', trunk='turns the trunk', breathe='breathes', still='lies still')
WHAT = dict(sleeve='up the arm', bib='chest covered', blanket='body covered')


def main():
    task, person, move = sys.argv[1], int(sys.argv[2]), sys.argv[3]
    t = Take()
    if task == 'sleeve':
        def eye(u, when, up):
            d, m = u.sim.data, u.sim.model
            body = np.vstack([d.xpos[m.body('human/' + k).id] for k in ('head', 'waist', 'left_hand', 'left_upperarm', 'right_upperarm')] + [d.xpos[m.body('human/head').id] + [0, 0, 0.1], d.xpos[m.body('human/left_hand').id] + [0.1, -0.1, 0.1]])
            state = 'plain' if when < 0 else 'good' if up >= 0.6 else 'bad'
            t.add(m, d, body, 'Sleeve: the robot holds it' if when < 0 else 'Sleeve: the robot lets go', state, '%.0f %% up the upper arm   %.1f s' % (100 * up, when))
        run.EYE = eye
        run.STAGES[task](person)
    else:
        got, s = run.STAGES[task](person)
        scene = second.Second(s.model, s.data)
        who, d, m = Person(scene, person, s.lying, s.dressed), scene.data, scene.model
        path, name = who.path(move), task.split(',')[0].capitalize()
        first = got['place_10s']
        for k in range(round(SECONDS / 0.2) + 1):
            if k:
                scene.lead(path, 0.2)
            when = 0.2 * k
            moved = move in ('arm', 'knee', 'trunk') and THERE <= when <= HELD
            here = first if not k else s.look(scene, moved)[0] if moved or when >= HELD + THERE else None
            focus = np.vstack([scene.pos, scene.pos + [0, 0, 0.12], d.flexvert_xpos[::7]])
            t.add(m, d, focus, '%s: the person %s' % (name, NAMES[move]), 'plain' if here is None else 'good' if here >= 0.9 else 'bad', ('' if here is None else '%.0f %% %s   ' % (100 * here, WHAT.get(task, 'of the part covered'))) + '%.0f s' % when)
    os.makedirs('runs/film', exist_ok=True)
    t.save('runs/film/letgo_%s_%d_%s' % (task.replace(', ', '_').replace(' ', '_'), person, move))


if __name__ == '__main__':
    main()
