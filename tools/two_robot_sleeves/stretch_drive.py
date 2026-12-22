"""python -m tools.two_robot_sleeves.stretch_drive      can the driving Stretch follow the left arm's path?

The parked Stretch cannot (reach.py). This one uses its wheels with the port's own controller for it (tools/rl_teachers,
_MobileStretchHelper), through its servos, from the dressing task's own place at the person's left, without cloth."""
import numpy as np

from tools.rl_teachers import _MobileStretchHelper
from tools.two_robot_sleeves.reach import scene


def main():
    for person in (3000, 3001, 3002):
        g = scene('stretch', 'sawyer', person, 0.0, {})
        e, a = g.env, g.arms['left']
        a.place((0.75, -0.4, 0.09, -np.pi / 2))
        g.arms['right'].place((-3.0, 0.0, 0.975, 0.0))
        goals = g.planned('left')
        a.set_q([0, 0, 0.95, 0, 0])
        e.sim.kinematics()
        for r in g.arms.values():
            r.command(None)
            e.set_servo_gains(r.robot.actuators, r.rate, r.force)
        e.set_servo_gains(e.human_actuators, *e.human_servo_settings(e.draws['strength']))
        e.sim.forward()
        start, err = float(np.linalg.norm(goals[0] - a.ee())), []
        helper = _MobileStretchHelper(e)
        helper.site = a.site               # it takes the tool's tip, and dressing has no tool
        for goal in goals:
            e.sim.data.ctrl[a.robot.actuators] = np.repeat(a.targets(np.clip(helper.action_toward(goal), -1, 1)), a.robot.duplication)
            e.sim.step()
            err.append(float(np.linalg.norm(goal - a.ee())))
        print('person %d: %.2f m from the path at the start; from step 30 on least %.2f, median %.2f, largest %.2f m' % (person, start, min(err[30:]), np.median(err[30:]), max(err[30:])))


if __name__ == '__main__':
    main()
