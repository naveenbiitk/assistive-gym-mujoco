"""What the person does after the robots have let go: small movements, each a rigid turn or shift of some parts of the body (card 397).

Each takes 2 s there, is held for 3 s, 2 s back, 3 s of rest: 10 s. Breathing goes on for the whole 10 s, 12 breaths a minute, 1 cm.
"""
import numpy as np

from tools.let_go.second import mul, turn

THERE, HELD, SECONDS = 2.0, 5.0, 10.0                                    # s: arrived; the look at the new posture; the end
SITTING, LYING = ('still', 'breathe', 'trunk', 'arm'), ('still', 'breathe', 'trunk', 'arm', 'knee')
ARM, TRUNK, HIP, KNEE, BREATH, PERIOD = 20.0, 10.0, 30.0, 60.0, 0.01, 5.0      # degrees; the hip and knee bend by this much more; m; s
UP = np.array([0.0, 0.0, 1.0])


def smooth(x):
    x = np.clip(x, 0, 1)
    return x ** 3 * (10 - 15 * x + 6 * x ** 2)


def share(t):
    """How much of the movement is made at time t."""
    return smooth(t / THERE) - smooth((t - HELD) / THERE)


def about(axis, degrees):
    a = np.radians(np.asarray(degrees)) / 2
    return np.concatenate([np.cos(a)[..., None], np.sin(a)[..., None] * (axis / np.linalg.norm(axis))], axis=-1)


class Person:
    """The parts' places at the start, and the paths they take."""

    def __init__(self, second, seed, lying, dressed=None):
        self.names, self.pos, self.quat, self.lying = [n[6:] for n in second.parts], second.pos.copy(), second.quat.copy(), lying
        side = ('left', 'right')[int(np.random.default_rng([397, seed]).integers(2))]
        high = lambda part: next((s for s, o in (('left', 'right'), ('right', 'left')) if self.at(s + part)[2] > self.at(o + part)[2] + 0.03), None)      # noqa: E731
        self.side = side                                                # the way the trunk turns
        self.arm = dressed or (high('_upperarm') if lying else None) or side
        bent = lambda s: self._angle(s + '_thigh', s + '_shin', s + '_foot')                             # noqa: E731
        self.leg = high('_thigh') or min((side, 'left', 'right'), key=lambda s: round(bent(s) / 5))         # on the back: the straighter leg

    def at(self, name):
        return self.pos[self.names.index(name)]

    def axis(self, name, k):
        return turn(self.quat[self.names.index(name)], np.eye(3)[k])

    def _angle(self, a, b, c):
        u, v = self.at(b) - self.at(a), self.at(c) - self.at(b)
        return np.degrees(np.arccos(np.clip(u @ v / np.linalg.norm(u) / np.linalg.norm(v), -1, 1)))

    def path(self, move):
        def go(t):
            t = np.asarray(t)
            P, Q = np.repeat(self.pos[None], len(t), 0), np.repeat(self.quat[None], len(t), 0)
            s = share(t)

            def rotate(names, pivot, q):
                """These parts turn by ``q`` (one per moment) about ``pivot`` (one place, or one per moment)."""
                for n in names:
                    i = self.names.index(n)
                    P[:, i], Q[:, i] = pivot + turn(q, P[:, i] - pivot), mul(q, Q[:, i])
            if move == 'breathe':
                front = -self.axis('chest', 1)
                for n in ('chest', 'waist'):
                    P[:, self.names.index(n)] += (BREATH * (1 - np.cos(2 * np.pi * t / PERIOD)) / 2)[:, None] * front
            elif move == 'arm':
                a, b = self.at(self.arm + '_upperarm'), self.at(self.arm + '_forearm')
                along = (b - a) / np.linalg.norm(b - a)
                to = UP if np.linalg.norm(np.cross(along, UP)) > 0.3 else -self.axis('chest', 1)      # a hanging arm goes forward
                rotate([self.arm + k for k in ('_upperarm', '_forearm', '_hand')], a, about(np.cross(along, to), ARM * s))
            elif move == 'trunk':
                arms = [k + j for k in ('left', 'right') for j in ('_upperarm', '_forearm', '_hand')]
                upper = ['chest', 'left_pecs', 'right_pecs', 'neck', 'head']
                sign = 1.0 if self.side == 'left' else -1.0
                if not self.lying:                                      # about the upright line through the hips; they stay
                    rotate(upper + arms, self.at('hips'), about(UP, sign * TRUNK * s))
                    rotate(['waist'], self.at('hips'), about(UP, sign * TRUNK / 2 * s))
                else:                                                   # rolls over one side of the back; the arms go along but do not turn, they lie on the bed
                    spine = self.at('chest') - self.at('hips')
                    spine = np.array([spine[0], spine[1], 0]) / np.hypot(*spine[:2])
                    over = sign * np.cross(spine, UP)                   # level, across the body: the side it rolls to
                    pivot = self.at('chest') + 0.10 * over - 0.12 * UP
                    for k in ('left', 'right'):
                        i = self.names.index(k + '_upperarm')
                        q = about(np.cross(UP, over), TRUNK * s)
                        step = pivot + turn(q, P[:, i] - pivot) - P[:, i]
                        for j in ('_upperarm', '_forearm', '_hand'):
                            P[:, self.names.index(k + j)] += step
                    rotate(upper, pivot, about(np.cross(UP, over), TRUNK * s))
                    rotate(['waist'], pivot, about(np.cross(UP, over), TRUNK / 2 * s))
            elif move == 'knee':
                thigh, shin, foot = (self.leg + k for k in ('_thigh', '_shin', '_foot'))
                across, i = self.axis(thigh, 0), self.names.index(shin)
                rotate([thigh, shin, foot], self.at(thigh), about(across, -HIP * s))
                rotate([shin, foot], P[:, i].copy(), about(across, KNEE * s))
            else:
                assert move == 'still', move
            return P, Q
        return go
