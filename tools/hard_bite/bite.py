"""Card 374's bite with what is needed for people who bite or close early (card 399).

New is the way out. Card 374's hand runs ahead of a spoon that is held by the teeth and pulls more and more. Here it pulls
with ``pull`` newton at most, which it reads from the holder's spring. If the spoon does not come within ``holds`` seconds the
teeth hold it: then the hand stops pulling, waits ``pause`` seconds and tries again, as carers are told
to do with a person who bites on the spoon ("not pulling on spoon when biting on it").
"""
from dataclasses import dataclass

from tools.feed_faces import bite as before


@dataclass(frozen=True)
class Way(before.Way):
    pull: float = 0.0              # N that it pulls at most on the way out; 0: card 374's way
    along: float = 400.0           # N/m: how stiff an ideal hand is along the handle, and the spring of a robot's holder
    insist: float = 0.0            # m/s that it goes on in, gently, when the mouth closed before the spoon was all the way in
    motor: float = 1.0             # times the gym's 1 N m that every joint of the arm can do
    grip: float = 0.0              # friction between teeth and spoon; 0: the gym's 0.25
    holds: float = 0.5             # s without moving until it takes it that the teeth hold the spoon
    pause: float = 1.0             # s that it then waits without pulling
    limits: bool = False           # added after the test: the arm reckons with the ends of its joints
    signed: bool = False           # added after the test: a spoon that is pressed into the holder does not count as held by the teeth


class Bite(before.Bite):
    waits_until, mark = 0.0, None

    def _goal(self, now):
        if self.state == 'rests' and self.w.insist and self.line is not None:
            self.line = min(self.w.deep, self.line + self.w.insist * (now - self.last))
        if self.state == 'out' and self.w.pull:
            start, R0 = self.line
            came = max(0.0, float((self.spoon_at() - start) @ R0[:, 2]))          # m that the spoon has come out
            if self.mark is None or came > self.mark[1] + 0.002:
                self.mark = now, came
            if now - self.mark[0] > self.w.holds and came < 0.10:
                self.waits_until, self.mark = now + self.w.pause, (now + self.w.pause, came)
                self.log.append((round(now, 2), 'held'))
            step = self.w.speed_out * (now - self.last)
            if now < self.waits_until:
                self.far = came - step
            else:                                            # further ahead only while the spring is not yet stretched enough
                self.far = min(self.far, came + 0.05) - step * (self.pulls() >= self.w.pull)
        return super()._goal(now)

    def spoon_at(self):
        """Where the spoon really is; a robot knows it from its hand and how far the holder is stretched."""
        return self.spoon()[0]

    def pulls(self):
        """N along the handle: an ideal hand's spring is as long as it is ahead."""
        return self.w.along * self.ahead

    ahead = 0.0
