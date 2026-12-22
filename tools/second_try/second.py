"""A second try when the person says that the sleeve is not on the upper arm (card 316, PLAN.md). One simulation: first try, the way back to the hand, the arm changes, second try.

    python -m tools.second_try.second --people 305064-305223 --workers 8 --out practice.csv
    python -m tools.second_try.second --summarize practice.csv
"""
import argparse
import csv
import multiprocessing as mp
import os
import time

os.environ.setdefault('OMP_NUM_THREADS', '1')

import numpy as np

from tools.ask_pose.ask import BACK, GOAL, PLAN, Clock, person
from tools.ask_pose.whole import BELOW, KIND, SLEEVES, WAIT
from tools.dressing_path.ring import ring_up
from tools.dressing_path.run import LIMITS, sign_test
from tools.dressing_path.teacher import PATHS, PathTeacher, up_the_arm
from tools.two_agents.room import Mover

HOLD, PATH = 20, 'ML up fit 0.7'                              # steps at the hand while the arm changes; today's path
WAYS = {'once': None, 'same': ((0, 0, 0), ''), 'straighter': ((0, 0, 30), ''), 'higher': ((-10, 0, 0), ''), 'both': ((-10, 0, 30), ''),
        'later': ((0, 0, 0), ', corner +12 cm'), 'straighter, later': ((0, 0, 30), ', corner +12 cm')}      # lift (minus is up), swing, elbow in degrees; the robot's path the second time
FIELDS = ('person', 'robot', 'elbow', 'raised', 'size', 'sleeve', 'way', 'said', 'peak_n', 'limit_n', 'up_end', 'up_ring', 'up_cross', 'peak_first', 'peak_back', 'peak_second', 'off', 'asked', 'moved_deg', 'steps', 'gender', 'impairment', 'error')


def run(env, p, limit, way):
    env.reset(seed=p)
    u = env.unwrapped
    u.EPISODE_STEPS = 2 * PLAN + WAIT + PLAN // BACK + HOLD + 2
    see, arm = Clock(u), Mover(u)
    script, want, peak, n = PathTeacher(see, **PATHS[PATH]), np.zeros(3), [0.0, 0.0, 0.0], 0

    def step(part, clock):
        nonlocal n
        see.iteration = clock
        arm.follow(want)
        _, _, term, trunc, info = u.step(np.clip(script.action(), -1, 1))
        assert not (term or trunc)
        arm.measure()
        n, peak[part] = n + 1, max(peak[part], float(info['total_force_on_human_newtons']))

    asked = waiting = arm.angle() < BELOW
    if asked:
        arm.ask(GOAL)
    clock = waited = 0
    while clock < PLAN:
        step(0, clock)
        if waiting:
            waited += 1
            waiting = waited < WAIT and arm.angle() <= GOAL - 5
        else:
            clock += 1
    said, off = ring_up(u)[1] == 0, ''                                                # the person feels it: the sleeve is not round the upper arm
    if said and WAYS[way]:
        for clock in range(PLAN, -1, -BACK):                                          # back the way it came
            step(1, clock)
        want, more = np.array(WAYS[way][0], dtype=float), WAYS[way][1]
        for _ in range(HOLD):
            step(1, 0)
        off = int(ring_up(u)[1] == 0 and not u.sleeve_state['forearm_in_sleeve'])
        offset, script = script.offset, PathTeacher(see, **PATHS[PATH + more])
        script.offset = offset                                                        # how the gripper holds the sleeve, from the start
        for clock in range(PLAN):
            step(2, clock)
    return [int(said), round(max(peak), 3), limit, round(up_the_arm(u.sleeve_state), 3), *(round(x, 3) for x in ring_up(u)), *(round(x, 3) for x in peak), off, int(asked), round(arm.moved, 1), n, u.gender, u.impairment]


