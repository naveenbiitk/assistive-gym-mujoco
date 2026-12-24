"""python -m tools.two_robot_sleeves.run --seeds 3000-3029 --who ideal,sawyer+sawyer --bends 0,1 --out dev.csv [--workers 4]
python -m tools.two_robot_sleeves.run --summarize dev.csv

``ideal``: tools/two_arm_gown's hands. ``left+right``: that robot at the person's left and that one at the right."""
import argparse
import csv
import multiprocessing as mp
import os
import time

os.environ.setdefault('OMP_NUM_THREADS', '1')

import numpy as np

from tools.dressing_path.run import sign_test

FIELDS = ('who', 'bend', 'seed', 'gender', 'impairment', 'left', 'right', 'left_at', 'right_at', 'cloth_n', 'robots_n', 'person_n', 'chair_n',
          'left_lag', 'left_lag_max', 'right_lag', 'right_lag_max', 'left_progress', 'right_progress', 'preview_robots_m', 'preview_person_m', 'seconds', 'error')


def episode(job, watch=None):
    """One person. ``watch(g, step)`` is called before every step (render_gif)."""
    from tools.two_arm_gown.gown import SIDES, Gown
    from tools.two_robot_sleeves.scene import TwoRobots
    who, bend, seed = job
    t, at, lag = time.time(), dict.fromkeys(SIDES, -1), {s: [] for s in SIDES}
    try:
        robots = who != 'ideal'
        g = TwoRobots(*who.split('+'), bend, seed) if robots else Gown(bend, 0, 0, seed)
        g.reset(seed)
        for i in range(200):
            if watch:
                watch(g, i)
            done = g.step('adaptive')
            for s in SIDES:
                if done[s] and at[s] < 0:
                    at[s] = i
                if i >= 30 and not done[s]:       # distance from the goal of this step at its end; the first 3 s are the way to the hand
                    lag[s].append(float(np.linalg.norm(g.goals[s] - g.hands[s])))
        if watch:
            watch(g, 200)
        if not np.isfinite(g.env.sim.data.qpos).all():
            raise FloatingPointError('nonfinite')
        n = lambda x: round(float(x), 4)                                                              # noqa: E731
        touch = [n(g.touch[k]) for k in ('robots', 'person', 'chair')] if robots else [0, 0, 0]
        view = [n(g.preview['gap']), n(min(g.preview[s][2][0] for s in SIDES))] if robots else ['', '']
        return (*job, g.env.gender, g.env.impairment, int(at['left'] >= 0), int(at['right'] >= 0), at['left'], at['right'], n(g.peak), *touch,
                *(n(f(lag[s])) for s in SIDES for f in (np.mean, np.max)), *(n(g.best[s]) for s in SIDES), *view, round(time.time() - t), '')
    except Exception as e:
        return (*job, '', '', 0, 0, -1, -1, *[''] * 12, round(time.time() - t), '%s: %s' % (type(e).__name__, str(e)[:80]))


def summarize(path):
    with open(path) as f:
        rows = list(csv.DictReader(f))
    v = lambda c, k: [float(r[k]) for r in c if r[k] != ''] or [float('nan')]                        # noqa: E731
    cells = {}
    for r in rows:
        cells.setdefault((r['bend'], r['who']), {})[r['seed']] = r
    print('| Elbows | Who holds the sleeves | Both arms | Left | Right | Robots touch each other | Robot touches the person | highest, N | Robot touches the chair '
          '| Cloth on the person, median peak N | highest | Behind the path, mean / largest cm, left | right |\n|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|')
    for (b, who), c in sorted(cells.items(), key=lambda t: (float(t[0][0]), t[0][1] != 'ideal', t[0][1])):
        c = list(c.values())
        l, r = v(c, 'left'), v(c, 'right')
        hit = lambda k: sum(x > 0 for x in v(c, k))                                                   # noqa: E731
        print('| about %d degrees | %s | %d/%d | %d | %d | %d | %d | %.1f | %d | %.1f | %.1f | %s | %s |' % (
            90 + 15 * float(b), who, sum(x * y for x, y in zip(l, r)), len(c), sum(l), sum(r), hit('robots_n'), hit('person_n'), max(v(c, 'person_n')), hit('chair_n'),
            np.median(v(c, 'cloth_n')), max(v(c, 'cloth_n')),
            *('%.1f / %.1f' % (100 * np.mean(v(c, s + '_lag')), 100 * max(v(c, s + '_lag_max'))) for s in ('left', 'right'))))
    both = lambda r: int(r['left']) * int(r['right'])                                                 # noqa: E731
    for (b, who), c in cells.items():
        i = cells.get((b, 'ideal'))
        if who != 'ideal' and i:
            d = [both(c[k]) - both(i[k]) for k in c if k in i]
            print('bend %s, %s against ideal hands, both arms: more in %d people, fewer in %d, p = %.2g' % (b, who, d.count(1), d.count(-1), sign_test(d.count(1), d.count(-1))))
        a = list(c.values())
        print('bend %s, %s: different outcomes %d of %d' % (b, who, len({(r['left_at'], r['right_at'], r['cloth_n']) for r in a}), len(a)), '; errors', [r['error'] for r in a if r['error']][:3], sum(bool(r['error']) for r in a))


def main():
    a = argparse.ArgumentParser()
    a.add_argument('--seeds')
    a.add_argument('--who')
    a.add_argument('--bends', default='0,1')
    a.add_argument('--workers', type=int, default=4)
    a.add_argument('--out')
    a.add_argument('--summarize')
    a = a.parse_args()
    if a.summarize:
        return summarize(a.summarize)
    lo, _, hi = a.seeds.partition('-')
    jobs = [(w, float(b), s) for s in range(int(lo), int(hi or lo) + 1) for b in a.bends.split(',') for w in a.who.split(',')]
    with open(a.out, 'x', newline='') as f, mp.Pool(a.workers, maxtasksperchild=10) as pool:
        w = csv.writer(f)
        w.writerow(FIELDS)
        for r in pool.imap_unordered(episode, jobs):
            w.writerow(r)
            f.flush()
    summarize(a.out)


if __name__ == '__main__':
    main()
