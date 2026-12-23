"""Giving a drink to a person who may move: the sips of card 360, and a pause when the head moves away (card 364)."""
import numpy as np

from tools.drinking import way
from tools.drinking.way import Sips, flat


class PatientSips(Sips):
    """As :class:`Sips`, but the face comes from ``source()`` -> (mouth, direction out of the face, up in the face), and
    when the mouth moves more than ``away`` m from where the cup is, the cup tilts back at once, goes after it, waits
    until the head has been still for ``still`` s and only then goes on. The same when ``certain()`` says that the face is
    not in sight. It waits longer after a big sip, and when the cup presses with more than
    ``press`` N it stays up to ``retreat`` m further away from then on."""
    KEYS = dict(Sips.KEYS, out=0.018, low=0.012, sip=3, rate=7.0, away=0.015, still=0.5, press=2.0, retreat=0.01, source=None, certain=None)

    def __init__(self, env, lip, heading, **kw):
        super().__init__(env, lip, heading, **kw)
        self.face = self.source or (lambda: way.face(env))
        self.ran, self.pauses, self.set_off, self.from_room = None, 0, None, None

    ASIDE = 40.0                 # degrees the cup may come from the side, as in card 360's plan

    def come_from(self, normal):
        """While planning: as planned. Afterwards the cup keeps its direction in the room when the head turns, as long
        as it does not come from more than ``ASIDE`` degrees to the side: small turns need no large arm movements."""
        if self.from_room is None:
            return super().come_from(normal)
        front = -flat(normal)
        angle = np.degrees(np.arctan2(front[0] * self.from_room[1] - front[1] * self.from_room[0], front @ self.from_room))
        return way.Rotation.from_euler('z', np.clip(angle, -self.ASIDE, self.ASIDE), degrees=True).apply(front)

    def told(self):
        mouth, normal, up = self.face()
        return mouth + self.wrong, normal, up

    def watch(self):
        self.seen = (self.seen + [np.concatenate(self.told())])[-int(round(self.look / self.dt)):]

    def stations(self):
        mouth, normal, up = np.mean(self.seen[-3:], axis=0).reshape(3, 3) if self.seen else self.told()
        normal, up = normal / np.linalg.norm(normal), up / np.linalg.norm(up)
        heading = self.come_from(normal)
        lip = mouth + self.out * normal - self.low * up
        return [(lip - self.reach * heading, heading, np.radians(self.wait))] + [
            (lip, heading, np.radians(t)) for t in (self.ready, 0.5 * (self.ready + self.end), self.end)]

    def place_now(self, pictures=3):
        """Where the lip of the cup belongs after the last few pictures, and the direction it comes from."""
        mouth, normal, up = np.mean(self.seen[-pictures:], axis=0).reshape(3, 3)
        normal, up = normal / np.linalg.norm(normal), up / np.linalg.norm(up)
        return mouth + self.out * normal - self.low * up, self.come_from(normal)

    def feel(self, push):
        super().feel(push)
        if self.felt > self.press:
            self.ahead = max(self.ahead - 0.004, -self.retreat)

    def next(self):
        lost = self.certain is not None and not self.certain()
        if self.stage == 'back':
            self.swallow = max(self.KEYS['swallow'], 0.1 * (self.before_sip - self.in_cup()))
        if self.stage in ('touch', 'tilt', 'back', 'again', 'follow') and self.seen:
            goal, heading = self.place_now()
            if self.stage == 'touch':                  # on its way to the mouth: has the mouth moved since it set off?
                if self.set_off is None:
                    self.set_off = goal
                moved = goal - self.set_off
            else:
                self.set_off, moved = None, goal + self.give + self.ahead * heading - self.lip
            if self.stage != 'follow' and (lost or np.linalg.norm(moved) > self.away):
                self.ran = getattr(self, 'sip_tilt', None) if self.stage == 'touch' else max(self.tilt, getattr(self, 'sip_tilt', 0))
                if self.stage == 'touch' or self.tilt < self.ready:
                    self.ran = getattr(self, 'sip_tilt', None)
                self.stage, self.timer, self.set_off = 'follow', 0.0, None
                self.pauses += 1
            if self.stage == 'follow':
                self.watch()
                goal, heading = self.place_now()
                goal = goal - 0.02 * heading
                self.heading = flat(self.heading + 0.3 * (heading - self.heading))
                step = goal - self.lip
                n = float(np.linalg.norm(step))
                self.lip = self.lip + step * min(1.0, self.speed * self.dt / max(n, 1e-9))
                level = self.turn(self.wait, 60.0)
                past = np.array(self.seen[-int(round(self.still / self.dt)):])[:, :3]
                quiet = np.linalg.norm(past - past.mean(0), axis=1).max() < 0.005
                self.timer = self.timer + self.dt if quiet and not lost else 0.0
                if level and n < 0.006 and self.timer >= self.still:
                    # what was seen while the head moved is of no use any more
                    self.seen = self.seen[-3:]
                    self.stage, self.timer = 'touch', 0.0
                return self.lip, self.heading, np.radians(self.tilt)
        before = self.stage
        out = super().next()
        if before == 'touch' and self.stage == 'tilt' and self.ran is not None:
            self.sip_tilt, self.stage = self.ran, 'again'        # the water runs again near where it ran before
        return out
