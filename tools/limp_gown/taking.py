"""How the slim hand takes, lifts and lets go of a limp hand without pressing (hub card #469).

Card #442's hand went to where it was told that the person's hand is, up to 2 cm wrong, and closed there. It caught the hand beside the middle, or not at all, and its bars pressed the lap cushion
with up to 100 N. Here the slim hand goes by touch, as a carer does with closed eyes:

- each of its four bars and its jaws' motor feel what they press. As soon as a bar touches the hand, the slim hand gives way and only leans forward, so that the closing jaws draw it round the
  hand; where only the upper or only the lower bars touch, it goes that way first;
- it comes at half the speed, and stays above the lap cushion, by where it was told that this is, until it feels the hand;
- if the hand is not in the jaws after a few tries, it comes from another side;
- it does not turn before the hand is off the lap, and rises wherever it presses.
"""
import mujoco
import numpy as np

from assistive_mujoco.envs.human_creation import PREFIX
from tools.limp_arm import hands, slim
from tools.limp_arm.hands import ahead, capped, cross
from tools.limp_arm.scene import CUSHION, norm

BESIDE = ((0, 0), (0, -2), (2, 0), (-2, 0), (0, 2))          # cm: across the jaws' closing line and along it, where it looks for the hand
CONE = np.radians(35)                                        # rad
SIDES_TRIED = 3                                              # from so many sides


