"""The gown with the bib's lock (card 407): each upper back corner carries a stiff tab with a magnet, and the hands bring the two tips together behind the neck.

In hands.py the strap closes by itself as soon as the corners are within 20 cm, at the length that is left, and never opens. Here nothing holds until the two tips are within 8 mm of each other;
the magnets then hold up to 6 N and open above that (the numbers of tools/bib_place). A tab lies in the clamp's line and reaches ``tab`` m beyond the corner while the clamp holds it. Once it is let go
the two tabs are a chain round the neck, as long as both together; that they are stiff no longer counts then, and the cloth of the gown does not touch them.

    python -m tools.gown.run --people 518000-518035 --ways "friction=true;friction=true,lock=1" --out rows.csv
"""
import numpy as np

from tools.gown.hands import Dresser
from tools.gown.robots import ArmDresser
from tools.gown.scene import SIDES

TIP, CATCH, HOLD, GRAMS = 0.006, 0.008, 6.0, 12.0             # half the thickness of a tip (m), the gap at which the magnets catch (m), what they hold (N), the weight of a tab: as in tools/bib_place/scene.py
LOCK = dict(tab=0.07, magnet=HOLD, short=0.02, vlock=0.05, lock_time=15.0, meet=0.02)     # length of a tab (m); how far from the middle the tips wait (m); their speed (m/s); s; how far behind the corners' place they meet (m)


class Locked:
    """Goes before Dresser or ArmDresser."""

    def __init__(self, number, take=None, **way):
        self.caught, self.gave, self.magnet_n, self.tips_apart = False, False, 0.0, 9.0
        super().__init__(number, take, **dict(LOCK, **way))
        m, k = self.env.sim.model, [self.env.sim.model.body(self.g.n('v%d' % self.g.corner(s))).id for s in SIDES]
        for b in k:                                                                          # the tabs' weight hangs at the corners
            m.body_mass[b] += GRAMS / 1000
            m.body_invweight0[b, 0] = 1 / m.body_mass[b]
            m.dof_invweight0[m.body_dofadr[b]:m.body_dofadr[b] + 3] = 1 / m.body_mass[b]

    # ---------------------------------------------------------------- the lock
    def clamp(self, s):
        """Where the clamp really is and which way its width points: a robot's follows the script only nearly, and knows it from its joints."""
        if hasattr(self, 'robot'):
            c = self.robot[s]['clamp']
            return self.d.xpos[c].copy(), self.d.xmat[c].reshape(3, 3)[:, 2].copy()
        return self.hand[s].copy(), self.width[s].copy()

    def tip(self, s):
        x, along = self.clamp(s)
        return x + (self.long[s] + self.way['tab']) * along

    def press(self):
        """Asked at every physics step: the place to look at the magnets too."""
        if self.phase == 'lock' and not self.caught and not self.gave:
            a, b = (self.tip(s) for s in SIDES)
            self.tips_apart = min(self.tips_apart, float(np.linalg.norm(a - b)) - 2 * TIP)
            if self.tips_apart < CATCH:
                m = self.env.sim.model
                chain = 2 * self.way['tab'] + 2 * TIP + CATCH
                self.around = float(self.d.ten_length[self.g.neck])                            # the way between the corners round the neck now; more than the chain would be a jerk
                m.tendon_range[self.g.neck], m.tendon_rgba[self.g.neck, 3], m.tendon_group[self.g.neck] = [0, max(chain, self.around)], 1, 0
                self.caught = self.closed = True
        elif self.caught and not self.gave:
            pull = self.g.strap_on_neck() / 2
            self.magnet_n = max(self.magnet_n, pull)
            if pull > self.way['magnet']:
                self.env.sim.model.tendon_range[self.g.neck] = [0, 9.0]
                self.gave, self.closed = True, False
        return super().press()

    # ---------------------------------------------------------------- the script
    def over(self):
        """Over the shoulders as in hands.py, but the corners stop a tab's length from the middle; then the two tips go to one place behind the neck until the magnets catch."""
        w, self.phase = self.way, 'over the shoulders'
        w['over'], long, tab = w['tab'] + w['short'], self.long, w['tab']
        begin = {s: (self.hand[s].copy(), self.hand[s] + long[s] * self.width[s]) for s in SIDES}
        at, give, best, last = 0.0, 0.0, 1.0, self.t
        softer = lambda g: float(np.clip(g + (0.02 if self.felt > 0.5 * (w['calm'] + w['stop']) else -0.005), 0, w['give']))      # noqa: E731  a tight gown: back down the arm
        behind = lambda: max(np.linalg.norm(self.goal[s] - self.hand[s]) + long[s] * np.linalg.norm(self.look[s] - self.width[s]) for s in SIDES)      # noqa: E731
        for _ in range(int(w['tie'] * 10)):
            for s in SIDES:
                goal, self.look[s], far = self.over_place(s, at, give, *begin[s])
                self.goal[s] = self.keep_clear(goal, self.look[s], long[s])
            self.step()
            give = softer(give)
            if behind() < 0.04:
                at = min(1.0, at + w['vover'] * 0.1 / far * self.pace())
            if self.g.neck_gap() < best - 0.005:
                best, last = self.g.neck_gap(), self.t
            if at >= 1 and behind() < 0.02 or self.t > last + 20 and self.behind_neck() or self.stuck():
                break
        self.phase = 'lock'
        start, share, off = {s: self.tip(s) for s in SIDES}, 0.0, {s: np.zeros(3) for s in SIDES}
        for _ in range(int(w['lock_time'] * 10)):
            meet = self.neck_at() + [0, w['back'] + w['meet'], w['high2']]
            for s in SIDES:
                a, out = self.arm(s), 1 if s == 'left' else -1
                want = start[s] + share * (meet + [out * TIP, 0, 0] - start[s])
                top = a.shoulder + (w['base'] + give) * (a.elbow - a.shoulder) * [1, 1, 0] + [0, 0, w['above']]
                aim = want + off[s] - top
                self.look[s] = aim / np.linalg.norm(aim)
                self.goal[s] = self.keep_clear(want + off[s] - (long[s] + tab) * self.look[s], self.look[s], long[s] + tab)
                off[s] = off[s] + np.clip(0.3 * (want - self.tip(s)), -0.005, 0.005) if share >= 1 else off[s]                     # the last centimetre by what the clamps' own places say
                off[s] = np.clip(off[s], -0.04, 0.04)
            self.step()
            give = softer(give)
            if behind() < 0.03:
                share = min(1.0, share + w['vlock'] * 0.1 / max(np.linalg.norm(start[s] - meet) for s in SIDES) * self.pace())
            if self.caught or self.stuck():
                break
        self.gap = self.g.neck_gap()
        for _ in range(5):
            self.step()


class LockedHands(Locked, Dresser):
    TITLE = 'Hospital gown with a lock, two ideal hands'


class LockedArms(Locked, ArmDresser):
    TITLE = 'Hospital gown with a lock, two Sawyer arms'
