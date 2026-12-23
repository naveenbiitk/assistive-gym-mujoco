"""How the hands help the person up: card 367's way (``../stand_up/help.py``), with what the joined routine needs."""
import numpy as np

import help as before


class Lift(before.Ours):
    """Card 367's way took hands that sink 3.5 cm below where they started for a person who slides off the seat. With a belt that a robot has put on, the handles sink as far when the person just
    leans forward. So the hands' height counts from the lowest place they reach while the person leans forward and nothing is lifted yet."""

    def start(self):
        super().start()
        self.ref, self.most_lift = 0.0, 0.0

    def want(self, t, p, v, dt):
        if self.lift < 0.10 * self.weight and self.back is None and t < 3.0:
            self.ref = min(self.ref, p[:, 2].mean() - self.p0[:, 2].mean())
        self.more['off'] = self.ref - 0.035
        f = super().want(t, p, v, dt)
        self.most_lift = max(self.most_lift, self.lift / self.weight)
        return f


WAYS = dict(before.WAYS, ours=Lift, before=before.Ours)
