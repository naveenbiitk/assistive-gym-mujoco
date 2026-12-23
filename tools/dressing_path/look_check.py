"""Does the look ahead (starts.py) go where the robot then really goes? (card 357)

    python -m tools.dressing_path.look_check --robot Panda --cond "long sleeve" --people 434001,434002 --shares 1.0,0.3

For each person one run without the choice of the posture, and beside it the look ahead from the same posture. Prints how much of the asked
movement the joints really make in a step, when the opening is over the hand, and how far the two hands are apart.
"""
import argparse
import os

os.environ.setdefault('OMP_NUM_THREADS', '1')

import numpy as np                                                                                       # noqa: E402

from tools.dressing_path.starts import Ahead                                                             # noqa: E402
from tools.tuned_script import run as script                                                             # noqa: E402


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--robot', default='Panda')
    p.add_argument('--cond', default='long sleeve')
    p.add_argument('--way', default='hand|thread=0.08|by_length=1')
    p.add_argument('--people', required=True)
    p.add_argument('--shares', default='1.0,0.3')
    a = p.parse_args()
    u = script.env_of(a.robot, a.cond).unwrapped
    for person in map(int, a.people.split(',')):
        u.reset(seed=person)
        looks = []
        for share in map(float, a.shares.split(',')):
            b = Ahead(u, u.sim.data.qpos[u.robot_qadr].copy())
            s = script.teacher_with(b, script.HAND, a.way, person)
            b.share, b.wrong = share, np.broadcast_to(s.wrong, (3, 3))[0]
            b.now()
            looks.append((share, b, s, [], []))
        t, asked, made, done = script.teacher_with(u, script.HAND, a.way, person), [], [], None
        for k in range(175):
            for _, b, s, apart, over in looks:
                b.go(s.action())
                if s.thread is None and not over:
                    over.append(k)
            q, act = u.sim.data.qpos[u.robot_qadr].copy(), np.clip(t.action(), -1, 1)
            u.step(act)
            asked.append(act * u.ACTION_REPEAT * u.ACTION_SCALE * u.action_scale())
            made.append(u.sim.data.qpos[u.robot_qadr] - q)
            done = k if t.thread is None and done is None else done
            for _, b, s, apart, over in looks:
                apart.append(float(np.linalg.norm(u.sim.data.site_xpos[u.ee_site] - b.sim.data.site_xpos[u.ee_site])))
        x, y = np.array(asked), np.array(made)
        print('%s, %s, %d: the joints make %.2f of the asked movement; opening over the hand at step %s' % (a.robot, a.cond, person, (x * y).sum() / (x * x).sum(), done))
        for share, b, s, apart, over in looks:
            print('   look ahead with share %.1f: at step %s, path %d steps late; hands apart, middle case %.0f cm, most %.0f cm' % (share, over[0] if over else '-', s.late, 100 * np.median(apart), 100 * max(apart)), flush=True)


if __name__ == '__main__':
    main()
