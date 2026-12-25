"""Two Stretch robots lay a towel over one part of a person in bed, as in a bed bath, let go and move away.

The people, their poses, the bed, the robots and the way of moving are the blanket task's (tools/blanket_cover). New: a small towel
that has to end over one part of the body, with both its ends in the right place. Not real: as there (ideal grip, the person does not
move, the robots know the body's shape, the towel passes through the robots).
"""
from dataclasses import dataclass, replace
from typing import Optional

import numpy as np

from tools.blanket_cover.scene import Area, Cover
from tools.blanket_cover.scene import Way as BlanketWay
from tools.blanket_cover.scene import person                              # noqa: F401  (the same people)

TARGETS = {'chest': ('chest', 'pecs'), 'middle': ('waist', 'hips', 'thigh'), 'lower legs': ('shin', 'foot')}


@dataclass(frozen=True)
class Way(BlanketWay):
    """The blanket's way with a towel. ``edge`` counts from the target's end nearer the head: negative means past it."""
    width: float = 1.2
    length: float = 0.7
    inset: float = 0.2
    density: float = 0.45
    friction: float = 0.45
    edge: float = -0.05
    chin: Optional[float] = 0.04           # but it stays this far below the chin, m; None: it does not look at the chin
    fit: Optional[float] = None            # closer than that to the chin, down to 5 mm, if else less than this share of the target lies below the towel's edge: broad shoulders reach up beside the neck (card 418)
    least: float = 0.005                   # but with ``fit`` never closer to the chin than this, m (card 424)
    evenly: bool = False                   # the towel's middle goes over the target's middle, instead of its edge a fixed way past the target's end


class Target(Area):
    """The body seen from above, with one part of it as the target."""

    def aim(self, target, way):
        self.goal = self.body & np.array([[any(q.endswith(v) for v in TARGETS[target]) for q in row] for row in self.part])
        self.rest = self.body & ~self.goal
        along = self.y[self.goal.any(axis=0)]
        self.low, self.top_end = float(along.min()), float(along.max())
        self.face = self.chin_x, self.chin
        self.chin_x, self.head_y = self.x[self.goal.any(axis=1)], self.top_end    # the run stops the towel's edge at the target's end, not at the chin
        self.chin = np.full(len(self.chin_x), self.top_end)
        across = self.x[self.goal.any(axis=1)]
        self.middle = float(across[0] + across[-1]) / 2

    def look(self, head_only=False):
        """(share of the target that is covered, share of the head that is covered)."""
        over = self.sheet(self.head if head_only else None) > self.top - 0.01
        if head_only:
            return None, float(over[self.head].mean())
        self.last = over
        return float(over[self.goal].mean()), float(over[self.head].mean())

    def bare(self):
        return dict(rest_covered=float(self.last[self.rest].mean()))


class Lay(Cover):
    def __init__(self, seed: int, target: str, way: Way = Way()):
        super().__init__(seed, way)
        self.target, self.area.__class__ = target, Target
        self.area.aim(target, way)
        if way.fit is not None and way.chin is not None:
            y, chin = np.broadcast_to(self.area.y, self.area.goal.shape)[self.area.goal], float(self.area.face[1].min())
            if way.notch and target == 'chest':                         # the same with the cut-out: how much of the chest lies below an edge of that shape
                side = np.broadcast_to(self.area.x[:, None], self.area.goal.shape)[self.area.goal] - self.area.face[0].mean()
                y = y - np.interp(np.abs(side), way.notch[1:], [0.0, way.notch[0]])
            self.way = replace(self.way, chin=float(np.clip(chin - np.quantile(y, way.fit), way.least, way.chin)))
        if way.only_high and target == 'middle' and not self.low:       # the longest towel, no chin and no far end near: with the bed where it was, it goes as before
            self.way = replace(self.way, follow=0.0, early=0.0)
        if way.notch and target == 'chest':                             # the cut-out goes to the neck, not to the middle of the chest: on the side they are up to 14 cm apart
            self.area.middle = float(self.area.face[0].mean())
        if way.evenly:                                                  # the same free piece of towel at both ends of the target
            self.way = replace(self.way, edge=-max(0.0, (way.length - (self.area.top_end - self.area.low)) / 2))

    def gap(self):
        """How far (m) the towel's edge still is from where it stops; the run stops at ``edge``."""
        to_end = super().gap()
        if self.way.chin is None:
            return to_end
        V = self.sim.data.flexvert_xpos[self.ny - 1::self.ny]
        k, (x, y) = np.argsort(V[:, 0]), self.area.face
        to_chin = float((y + self.off[1] - np.interp(x + self.off[0], V[k, 0], V[k, 1])).min())
        return min(to_end, to_chin - self.way.chin + self.way.edge)
