"""What the ideal hand does while the arm bends. Each is a function ``policy(hand, step) -> goal``."""
import numpy as np

from tools.sleeve_bend.free_hand import MOVING, PHASE, follow_goal


class Schedule:
    """The teacher's timing; ``wait`` holds the phase while the arm moves. It then catches up at up to 0.03 per step. ``release`` lets go while the arm moves and takes the sleeve again after."""

    def __init__(self, wait=False, hold_still=False, release=False, past_elbow=0.0, lift=0.0, reach=0.9):
        self.wait, self.hold_still, self.release = wait, hold_still, release
        self.path = (past_elbow, lift, reach)
        self.phase, self.quiet, self.moving = 0.0, 0, False

    def __call__(self, h, step):
        if h.arm_speed > MOVING:
            self.moving, self.quiet = True, 0
        else:
            self.quiet += 1
            if self.quiet >= 3:
                self.moving = False
        nominal = float(np.interp(step, *PHASE))
        if not (self.wait and self.moving):
            self.phase += float(np.clip(nominal - self.phase, 0, 0.03))
        if self.release:
            if self.moving and h.held and self.phase > 0.2:
                h.release()
            elif not self.moving and not h.held:
                h.grip()
        if self.hold_still and self.moving:
            return h.hand.copy()
        return follow_goal(h, self.phase, *self.path)


STRATEGIES = {
    'keep going': dict(),
    'pause still': dict(wait=True, hold_still=True),
    'pause follow': dict(wait=True),
    'release': dict(wait=True, release=True),
    'wide': dict(past_elbow=0.16, lift=0.06, reach=0.5),       # round the elbow: 16 cm past it, 6 cm higher
}
