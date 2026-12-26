"""Finds numbers for ``around.py`` by a search (CMA-ES), first with an ideal hand (hub card #408). Every try is kept in <folder>/tries.csv.

    python -m tools.measured_fabric.tune --sleeve cotton,hoop=90 --people 440000 --out folder --minutes 4        # goes on where it stopped
"""
import argparse
import csv
import multiprocessing as mp
import os
import pickle
import time

os.environ.setdefault('OMP_NUM_THREADS', '1')
import numpy as np

#           name      low    high   first
NUMBERS = (('corner', 0.0,   0.10,  0.03),
           ('up',    -0.03,  0.05,  0.0),
           ('up2',   -0.03,  0.05,  0.0),
           ('before', 0.0,   0.15,  0.07),
           ('after',  0.0,   0.15,  0.07),
           ('turn',   0.6,   1.2,   1.0),
           ('speed',  0.004, 0.015, 0.008),
           ('careful', 0.3,  1.0,   0.7),
           ('soft',   1.0,   6.0,   3.0),
           ('beyond', -0.03, 0.06,  0.02))
LOW, HIGH, FIRST = (np.array([n[k] for n in NUMBERS]) for k in (1, 2, 3))
_ENV = {}


def text(x):
    return 'around|' + '|'.join('%s=%.4g' % (n[0], v) for n, v in zip(NUMBERS, x))


def quick(job):
    """One person, ideal hand, the arm known exactly; one robot's scene for all (the robot stays parked). Stops when the outcome is clear."""
    x, person = job
    from tools.dressing_path.ring import ring_up
    from tools.dressing_path.run import SIX
    from tools.measured_fabric.ideal import Ideal
    from tools.measured_fabric.run import around
    from tools.tuned_script import run as s
    cond, peak, up, most = SIX[person % 6], 0.0, 0.0, 0.0
    try:
        if cond not in _ENV:
            s._ENVS.clear()
            _ENV[cond] = s.env_of('Sawyer', cond)
        env = _ENV[cond]
        env.reset(seed=person)
        u = env.unwrapped
        m = Ideal(u, around(u, text(x)))
        try:
            rest = 0
            for _ in range(200):
                _, _, term, trunc, info = env.step(m.action())
                peak = max(peak, info['cloth_force_on_human_newtons'])
                up = ring_up(u)[0]
                most = max(most, up)
                rest += m.teacher.finished
                if rest > 5 or peak > 15 or term or trunc:
                    break
        finally:
            m.hand.restore()
    except Exception as err:                                            # noqa: BLE001
        _ENV.clear()
        return 0.0, 99.0, repr(err)[:80]
    return up, peak, ''


def score(up, peak):
    return 1 + (10 - peak) / 20 if up >= 0.6 and peak <= 10 else 0.5 * min(up / 0.6, 1) - max(0.0, peak - 10) / 20


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('--sleeve', default='cotton,hoop=90')
    a.add_argument('--people', type=int, default=440000, help='the first; every round takes the next ones')
    a.add_argument('--each', type=int, default=6)
    a.add_argument('--candidates', type=int, default=10)
    a.add_argument('--workers', type=int, default=4)
    a.add_argument('--minutes', type=float, default=4)
    a.add_argument('--out')
    a = a.parse_args()
    os.environ['ASSISTIVE_SLEEVE'], os.environ['ASSISTIVE_FRICTION'] = a.sleeve, 'true'
    from assistive_mujoco.handover.cmaes import CMAES
    os.makedirs(a.out, exist_ok=True)
    state, log, end = os.path.join(a.out, 'state.pkl'), os.path.join(a.out, 'tries.csv'), time.time() + 60 * a.minutes
    es, r = pickle.load(open(state, 'rb')) if os.path.exists(state) else (CMAES((FIRST - LOW) / (HIGH - LOW), 0.2, np.random.default_rng(408), a.candidates), 0)
    longest = 0
    with mp.get_context('spawn').Pool(a.workers) as pool, open(log, 'a', newline='') as f:
        w = csv.writer(f)
        while time.time() + longest < end:
            t = time.time()
            z, inside = es.ask()
            X = [LOW + (HIGH - LOW) * p for p in inside]
            P = [a.people + r * a.each + k for k in range(a.each)]
            jobs = [(x, p) for p in P for x in X]
            got = pool.map(quick, jobs, chunksize=2)
            S = np.array([score(*g[:2]) for g in got]).reshape(len(P), len(X))
            w.writerows([r, p, text(x), round(g[0], 3), round(g[1], 2), g[2]] for (x, p), g in zip(jobs, got))
            f.flush()
            es.tell(z, 2 - S.mean(axis=0))
            r += 1
            with open(state, 'wb') as g:
                pickle.dump((es, r), g)
            mean = LOW + (HIGH - LOW) * np.clip(es.mean, 0, 1)
            longest = max(longest, time.time() - t)
            print('round %d: good %.0f %%, best candidate %.2f, %.0f s | %s' % (r, 100 * np.mean(S >= 1), S.mean(axis=0).max(), time.time() - t, text(mean)), flush=True)


if __name__ == '__main__':
    main()