def scene(p):
    import assistive_mujoco  # noqa: F401
    from assistive_mujoco.envs.agents.sleeve import Sleeve
    from tools.generalization import variants
    sleeve = list(SLEEVES)[p // 5 % len(SLEEVES)]                                     # as in card 312: five robots, then the next sleeve
    usual = {n: getattr(Sleeve, n) for n in SLEEVES[sleeve]}
    for n, v in SLEEVES[sleeve].items():
        setattr(Sleeve, n, v)
    robot, size, elbow, raised = person(p, *KIND)
    name, out = 'Dressing' + robot, []
    cls = variants.variant_class('assistive_mujoco/%s-v0' % name, size, size, {'j_left_elbow': -np.radians(elbow - 90), 'j_left_shoulder_x': -np.radians(raised - 45)})
    env = type('%s_%s' % (cls.__name__, sleeve), (cls,), {})()
    for w in WAYS:
        row = [p, robot, round(elbow, 1), round(raised, 1), round(size, 3), sleeve, w]
        try:
            out.append(row + run(env, p, LIMITS[name], w) + [''])
        except Exception as x:
            out.append(row + [0, '', LIMITS[name]] + [''] * 12 + ['%s: %s' % (type(x).__name__, str(x)[:70])])
        if w == 'once' and (out[0][-1] or not out[0][7]):
            break                                                                     # nobody said anything: every way is the same run
    env.close()
    for n, v in usual.items():
        setattr(Sleeve, n, v)
    return out


hard = lambda r: not r['error'] and float(r['peak_n']) > float(r['limit_n'])                       # noqa: E731
goal = lambda r: int(not r['error'] and not hard(r) and float(r['up_ring']) >= 0.6)                # noqa: E731


def summarize(path):
    G = {}
    for r in csv.DictReader(open(path)):
        G.setdefault(int(r['person']), {})[r['way']] = r
    n, first = len(G), [g['once'] for g in G.values()]
    said = [p for p, g in G.items() if g['once']['said'] == '1' and len(g) == len(WAYS)]
    ask = [p for p in said if not hard(G[p]['once'])]                                 # who was already pressed too hard has failed, whatever comes next
    s0, h0 = sum(map(goal, first)), sum(map(hard, first))
    pc = lambda k, m=n: '%.0f %% (%d)' % (100 * k / m, k)                              # noqa: E731
    print('%d people, %d errors; one try: success %s, too hard %s; said it missed: %d, of them %d not pressed too hard' % (n, sum(bool(r['error']) for g in G.values() for r in g.values()), pc(s0), pc(h0), len(said), len(ask)))
    print('| Second try | It works for, of %d | Success of all | Too hard of all | on the way back | in the second try | Sleeve off the forearm before it |\n|---|---:|---:|---:|---:|---:|---:|' % len(ask))
    M = {w: np.array([goal(G[p][w]) for p in ask]) for w in WAYS if w != 'once'}
    H = {w: np.array([int(hard(G[p][w])) for p in ask]) for w in M}
    over = lambda p, w, k: float(G[p][w][k]) > float(G[p][w]['limit_n'])              # noqa: E731
    for w in M:
        print('| %s | %s | %s | %s | %d | %d | %d |' % (w, pc(M[w].sum(), len(ask)), pc(s0 + M[w].sum()), pc(h0 + H[w].sum()), sum(over(p, w, 'peak_back') for p in ask), sum(over(p, w, 'peak_second') for p in ask), sum(G[p][w]['off'] == '1' for p in ask)))
    S = np.array(list(M.values()))
    pick = [int(np.argmax(S.sum(axis=1) - S[:, i])) for i in range(len(ask))]
    x, h, names = sum(S[k, i] for i, k in enumerate(pick)), sum(list(H.values())[k][i] for i, k in enumerate(pick)), list(M)
    best = names[int(np.argmax(S.sum(axis=1)))]
    b, c = int((M[best] > M['same']).sum()), int((M[best] < M['same']).sum())
    print('way chosen on the others: %d more people succeed, %d more too hard; in all success %s, too hard %s' % (x, h, pc(s0 + x), pc(h0 + h)))
    print("best way '%s' against trying the same again: better %d, worse %d, p = %.2g" % (best, b, c, sign_test(b, c)))
    print('mark 1, at least %d more people: %+d, %s' % (n // 20, x, 'pass' if x >= n // 20 else 'missed'))
    print('mark 2, at most %d more too hard: %+d, %s' % (n // 32, h, 'pass' if h <= n // 32 else 'missed'))


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('--people')
    a.add_argument('--workers', type=int, default=8)
    a.add_argument('--out')
    a.add_argument('--summarize')
    a = a.parse_args()
    if a.summarize:
        return summarize(a.summarize)
    (lo, hi), t = map(int, a.people.split('-')), time.time()
    with open(a.out, 'x', newline='') as f, mp.Pool(a.workers, maxtasksperchild=4) as pool:
        w = csv.writer(f)
        w.writerow(FIELDS)
        for rows in pool.imap_unordered(scene, range(lo, hi + 1)):
            w.writerows(rows)
            f.flush()
    print('%.0f s' % (time.time() - t))
    summarize(a.out)


if __name__ == '__main__':
    main()
