"""Development-only feedback variant for the parked Stretch blanket controller."""

import mujoco
import numpy as np

from stretch_scene_run import FartherRelease, main


class FeedbackRelease(FartherRelease):
    def reset(self, env):
        super().reset(env)
        self.ready_count = 0
        self.release_reason = None
        self.grasp_offset = None
        if self.points is None:
            return
        self.descent_offset = None
        self.initial_grasp_vertex = env.vertices()[self.vertex].copy()

    def clearance(self, goal):
        """Static IK pose precheck, not a swept-contact or safety guarantee."""
        _, error = self.ik.solve(goal, iterations=35)
        if error > .018:
            return -np.inf
        env = self.ik.env
        mujoco.mj_kinematics(self.ik.m, self.ik.d)
        best = .05
        for a in list(env.robot_geoms) + list(env.tool_geoms):
            for b in env.human_geoms:
                best = min(best, mujoco.mj_geomDistance(self.ik.m, self.ik.d, a, b, .05, None))
        return best

    def act(self, env):
        if self.points is None:
            return super().act(env)
        zero = np.zeros(env.action_robot_len)
        tip = env.tool_tip()
        if self.index == 1:
            # Descend toward the current vertex, not its reset-time location.
            # High goals are tried first; no descent to a known overlapping pose.
            cloth = env.vertices()
            vertex = cloth[self.vertex]
            nearest = int(np.argmin(np.linalg.norm(cloth - tip, axis=1)))
            if (nearest == self.vertex and np.linalg.norm(vertex-tip) <= .04
                    and env.sim.min_distance(list(env.robot_geoms)+list(env.tool_geoms), env.human_geoms, .05) >= .006):
                self.attached = self.ever_grasped = True
                self.index = 2
                self.phase_steps = 0
                self.grasp_offset = float(np.linalg.norm(vertex-tip))
                return zero, True
            self.phase_steps += 1
            if self.phase_steps > 65:
                self.index = len(self.points)
                return zero, False
            for dz in (.031, .023, .015):
                goal = vertex + [0., 0., dz]
                delta = goal-tip
                next_goal = tip + delta*min(1., .025/max(1e-12, np.linalg.norm(delta)))
                if self.clearance(goal) >= .008 and self.clearance(next_goal) >= .008:
                    # If an adjacent vertex would be attached, aim lower rather
                    # than staying stuck on the higher staging pose.
                    if np.linalg.norm(delta) < .008 and nearest != self.vertex:
                        continue
                    self.descent_offset = dz
                    return self.ik.command(next_goal), False
            return zero, False
        if self.index == 3 and self.attached and env.grasped is not None:
            # A timed-out drop was neither intended nor verifiable. Release
            # at carry height only after good geometry persists for 3 samples.
            target, other = env.exposure()
            high = tip[2] >= self.lift_gate_height
            advanced = tip[0]-self.initial_grasp_vertex[0] >= .24
            self.ready_count = self.ready_count+1 if high and advanced and target>=.8 and other<=.1 else 0
            if self.ready_count >= 3:
                self.release_reason = 'sustained_exposure_at_carry_height'
                self.index = 4
        return super().act(env)


if __name__ == '__main__':
    main(FeedbackRelease)
