"""PPO leads the hand, the planner places the arm (card 422).

    tools.compare.run --task "sleeve on" --methods "both=POLICY.npz" --people 441000-441099 --out rows.csv

PPO (card 400) senses only what is seen from the robot's hand and says only where the hand goes. The planner of card 413 says how the rest of the arm goes. At the start the planner looks at the script's
path, as in card 413: if a link would come closer to the person than ``ask`` (m), it plans a chain of postures and the arm changes its posture in the air. Then PPO leads the hand, and the rest of
the arm goes along the chain, at the place nearest to where the hand is. PPO's clock stands meanwhile, and what it remembers of the hanging sleeve starts anew. Where nothing is planned it is PPO alone.
"""
import numpy as np

from tools.compare.rl import FAR, UP, Policy, Senses, layers
from tools.posture.method import Posture


class Both(Posture):
    def __init__(self, name, u, way, person, robot):
        path, *more = name.split('|')
        super().__init__('|'.join(['plan', *more]), u, way, person)
        if path not in Policy._seen:
            Policy._seen.clear()
            Policy._seen[path] = dict(np.load(path))
        self.w, self.robot, self.senses, self.began, self.force = Policy._seen[path], robot, None, 0, 0.0

    def places(self):
        """Where the hand is at each posture of the chain."""
        out = []
        for q in self.t.way:
            self.arm.set(q)
            out.append(self.arm.at().copy())
        return np.array(out)

    def nearest(self):
        """The place on the chain nearest to the hand; it only goes on. PPO does not go back in front of the finger tips first, as the script does, so it looks at the whole rest of the chain."""
        self.k += int(np.argmin(np.linalg.norm(self.hands[self.k:] - self.u.sim.data.site_xpos[self.u.ee_site], axis=1)))
        return self.t.marks[self.k]

    def action(self):
        u, t = self.u, self.t
        if self.first:
            self.first = False
            self.arm.see()
            self.arm.set(u.sim.data.qpos[u.robot_qadr])
            self.at_first = self.arm.room()[:-2]
            from tools.posture.method import path_ahead
            now = path_ahead(u, t, self.arm)[3][:, :-2].min()
            t.offset = None
            self.log['asked'] = round(100 * float(now), 1)
            if now < self.v['ask']:
                self.plan(air=True)
        if self.still > 0 or self.before:                               # thinks, or changes its posture
            return super().action()
        if self.senses is None:
            self.senses, self.began = Senses(u, self.robot, t.wrong), u.iteration if self.plans else 0
            if t.way is not None:
                self.hands, self.k = self.places(), 0
                t.mark = self.nearest
        s = self.senses
        s.force = self.force
        x = s.see()
        x[-7] = (u.iteration - self.began) / 300
        if s.ring >= UP:
            return np.zeros(u.action_robot_len, np.float32)
        s.act = np.clip(layers(self.w, x), -1, 1)
        return np.clip(t._move(FAR * s.act, u.sim.data), -1, 1)

    def felt(self, info):
        self.force = float(info['total_force_on_human_newtons'])
