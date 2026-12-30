"""Makes the picture of one run: python robot_film.py <person> out.gif"""
import sys

import numpy as np

import gripper
from film import Film, sheet
from robot import RobotScene, robotic
from scene import SKIN, Scene, draw

SAY = {'settle': 'A Franka Panda arm holds the belt with a gripper that wraps', 'in behind the back': 'In between the back and the backrest', 'round the waist': 'The gripper bends round the waist, under the arms',
       'close the buckle': 'The buckle closes on touch', 'tighten': 'A small motor in the buckle pulls the strap tight', 'let go': 'The magnets let go', 'open': 'The gripper opens', 'back round the waist': 'The gripper opens', 'out': 'The robot moves away',
       'hands away': 'The belt stays on', 'stays on': 'The belt stays on', 'pull': 'Pull on the four handles, 150 N', 'stop pulling': 'The belt still holds'}


def main(person, out):
    who = draw(person) if person >= 0 else {}
    s = Scene(who)
    belt = dict(length=s.waist + 2 * np.pi * SKIN + 0.10)
    s = Scene(who, belt)
    P, room = gripper.way(s)
    s = RobotScene(who, belt, P)
    wide, near = ((-0.42, 0.05, 0.74), 2.05, 152, -24), ((-0.05, -0.10, 0.76), 1.15, 140, -18)

    def cam(s):
        u = np.clip((s.d.time - 6) / 3, 0, 1)
        u = u * u * (3 - 2 * u)
        return [np.array(wide[0]) * (1 - u) + np.array(near[0]) * u] + [wide[k] * (1 - u) + near[k] * u for k in (1, 2, 3)]
    f = Film(cam, size=(560, 420), every=5)
    r = robotic(s, watch=lambda q: f(q, lambda s: SAY.get(s.stage, s.stage)))
    print(person, s.who, s.why, bool(r))
    for g in range(s.m.ngeom):
        if s.m.geom(g).name.startswith('furniture/wheelchair_visual'):
            s.m.geom_rgba[g, 3] = 0.12
    for k in range(24):
        f.cam = ((0, -0.12, 0.78), 1.0, 140 + k * 15, -14)
        f(s, 'All round the waist (chair see-through)', True)
    f.save(out, ms=110, colors=96)
    sheet(f.frames, out[:-3] + 'png', 16, 4)


if __name__ == '__main__':
    main(int(sys.argv[1]), sys.argv[2])
