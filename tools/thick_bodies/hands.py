"""Ideal hands in place of the two robots, for the towel (as card 411 did for the blanket) and for the bib with its tabs."""
from tools.thick_arms.hand import IdealBase, ideal_bases


def ideal(s, task):
    if task == 'towel':
        return ideal_bases(s)
    s.bases = [IdealBase(b) for b in s.bases]
    n = len(s.bases)
    for i, b in enumerate(s.bases):
        b.take([e for k, e in enumerate(s.grips) if k % n == i])         # the strap, and with tabs the second point that keeps the tab level

    def after():
        for b in s.bases:
            b.move()
        s._feel()
    s.sim.on_substep = after
