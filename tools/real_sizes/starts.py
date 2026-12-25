"""Does the person's arm start inside the trunk and jump out in the first second? Seen on card 421, checked for the scenes of card 423.

    ASSISTIVE_FRICTION=true python -m tools.real_sizes.starts real 446000-446024 [as-it-is]      # the robot stands 5 m away
"""
import os
import sys

if __name__ == '__main__':
    os.environ.update(ASSISTIVE_BODY='real' if sys.argv[1] == 'real' else 'tubes', ASSISTIVE_SIZES=sys.argv[1], AS_IT_IS=str(len(sys.argv) > 3))

import mujoco                                                                                            # noqa: E402
import numpy as np                                                                                       # noqa: E402


def one(p):
    from tools.compare import sizes
    from tools.dressing_path.run import ROBOTS, SIX
    from tools.tuned_script import run as s
    robot, cond = ROBOTS[p % 5], SIX[p // 5 % 6]
    env = s.env_of(robot, sizes.scene(robot, cond, p))
    u = env.unwrapped
    if os.environ['AS_IT_IS'] == 'False':
        s.settled_arm(env, p)
    s.see_person(env, p)
    m, d, J = u.sim.model, u.sim.data, [u.elbow_id, u.wrist_id]
    seen, name = d.xpos[J].copy(), lambda g: m.body(m.geom_bodyid[g]).name.split('/')[-1]                # noqa: E731
    arm = [g for g in u.human_geoms if name(g) in ('left_upperarm', 'left_forearm', 'left_hand')]
    hits = lambda x, y: (m.geom_contype[x] & m.geom_conaffinity[y]) or (m.geom_contype[y] & m.geom_conaffinity[x])        # noqa: E731
    room = min(mujoco.mj_geomDistance(m, d, int(x), int(y), 0.05, None) for x in arm for y in u.human_geoms if name(y) in ('chest', 'waist') and hits(x, y))

    def away(*a, **k):
        u.sim.model.body_pos[u.robot.base_id] = u.sim.model.body_pos[u.robot.base_id] + [5.0, 0, 0]
        u.ik_success, u.ik_restarts, u.init_pose_samples, u.toc_goals_reached, u.init_human_clearance = True, 0, 1, None, 1.0
        mujoco.mj_kinematics(u.sim.model, u.sim.data)
    u.init_robot_pose = away
    env.reset(seed=p)
    u.__dict__.pop('init_robot_pose')
    moved = 1000 * np.linalg.norm(u.sim.data.xpos[J] - seen, axis=1)
    return p, robot, cond, u.gender, sizes.about(p, u.gender).get('arm_cm', ''), round(1000 * room), *moved.round().astype(int)


if __name__ == '__main__':
    from multiprocessing import get_context
    lo, hi = map(int, sys.argv[2].split('-'))
    print('person,robot,posture,gender,arm_cm,arm_to_trunk_mm,elbow_jumps_mm,wrist_jumps_mm')
    with get_context('spawn').Pool(4, maxtasksperchild=8) as pool:
        for r in pool.imap(one, range(lo, hi + 1)):
            print(*r, sep=',', flush=True)
