"""How the hands help the person up: card 367's way (``../stand_up/help.py``), with what the joined routine needs."""
import numpy as np

import help as before


class Lift(before.Ours):
    """What is different from card 367's way:

    * There, hands that sink 3.5 cm below where they started meant that the person slides off the seat. With a belt that a robot has put on, the handles sink as far when the person just leans
      forward. So the hands' height counts from the lowest place they reach while the person leans forward and nothing is lifted yet.
    * As soon as the hips leave the seat, the pull forward may be ``firm`` (share of the weight): whoever comes up with the weight behind the feet falls back on the seat."""

    def start(self):
        super().start()
        self.ref, self.most_lift = 0.0, 0.0

    def want(self, t, p, v, dt):
        z = p[:, 2].mean() - self.p0[:, 2].mean()
        if self.high < 0.05 and self.back is None and t < 3.0:
            self.ref = min(self.ref, z)
        self.more['off'] = self.ref - 0.035
        f = super().want(t, p, v, dt)
        self.most_lift = max(self.most_lift, self.lift / self.weight)
        firm, light = self.more.get('firm', 0.20), 0.08
        if self.back is None and firm > light:
            h = np.clip(z / self.rise, 0, 1)
            y = self.feet + np.interp(h, *zip(*self.PATH))
            cap = np.interp(h, [0.02, 0.10], [light, firm]) * self.weight / 2
            go = np.clip(self.more.get('ky', 600) * (np.clip(3 * (y - p[:, 1]), -0.25, 0.25) - v[:, 1]), -cap, 0)
            f[:, 1] = np.where(f[:, 1] < 0, np.minimum(f[:, 1], go * smooth_in(t)), f[:, 1])
        return f


def smooth_in(t):
    return float(np.clip((t - 0.2) / 1.0, 0, 1))


WAYS = dict(before.WAYS, ours=Lift, before=before.Ours)
