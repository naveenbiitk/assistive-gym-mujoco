"""Who are the people of a stored test? Gender and impairment (none, limits, weakness, tremor) of every scene of ``run.py --each``.

    python -m tools.tuned_script.who --people 404000-404299 --workers 4 --out who.csv
    python -m tools.tuned_script.who --who who.csv --runs thread_test.csv      # the results by impairment and gender
"""
import argparse
import csv
import multiprocessing as mp
import os

os.environ.setdefault('OMP_NUM_THREADS', '1')

from tools.dressing_path.run import ROBOTS, SIX                                                          # noqa: E402
from tools.tuned_script.run import env_of, good                                                          # noqa: E402


def look(scene):
    robot, cond, person = scene
    try:
        env = env_of(robot, cond)
        env.reset(seed=person)
        return robot, cond, person, env.unwrapped.gender, env.unwrapped.human.impairment
    except Exception as x:                                                                               # noqa: BLE001
        return robot, cond, person, '', type(x).__name__


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('--people')
    a.add_argument('--workers', type=int, default=4)
    a.add_argument('--out')
    a.add_argument('--who')
    a.add_argument('--runs')
    a = a.parse_args()
    if a.who:
        with open(a.who) as f:
            W = {r['person']: r for r in csv.DictReader(f)}
        with open(a.runs) as f:
            R = [r for r in csv.DictReader(f) if r['person'] in W]
        for way in dict.fromkeys(r['way'] for r in R):
            print(way)
            for k in ('impairment', 'gender'):
                for v in sorted({w[k] for w in W.values()}):
                    q = [r for r in R if r['way'] == way and W[r['person']][k] == v]
                    n = sum(good(float(r['up']), float(r['peak_n'])) for r in q)
                    print('   %-18s good %3.0f %% (%d of %d) | not up %d | too hard %d' % (v or 'no start', 100 * n / max(len(q), 1), n, len(q), sum(float(r['up']) < 0.6 and not r['error'] for r in q), sum(float(r['peak_n']) > 10 and not r['error'] for r in q)))
        return
    lo, hi = map(int, a.people.split('-'))
    scenes = sorted((ROBOTS[p % 5], SIX[p % 6], p) for p in range(lo, hi + 1))
    with open(a.out, 'x', newline='') as f, mp.get_context('spawn').Pool(a.workers) as pool:
        w = csv.writer(f)
        w.writerow(('robot', 'cond', 'person', 'gender', 'impairment'))
        w.writerows(pool.imap_unordered(look, scenes, chunksize=10))


if __name__ == '__main__':
    main()
