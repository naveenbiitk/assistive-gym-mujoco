"""Execution-time rules on a policy's grasp flag. The policy still decides; the filter only delays a release or refuses a grasp.

- ``min_hold_steps``: a release asked for within this many control steps of the grasp is ignored.
- ``max_regrasp_dist``: a grasp asked for while the tool is farther than this (m) from the nearest cloth vertex is refused.
- ``stop`` or ``abort`` on any call releases at once, whatever the hold's age; nothing is delayed.

With both settings off the output is the policy's flag, unchanged.
"""
from typing import Optional


class GraspFilter:
    def __init__(self, min_hold_steps: int = 0, max_regrasp_dist: Optional[float] = None):
        self.min_hold_steps, self.max_regrasp_dist = int(min_hold_steps), max_regrasp_dist
        self.hold_start: Optional[int] = None
        self.ignored_releases = self.refused_grasps = 0

    def __call__(self, want_grasp: bool, held: bool, cloth_dist: float, step: int, stop: bool = False, abort: bool = False) -> bool:
        if stop or abort:
            self.hold_start = None
            return False
        if held:
            if want_grasp:
                return True
            if self.hold_start is not None and step - self.hold_start < self.min_hold_steps:
                self.ignored_releases += 1
                return True
            self.hold_start = None
            return False
        if not want_grasp:
            return False
        if self.max_regrasp_dist is not None and cloth_dist > self.max_regrasp_dist:
            self.refused_grasps += 1
            return False
        self.hold_start = step
        return True
