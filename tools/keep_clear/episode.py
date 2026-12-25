"""One spoonful with card 410's changes, and tables of many: ``python -m tools.keep_clear.episode --ways before,clear --people 1220200-1220229 --groups usual --out file``

``--people`` are used by every group that is named; in the test every group has its own people (``run.py``)."""
import argparse
import csv
import os
import time
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context

from tools.hard_bite.episode import finish                    # noqa: F401  (sets body and friction before the gym is loaded)
import numpy as np

from assistive_mujoco.envs.agents.human import Human
from assistive_mujoco.envs.mouth_task import MOUTH_TASK_POSE
from tools.hard_bite.people import GROUPS
from tools.hard_bite.robot import PullingArm
from tools.hard_bite.robot import env_class as env_before
from tools.hard_bite.robot import with_robot
from tools.hard_bite.run import DROP, WAYS
from tools.keep_clear.holder import Holder, with_ring
from tools.keep_clear.measure import Push

NEW = 'clear|ring=1|pull=10|push=8|across=4'               # this card's robot
LONG = 0.5                                                    # s: a force above the limit for longer than this at a time is a press and not a knock


def turn(axis, degrees):
    c, s, (i, j) = np.cos(np.radians(degrees)), np.sin(np.radians(degrees)), {'x': (1, 2), 'y': (2, 0), 'z': (0, 1)}[axis]
    R = np.eye(3)
    R[i, i], R[i, j], R[j, i], R[j, j] = c, -s, s, c
    return R


def hand(side, x, y, z, elbow):
    """Where the hand's middle then is (m, world; within 1 cm for the man's arm)."""
    return np.array([side * -0.179, 0.03, 1.032]) + turn('y', x) @ turn('x', y) @ turn('z', z) @ (np.array([0, 0, -0.278]) + turn('x', elbow) @ [0, 0, -0.333])


ROBOT = np.array([-0.35, -0.30])                              # where the arm stands beside the wheelchair, seen from above


def other_arms(seed):
    """The gym's person always has both forearms on the armrests. This one has every arm somewhere else, each drawn on its own: from the outside of the armrest to in front of the belly, up to 25 cm higher.
    Drawn again when a hand would be where the robot stands (nearer than 16 cm to its axis) or higher than 10 cm below the mouth, where the spoon comes."""
    rng = np.random.default_rng([410, 1, seed])
    pose = {}
    for name, s in (('right', 1), ('left', -1)):
        while True:
            x, y, z, elbow = rng.uniform(-5, 20), rng.uniform(-20, 5), rng.uniform(-15, 35), rng.uniform(-115, -75)
            at = hand(s, s * x, y, s * z, elbow)
            if np.linalg.norm(at[:2] - ROBOT) > 0.16 and at[2] < 1.05:
                break
        pose.update({'j_%s_shoulder_x' % name: s * x, 'j_%s_shoulder_y' % name: y, 'j_%s_shoulder_z' % name: s * z, 'j_%s_elbow' % name: elbow})
    return {k: float(np.deg2rad(v)) for k, v in pose.items()}


PROGRAMS = {'unrepaired': 'sight', 'half-repaired': 'sight-limits'}          # card 399's robot as it pressed on two of 800 people and on one of 200 others


class Card:
    """What tools/hard_bite/robot.py asks for: which arm, which environment, which measure."""
    Push = Push

    def __init__(self, name):
        head, *more = name.split('|')
        self.name, self.set = name, {k: float(v) for k, v in (x.split('=') for x in more)}
        self.way = WAYS[PROGRAMS.get(head, 'sight-repaired')][1]
        if head != 'clear':                                   # card 399's robot with both repairs, only measured; or without them, to see what the holder alone does for a broken program
            self.kind = PullingArm
        else:
            from tools.keep_clear.arm import ClearArm
            self.kind = ClearArm

    def env_class(self, robot, spoon):
        base, card = env_before(robot, spoon), self

        class Env(base):
            CARD, ARM = card, self.kind

            def reset(self, *, seed=None, options=None):
                if card.set.get('arms'):
                    type(self).POSE = {**MOUTH_TASK_POSE, **other_arms(seed)}
                    self._humans = {k: self.make_human(h.live_joints) for k, h in self._humans.items()}
                    self.human = self._humans[None]
                return super().reset(seed=seed, options=options)

            @classmethod
            def make_human(cls, live_joints=()):
                return Human(live_joints=live_joints, pose=getattr(cls, 'POSE', MOUTH_TASK_POSE))
        if self.set.get('ring'):
            Env.tool_class = with_ring(base.tool_class)
        return Env

    def begins(self, env, arm, push, eyes):
        self.push, self.arm, arm.look = push, arm, eyes
        self.holder = Holder(env, **{k: self.set.get(k, 0.0) for k in ('pull', 'push', 'across')})
        push.holder = self.holder
        if self.kind is not PullingArm:
            arm.holder = self.holder
        step = env.step

        def look(action):
            if self.kind is PullingArm and self.holder.opened_at is not None:          # the switch stops the arm, the program does not know
                action = np.zeros_like(action)
            out = step(action)
            push.look()
            return out
        env.step = look

    def ends(self, row):
        row.update(self.push.row(), **self.holder.row(), **getattr(self.arm, 'notes', dict)())