class Taking:
    """Goes before Hands. ``mine['careful']`` 0: card #442's way."""
    met, centred, beside_by, until, higher, begun = False, False, 0.0, 0.0, 0.0, None
    lap_off, lap_felt, feeling = 0.0, False, False           # m: how much higher the lap cushion is than it was told

    # ---------------------------------------------------------------- what it feels
    def bars(self):
        """How hard the person's hand or wrist presses on the two lower and on the two upper bars of the jaws (N)."""
        m, d, f, out = self.m, self.d, np.zeros(6), [0.0, 0.0]
        for i in range(d.ncon):
            g = [int(k) for k in d.contact[i].geom]
            if min(g) < 0 or d.contact[i].efc_address < 0 or not self.is_hand[g].any():
                continue
            name = m.geom(g[0] if self.is_grip[g[0]] else g[1]).name
            if name.startswith('slim_bar'):
                mujoco.mj_contactForce(m, d, i, f)
                out[int(name[9])] += norm(f[:3])
        return out

    def above_lap(self, x):
        """How far the slim hand's lowest point is above the lap cushion when the cup is at ``x`` (m), by where it was told that this is or by where it has felt it; 9 if it is not over it."""
        m, d = self.m, self.d
        if not hasattr(self, 'own'):
            self.own = np.array([g for g in range(m.ngeom) if m.geom(g).name.startswith(('slim_bar', 'slim_palm'))])
        g = m.geom(PREFIX + 'cushion').id
        c, Q, half = d.geom_xpos[g] + self.wrong + [0, 0, self.lap_off], d.geom_xmat[g].reshape(3, 3), m.geom_size[g]
        p, z = d.geom_xpos[self.own], d.geom_xmat[self.own].reshape(-1, 3, 3)[:, :, 2] * m.geom_size[self.own, 1:2]
        p = np.concatenate([p + z, p - z]) - self.slim_at()[0] + x - c
        p = p @ Q                                            # its thin side is its own y
        up = 1.0 if Q[2, 1] > 0 else -1.0
        on = (np.abs(p[:, 0]) < half[0] + 0.03) & (np.abs(p[:, 2]) < half[2] + 0.03)      # its edge too, 2 cm wrong
        return float((up * p[on, 1]).min()) - CUSHION - slim.BAR if on.any() else 9.0

    def over_lap(self, x):
        """The cup's goal ``x``, raised until it does not touch the lap cushion: by 2 cm more than it was told, until it has felt how high that is."""
        return x + [0, 0, max(0.0, (0.004 if self.lap_felt else 0.024) - self.above_lap(x))]

    def feel_lap(self):
        """Where the slim hand is over the lap cushion it goes down slowly until its bars touch it, or the hand. So it knows how high both are."""
        x0, low = self.at.copy(), self.above_lap(self.at)
        if self.lap_felt or low > 1.0:
            return True
        far = max(0.0, low) + 0.02
        self.feeling = True
        ok = self.go('take the hand', far / 0.015 / 0.75, lambda u: (x0 - [0, 0, u * far], self.R), self.riding, until=lambda: self.now['robot'] > 0.3 or self.now['hold'] > 0.5)
        self.feeling = False
        if self.now['robot'] > 0.3:
            self.lap_off, self.lap_felt = self.lap_off + self.above_lap(self.slim_at()[0]), True
        return ok

    def follow_hand(self, there):
        """Where the cup is led while its jaws close: to where the hand was told to be, until a bar touches it, and from then on to where the jaws feel it."""
        self.met = self.met or self.now['hold'] > 0.5
        if not self.met:
            return there
        x, C, w = *self.slim_at(), self.way
        low, high = self.bars()
        if not self.jaws.locked and max(low, high) > 0.3 and min(low, high) < 0.1:
            way = 1.0 if high > low else -1.0
            self.centred = self.centred or way * self.beside_by < 0      # it has come past the middle: now they close
            self.beside_by, self.until = way, self.d.time + 0.15 * (not self.centred)
        shift = self.beside_by * (self.d.time < self.until)
        if shift * C[2, 2] < 0 and self.above_lap(x) < 0.006:      # there is the lap: no further down
            shift = 0.0
        if shift:                                            # the jaws open a little meanwhile
            self.jaws.goal, self.jaws.mark, self.jaws.felt = min(self.jaws.wide, self.jaws.goal + 2 * slim.SPEED * hands.STEP), 9.0, 0.0
        return x + (self.mine['give_in'] * ahead(self.R, self.jaws.bent) + shift * self.mine['centre'] * C[:, 2] + [0, 0, 3.0 * (self.now['robot'] > 1)]) / w['spring']

    # ---------------------------------------------------------------- moving
    def careful_go(self, name, asked):
        """The goal ``asked`` of the open hand, so that it does not press on lap, armrest or arm."""
        def goal(u):
            x, *R = asked(u)
            if self.met or self.feeling:
                return (x, *R)
            self.higher = float(np.clip(self.higher + (0.10 if self.now['robot'] > 1 else -0.01) * hands.STEP, 0, 0.05))
            return (self.over_lap(x) + [0, 0, self.higher], *R)
        return goal

    def yielding(self):
        x = super().yielding()
        if not self.mine['careful'] or self.level or self.stage != 'lift the arm':
            return x
        self.higher = float(np.clip(self.higher + (0.10 if self.now['robot'] > 1 else -0.02) * hands.STEP, 0, 0.06))
        return x + [0, 0, self.higher]

    def palm(self, W, H):
        """While the hand sits in the jaws as a ball in its socket, the slim hand leads the wrist and does not run after a hand that flops in it: its jaws had ended upright, with their bars on the lap."""
        return self.slim_at()[1][:, 1] if self.fused and self.mine['careful'] else super().palm(W, H)

    def socket(self):
        """The wrist comes out between the two jaws: turned further than ``CONE`` from the cup's middle line it leans against the bars, which the ball in its socket alone does not know."""
        m, d, C = self.m, self.d, self.slim_at()[1][:, 1]
        W, H = d.xpos[self.W], d.geom_xpos[self.gh]
        p = (W - H) / norm(W - H)
        off = float(np.arccos(np.clip(p @ C, -1, 1))) - CONE
        if off <= 0:
            return
        axis = cross(p, C)
        axis = axis / max(norm(axis), 1e-6)
        v = np.zeros(6)
        mujoco.mj_objectVelocity(m, d, mujoco.mjtObj.mjOBJ_BODY, self.W, v, 0)
        t = min(1.5, max(0.0, 4.0 * off - 0.05 * float(v[:3] @ axis))) * axis      # Nm
        q = np.zeros(m.nv)
        for body, sign in ((self.W, 1.0), (self.cup_body, -1.0)):
            mujoco.mj_applyFT(m, d, np.zeros(3), sign * t, d.xpos[body], body, q)
        d.qfrc_applied[:] += q

    def along_forearm(self):
        """Turns only once the hand is off what it lay on: before, the bars turned into the cushion."""
        if self.mine['careful'] and self.stage == 'lift the arm' and self.begun is not None:
            if self.d.time < self.begun[1] + 2.0 and self.slim_at()[0][2] < self.begun[0] + 0.05:
                self.turned = self.tube_at()[1] if self.turned is None else self.turned
                return self.turned
            self.begun = None
        return super().along_forearm()

    # ---------------------------------------------------------------- the script
    def grasp_carefully(self):
        w, R0 = self.way, None
        self.higher, self.met = 0.0, False
        slim.SQUEEZE = (slim.SQUEEZE[0], self.mine['squeeze'])
        if self.at is not None and self.rides and self.takes == 1:
            x0 = self.at.copy()
            if not self.go('come', max(2.0, self.mine['back'] / 0.12), lambda u: (x0 + u * (self.near - x0), self.R), self.riding):
                return False
        self.jaws.bend(self.m, w['weak'])
        self.tries, been = 0, [(self.R, self.jaws.want)]
        for self.side_tried in range(SIDES_TRIED):
            if self.side_tried:
                self.come_otherwise(been)
            for a in BESIDE:
                self.tries += 1
                aside = 0.01 * (a[0] * self.R[:, 0] + a[1] * cross(self.R[:, 0], ahead(self.R, self.jaws.want)))
                self.planned = self.jaws.want if a == (0, 0) else self.planned
                place = lambda: self.seen()[3] + aside + [0, 0, w['rise'] * (not self.lap_felt) + self.lap_off]                                # noqa: E731, B023
                self.met = False
                if not self.feel_lap():
                    return False
                if not self.go('take the hand', 2.0, lambda u: (place() - 0.12 * (1 - u) * ahead(self.R, self.jaws.want), self.R), self.riding):      # noqa: B023
                    return False
                if not self.feel_lap():
                    return False
                self.jaws.closing, self.jaws.hard = True, w['first']
                self.centred, self.beside_by, self.until = False, 0.0, 0.0
                if not self.go('take the hand', 4.0, lambda u: (self.follow_hand(place()), self.R), self.riding, until=lambda: self.aim() or self.jaws.locked):      # noqa: B023
                    return False
                if self.jaws.on_hand(self.d) and norm(self.arm()[3] - self.slim_at()[0]) < 0.02:
                    self.jaws.bend(self.m, slim.LOCK)
                    self.begun, self.higher = (self.slim_at()[0][2], self.d.time), 0.0
                    return True
                self.jaws.closing, self.met, x = False, False, self.slim_at()[0]
                if not self.go('take the hand', 1.0, lambda u: (x - 0.12 * u * ahead(self.R, self.jaws.want), self.R), self.riding):      # noqa: B023
                    return False
                if not self.go('take the hand', 3.0, lambda u: (x - 0.12 * ahead(self.R, self.jaws.want), self.R), self.riding, until=lambda: self.jaws.goal > self.jaws.wide - 0.02):      # noqa: B023
                    return False
        self.why = 'hand not caught'
        return False

    def come_otherwise(self, been):
        """The slim hand goes back and up, turns, and comes again from another side."""
        R, bent, _ = self.other_side(been)
        been.append((R, bent))
        x0, R0, b0 = self.slim_at()[0], self.tube_at()[1], self.jaws.want
        x1 = self.seen()[3] - 0.12 * ahead(R, bent)
        x0b, up = x0 - 0.10 * ahead(R0, b0), np.array([0, 0, 0.10])
        self.go('take the hand', 1.5, lambda u: (x0 + u * (x0b + up - x0), R0), self.riding)
        way = self.between(x0b + up, R0, x1 - 0.08 * ahead(R, bent) + up, R)

        def turn(u):
            self.jaws.want = b0 + u * (bent - b0)
            return way(u)
        self.go('take the hand', 4.0, turn, self.riding)
        x2 = self.at.copy()
        self.R, self.jaws.want = R, bent
        self.go('take the hand', 1.5, lambda u: (x2 + u * (x1 - x2), R), self.riding)
