"""An ideal hand instead of the robot: the cup goes where it is told, once told the face, once by sight (card 364)."""
import numpy as np

from tools.drinking.cups import RIM_HEIGHT, RIM_RADIUS
from tools.drinking.way import cup_pose
from tools.sight.eyes import Eyes
from tools.sight.way import PatientSips


class PatientHand:
    def __init__(self, env, source=None, **kw):
        self.env = env
        pos, turned = env.wanted
        lip = pos + RIM_HEIGHT * turned.apply([0, 1, 0]) + RIM_RADIUS * np.array([0, 1.0, 0])
        self.way = PatientSips(env, lip, [0, 1.0, 0], source=source, **kw)

    def __call__(self):
        self.env.lead(*cup_pose(*self.way.next()))
        return np.zeros(self.env.action_robot_len)

    def report(self):
        return dict(pauses=self.way.pauses, stage=self.way.stage)


class SeeingHand(PatientHand):
    """The hand knows where it holds the cup, but not where the face is. The robot is not in the picture."""

    def __init__(self, env, **kw):
        self.eyes = Eyes(env, env.sim_seed, watch_cup=False)
        super().__init__(env, source=self.eyes.face, **kw)
        self.ready, self.errors = False, []

    def __call__(self):
        f = self.eyes.finder
        if not self.ready or self.env.iteration % 2 == 0:
            self.eyes.look(learn=f.R is None or np.linalg.norm(self.way.lip - f.mouth()) > 0.12)
        if not self.ready:
            if f.R is not None and f.merit < f.SURE:
                f.forget()
            self.ready = f.R is not None and f.seen >= 6
            return np.zeros(self.env.action_robot_len)
        self.errors.append(np.linalg.norm(f.mouth() - self.env.target_pos))
        return super().__call__()

    def report(self):
        return dict(super().report(), mouth_mm=round(1000 * float(np.median(self.errors)), 1) if self.errors else -1.0)

    def close(self):
        self.eyes.close()
