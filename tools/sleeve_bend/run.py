"""Run the robot-free bend test: python -m tools.sleeve_bend.run --first 175000 --count 30 --out out.csv
Then: python -m tools.sleeve_bend.run --summarize out.csv"""
import argparse
import csv
import os
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from math import comb

os.environ.setdefault('OMP_NUM_THREADS', '1')

import numpy as np

LIMIT = 9.0            # N, PR 27's contact limit for the Sawyer and the PR2, the strictest of the five robots
CELLS = [('move-', 'keep going'), ('move-', 'pause still'), ('move-', 'pause follow'), ('move-', 'release'),
         ('move-', 'wide'), ('bent', 'keep going'), ('bent', 'wide'), ('still', 'keep going'), ('still', 'wide')]
FIELDS = ('schedule', 'strategy', 'seed', 'dressed', 'best_progress', 'final_progress', 'on_upper_arm_at_end',
          'peak_n', 'peak_step', 'first_over_step', 'phase_at_first_over', 'released', 'impairment', 'error')
_HANDS = {}


def episode(job):
    schedule, strategy, seed = job
    from assistive_mujoco.envs.dressing import dressing_reward
    from tools.sleeve_bend.free_hand import FreeHand
    from tools.sleeve_bend.strategies import STRATEGIES, Schedule
    if schedule not in _HANDS:
        _HANDS[schedule] = FreeHand(schedule)
    h = _HANDS[schedule]
    try:
        h.reset(seed)
        policy, force, phase, released = Schedule(**STRATEGIES[strategy]), [], [], 0
        for step in range(200):
            info = h.step(policy(h, step))
            force.append(h.contact)
            phase.append(policy.phase)
            released |= int(not h.held)
    except RuntimeError as e:
        _HANDS.pop(schedule)
        return (schedule, strategy, seed, 0, 0, 0, 0, float('inf'), -1, -1, -1, 0, '', str(e)[:80])
    over = [i for i, f in enumerate(force) if f > LIMIT]
    s = h.env.sleeve_state
    return (schedule, strategy, seed, int(info['task_success']), round(h.env.task_success, 4),
            round(dressing_reward(s), 4), int(s['upperarm_in_sleeve']), round(max(force), 3), int(np.argmax(force)),
            over[0] if over else -1, round(phase[over[0]], 3) if over else -1, released, h.env.impairment, '')


def sign_test(wins, losses):
    n = wins + losses
    return min(1.0, 2 * sum(comb(n, i) for i in range(min(wins, losses) + 1)) / 2 ** n)


def summarize(path):
    with open(path) as f:
        rows = list(csv.DictReader(f))
    clean = lambda r: int(r['dressed'] == '1' and float(r['peak_n']) <= LIMIT)      # noqa: E731
    cells = {c: {r['seed']: r for r in rows if (r['schedule'], r['strategy']) == c} for c in CELLS}
    print('| arm | hand | dressed | dressed within %g N | sleeve on upper arm at the end | peak N, median | max |' % LIMIT)
    print('|---|---|---:|---:|---:|---:|---:|')
    for (a, b), rs in cells.items():
        v, n = list(rs.values()), len(rs)
        peak = [float(r['peak_n']) for r in v]
        print('| %s | %s | %d/%d | %d/%d | %d/%d | %.1f | %.1f |' % (
            a, b, sum(int(r['dressed']) for r in v), n, sum(map(clean, v)), n,
            sum(int(r['on_upper_arm_at_end']) for r in v), n, np.median(peak), max(peak)))
    for a, b in [(('move-', 'wide'), ('move-', 'keep going')), (('move-', 'pause still'), ('move-', 'keep going')),
                 (('move-', 'pause follow'), ('move-', 'keep going')), (('move-', 'release'), ('move-', 'keep going')),
                 (('bent', 'keep going'), ('move-', 'keep going')), (('bent', 'wide'), ('move-', 'wide'))]:
        for name, get in (('dressed', lambda r: int(r['dressed'])), ('within limit', clean)):
            d = [get(cells[a][s]) - get(cells[b][s]) for s in cells[a]]
            w, l = sum(x > 0 for x in d), sum(x < 0 for x in d)
            print('%s vs %s, %s: better %d, worse %d, p = %.2g' % (a, b, name, w, l, sign_test(w, l)))
    for c in (('move-', 'keep going'), ('bent', 'keep going')):
        p = [float(r['phase_at_first_over']) for r in cells[c].values() if r['first_over_step'] != '-1']
        print(c, 'phase when first over the limit (0 hand, 1 elbow, 2 shoulder): quartiles', np.quantile(p, [.25, .5, .75]))
    print('errors:', [(r['schedule'], r['strategy'], r['seed']) for r in rows if r['error']])


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--first', type=int)
    p.add_argument('--count', type=int)
    p.add_argument('--workers', type=int, default=8)
    p.add_argument('--out')
    p.add_argument('--summarize')
    a = p.parse_args()
    if a.summarize:
        return summarize(a.summarize)
    t, jobs = time.time(), [(*c, s) for s in range(a.first, a.first + a.count) for c in CELLS]
    with open(a.out, 'x', newline='') as f, ProcessPoolExecutor(a.workers) as ex:
        w = csv.writer(f)
        w.writerow(FIELDS)
        for done in as_completed([ex.submit(episode, j) for j in jobs]):
            w.writerow(done.result())
            f.flush()
    print('%d episodes, %.0f s' % (len(jobs), time.time() - t))


if __name__ == '__main__':
    main()