def one(job):
    name, seed, group, knows, more = job
    options = WAYS['sight-repaired'][2]
    try:
        card = Card(name)
        r = with_robot('Jaco', seed, card.way, group, card=card, **{**options, 'spoon': DROP, 'knows': knows, **more})
    except Exception as e:                                    # noted, and counted as a miss
        import traceback
        r = dict(seed=seed, group=group, fed=0, error=repr(e)[:200], trace=traceback.format_exc()[-900:])
    r['who'] = name
    r['knows'] = knows
    return r


def fed_at(r, limit):
    """Fed well with this limit in newton for the added force and for the push on the head."""
    return 'error' not in r and int(r['eaten']) >= 6 and float(r['out_mm']) >= 10 and float(r['deep_mm']) <= 55 and max(float(r['added']), float(r['net'])) <= limit


def table(rows):
    ok, n = [r for r in rows if 'error' not in r], len(rows)
    q = lambda f: sum(bool(f(r)) for r in ok)                                               # noqa: E731
    v = lambda r, k: float(r[k])                                                            # noqa: E731
    near = sorted(v(r, 'near_body_mm') for r in ok)
    text = 'fed %d (15 N: %d) of %d | arm touches %d, over 10 N %d, over 15 N %d, most %.1f | head pushed over 10 N %d, 15 N %d, for over %.1f s %d and %d, most %.1f N | out %d | links to body mm least %.0f, 5 %% %.0f, middle %.0f' % (
        q(lambda r: fed_at(r, 10)), q(lambda r: fed_at(r, 15)), n, q(lambda r: v(r, 'arm_touch_s') > 0), q(lambda r: v(r, 'arm') > 10), q(lambda r: v(r, 'arm') > 15), max(v(r, 'arm') for r in ok),
        q(lambda r: v(r, 'net') > 10), q(lambda r: v(r, 'net') > 15), LONG, q(lambda r: v(r, 'net_s_10') > LONG), q(lambda r: v(r, 'net_s_15') > LONG), max(v(r, 'net') for r in ok),
        q(lambda r: v(r, 'out_mm') >= 10), near[0], near[len(near) // 20], near[len(near) // 2])
    if len(ok) < n:
        text += '\n    ERRORS %d: %s' % (n - len(ok), next(r['trace'] for r in rows if 'error' in r))
    return text


def write(rows, file):
    keys = [k for k in max(rows, key=len) if k not in ('trace', 'error')]
    keys += [k for k in dict.fromkeys(k for r in rows for k in r) if k not in keys and k != 'trace']
    with open(file, 'w', newline='') as f:
        w = csv.DictWriter(f, keys, extrasaction='ignore', lineterminator='\n')
        w.writeheader()
        w.writerows(rows)


def numbers(text):
    out = []
    for part in text.split(','):
        a, _, b = part.partition('-')
        out += range(int(a), int(b or a) + 1)
    return out


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--ways', default='before'); p.add_argument('--people', required=True); p.add_argument('--groups', default=','.join(GROUPS)); p.add_argument('--knows', default='sight')
    p.add_argument('--out'); p.add_argument('--workers', type=int, default=4)
    a = p.parse_args()
    jobs = []
    for item in a.people.split(';'):                          # '1220406:clamp' or '1220200-1220229' with --groups
        who, _, group = item.partition(':')
        jobs += [(s, g) for g in ([group] if group else a.groups.split(',')) for s in numbers(who)]
    with ProcessPoolExecutor(a.workers, mp_context=get_context("spawn"), max_tasks_per_child=20) as pool:
        for name in a.ways.split(','):
            t = time.time()
            rows = list(pool.map(one, [(name, s, g, a.knows, {}) for s, g in jobs]))
            print('%s %s (%.1f min)\n    %s' % (name, a.knows, (time.time() - t) / 60, table(rows)), flush=True)
            if a.out:
                write(rows, '%s_%s.csv' % (a.out, name.replace('|', '_')))
