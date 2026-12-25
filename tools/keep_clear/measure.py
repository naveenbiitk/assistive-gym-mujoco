"""What the robot's own arm does to the person, apart from the spoon and the bite, and how near it comes (card 410).

Card 399 noted only the largest normal force of the robot's links. Here every physics step says how hard links and fingers press
(all their contacts on the person added as vectors, piece by piece of the person, then the sizes), and how hard spoon and robot push or
pull the head as a whole (``net``), each with how long at a time it is above 10 and 15 N. The distances are the true ones between the
links' shapes and the person's. They are for the record only: the robot never gets them.
"""
import mujoco
import numpy as np

from tools.hard_bite.measure import Push as Before

LIMITS = (10.0, 15.0)
TOUCH = 0.5                                                   # N: less than this does not count as a touch
SEES = 0.25                                                   # m: farther than this is not measured


def longest(x, limit):
    """The most steps one after the other in which ``x`` is above ``limit``."""
    above = np.r_[0, (np.asarray(x) > limit).astype(int), 0]
    edges = np.flatnonzero(np.diff(above))
    return int((edges[1::2] - edges[::2]).max()) if len(edges) else 0


class Push(Before):
    holder = None

    def __init__(self, sim, human, tool, eater, front, robot=()):
        super().__init__(sim, human, tool, eater, front, robot)
        self.arm, self.arm_on = [], (0.0, None)
        m = sim.model
        self.links = np.array(sorted(robot), dtype=int)
        name = lambda g: m.geom(g).name or m.body(m.geom_bodyid[g]).name                    # noqa: E731
        solid = [g for g in human if m.geom_contype[g]]
        face = np.array(['mouth_' in name(g) for g in solid])
        self.body, self.face = np.array(solid)[~face], np.array(solid)[face]
        self.short = {int(g): (m.body(m.geom_bodyid[g]).name if g in set(self.links) else name(g)).split('/')[-1].replace('j2s7s300_', '') for g in [*self.links, *solid]}
        self.seg = np.zeros(6)
        self.near = {'body': (SEES, None, 0.0), 'face': (SEES, None, 0.0)}

    def __call__(self):
        super().__call__()
        d, m = self.sim.data, self.sim.model
        on = {}
        if d.ncon:
            k = self.kind[d.contact.geom[:d.ncon]]
            for i in np.flatnonzero((k == 21).any(1) & ((k > 0) & (k < 20)).any(1)):
                c = d.contact[int(i)]
                if c.efc_address < 0:
                    continue
                mujoco.mj_contactForce(m, d, int(i), self.buffer)
                first = k[i, 0] < 20
                who, link = (c.geom[0], c.geom[1]) if first else (c.geom[1], c.geom[0])
                f = (-1 if first else 1) * (c.frame.reshape(3, 3).T @ self.buffer[:3])
                on[int(who)] = on.get(int(who), 0) + f
        size = sum(float(np.linalg.norm(f)) for f in on.values())
        if size > self.arm_on[0]:
            self.arm_on = size, '%s on %s at %.1f s' % (self.short[int(link)], '+'.join(self.short[g] for g in on), d.time)
        self.arm.append(size)
        if self.holder is not None:
            self.holder()

    def look(self):
        """Once in every control step."""
        m, d = self.sim.model, self.sim.data
        for part, geoms in (('body', self.body), ('face', self.face)):
            gap = np.linalg.norm(d.geom_xpos[self.links][:, None] - d.geom_xpos[geoms][None], axis=2) - m.geom_rbound[self.links][:, None] - m.geom_rbound[geoms][None]
            least, who, when = self.near[part]
            order = np.argwhere(gap < least)
            for i, j in order[np.argsort(gap[tuple(order.T)])]:
                if gap[i, j] < least:
                    x = mujoco.mj_geomDistance(m, d, int(self.links[i]), int(geoms[j]), least, self.seg)
                    if x < least:
                        least, who, when = x, '%s-%s' % (self.short[int(self.links[i])], self.short[int(geoms[j])]), d.time
            self.near[part] = least, who, when

    def row(self):
        dt = self.sim.timestep
        out = dict(arm=round(max(self.arm, default=0.0), 2), arm_on=self.arm_on[1] or '', arm_touch_s=round(dt * sum(f > TOUCH for f in self.arm), 2))
        for limit in LIMITS:
            for name, x in (('arm', self.arm), ('net', self.net), ('added', self.added)):
                out['%s_s_%d' % (name, limit)] = round(dt * longest(x, limit), 3)
        for part, (x, who, when) in self.near.items():
            out['near_%s_mm' % part] = round(1000 * x, 1)
            out['near_%s_who' % part] = '' if who is None else '%s at %.1f' % (who, when)
        return out
