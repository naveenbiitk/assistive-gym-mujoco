"""python -m tools.gown.film 500112 "robot=1,friction=true" runs/circles "Two Sawyer arms, clamps move in small circles"        # record one run
MUJOCO_GL=egl python tools/film.py tools/gown/gown.gif --take runs/straight --take runs/circles --view 78,-12 --width 480 --height 480 --skip 8 --ms 300"""
import sys

from tools.film import Take
from tools.gown.hands import Dresser
from tools.gown.robots import ArmDresser
from tools.gown.run import settings

WORDS = {'hang': 'gown in front', 'opening to the hands': 'openings to the hands', 'up the arms': 'up both arms', 'over the shoulders': 'over the shoulders'}


class Filmed:
    def film(self):
        focus = [[x, y, z] for x in (-0.42, 0.42) for y, z in ((0.2, 1.42), (-0.72, 0.55))]
        gone = self.phase == 'let go'
        gone = gone or self.failed
        end = ('good', 'closed and let go') if self.closed else ('bad', 'not on, given up')
        self.take.add(self.env.sim.model, self.d, focus, self.TITLE, end[0] if gone else 'plain', '%2.0f s   %3.1f N   %s' % (self.t / 10, self.now, end[1] if gone else WORDS[self.phase]))


def main(person, way, out, said=''):
    way = settings(way)
    base, title = (ArmDresser, 'Two Sawyer arms, wide clamps') if way.pop('robot', 0) else (Dresser, 'Ideal hands')
    title = said or title
    run = type('Film', (Filmed, base), dict(TITLE=title))(int(person), take=Take(), after=5.0, **way).run()
    m = run.take.model
    for g in range(m.ngeom):                                                    # the scene's own robot, which stands aside unused
        if m.body(m.geom_bodyid[g]).name.startswith('robot/'):
            m.geom_matid[g], m.geom_rgba[g], m.geom_group[g] = -1, 0, 5
    run.take.save(out)
    print('held', run.held, 'after', run.after, 'closed', run.closed, 'peak', run.peak)


if __name__ == '__main__':
    main(*sys.argv[1:5])
