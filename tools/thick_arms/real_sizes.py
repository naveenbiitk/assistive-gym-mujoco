"""Sleeve on with the arms of real adults (card 411, second test): the upper arm's circumference is drawn from the CDC's table for US adults from 20 years on.

    ASSISTIVE_BODY=tubes python -m tools.thick_arms.real_sizes 541200-541349 rows.csv [minutes]      # goes on where it stopped
    python -m tools.thick_arms.real_sizes --summarize rows.csv

Source: Anthropometric Reference Data, United States, 2015-2018, Vital and Health Statistics series 3, number 46, tables 22 (women) and 23 (men).
"""
import csv
import multiprocessing as mp
import os
import sys
import time

os.environ.setdefault('OMP_NUM_THREADS', '1')

import numpy as np                                                                                       # noqa: E402

SHARE = (5, 10, 15, 25, 50, 75, 85, 90, 95)
ROUND = {'female': (24.7, 25.9, 26.8, 28.3, 31.6, 35.5, 37.9, 39.9, 42.6), 'male': (27.5, 29.1, 29.9, 31.3, 34.4, 37.4, 39.3, 40.6, 42.8)}      # cm
OURS = {'female': 2 * np.pi * 3.55, 'male': 2 * np.pi * 4.3}            # cm: the gym's own arm
FIELDS = ('group', 'way', 'person', 'good', 'good15', 'share', 'peak_n', 'cloth_n', 'robot_n', 'robot', 'gender', 'size_mm', 'round_cm', 'drawn_cm', 'why', 'steps', 'at', 'seconds', 'error')


def gender(person):
    """As the scene draws it: the second of its draws (see tools/sleeve_off/run.py, ``trembles``)."""
    from gymnasium.utils import seeding
    r = seeding.np_random(person)[0]
    r.uniform(0.025, 0.5)
    return str(r.choice(['male', 'female']))


def size(person):
    """(times thicker, cm drawn). Below the thinnest 5 % and above the thickest 5 % the table ends, and so do we. In steps of 0.1: every step is a scene of its own."""
    g = gender(person)
    cm = float(np.interp(np.random.default_rng([411, person]).uniform(0, 100), SHARE, ROUND[g]))
    return max(1.0, round(cm / OURS[g], 1)), cm


def episode(job):
    person, way = job
    from tools.dressing_path.run import CONDS
    from tools.other_people import run as R
    from tools.thick_arms import why
    k, cm = size(person)
    group = 'usual' if k == 1 else '%g times thicker' % k
    CONDS.setdefault(group, (group, 1.0, k, {}))
    R.ARM.setdefault(group, 'healthy=1')
    if group != 'usual':
        R.SIZE.setdefault(group, dict(thick=k))
    why.with_rule('as it is' if way == 'before' else 'repaired')
    t = time.time()
    r = R.episode(('sleeve on', group, person, ''))
    n = r.get('peak_n', 99) if not r.get('error') else 99
    r.update(way=way, drawn_cm=round(cm, 1), round_cm=round(2 * np.pi * r['size_mm'] / 10, 1) if r.get('size_mm') else round(k * OURS[gender(person)], 1), gender=gender(person), seconds=round(time.time() - t),
             good15=int(not r.get('error') and r['share'] >= 0.6 and n <= 15))
    return {x: r.get(x, '') for x in FIELDS}


def several(jobs):
    return [episode(j) for j in jobs]


def touched(person):
    """The rule for thick arms starts at 5 cm radius; below it nothing changes, so one run stands for before and after."""
    from tools.tuned_script.run import THICK
    k = size(person)[0]
    return k * OURS[gender(person)] / (2 * np.pi) >= 100 * THICK


def summarize(path):
    from tools.dressing_path.run import sign_test
    R = list(csv.DictReader(open(path)))
    A = {r['person']: r for r in R if r['way'] == 'after'}
    B = {p: next((r for r in R if r['person'] == p and r['way'] == 'before'), A[p]) for p in A}
    for name, keep in (('all', lambda r: True), ('women', lambda r: r['gender'] == 'female'), ('men', lambda r: r['gender'] == 'male'), ('under 31.4 cm', lambda r: float(r['round_cm']) < 31.4),
                       ('31.4 to 35 cm', lambda r: 31.4 <= float(r['round_cm']) < 35.0), ('35 to 38 cm', lambda r: 35 <= float(r['round_cm']) < 38), ('38 to 43 cm', lambda r: float(r['round_cm']) >= 38), *((b, lambda r, b=b: r['robot'] == b or (not r['robot'] and False)) for b in ('Baxter', 'Jaco', 'PR2', 'Panda', 'Sawyer'))):
        P = [p for p in A if keep(A[p])]
        if not P:
            continue
        for k, n in (('good', 10), ('good15', 15)):
            b, a = [int(B[p][k]) for p in P], [int(A[p][k]) for p in P]
            w, l = sum(y > x for x, y in zip(b, a)), sum(y < x for x, y in zip(b, a))
            print('%-14s at most %d N: before %3.0f %% (%d of %d), after %3.0f %% (%d) | better %d, worse %d, p = %.2g' % (name, n, 100 * np.mean(b), sum(b), len(P), 100 * np.mean(a), sum(a), w, l, sign_test(w, l)))
    print('arms: mean %.1f cm women, %.1f men' % tuple(np.mean([float(r['round_cm']) for r in A.values() if r['gender'] == g]) for g in ('female', 'male')))
    print('misses after:', sorted((r['why'], r['robot'] or '?', r['round_cm']) for r in A.values() if r['good'] == '0'))


def main():
    if sys.argv[1] == '--summarize':
        return summarize(sys.argv[2])
    lo, hi = map(int, sys.argv[1].split('-'))
    end = time.time() + 60 * float(sys.argv[3] if len(sys.argv) > 3 else 1e6)
    from tools.compare.run import LOCKED
    assert not {*range(lo, hi + 1)} & LOCKED, 'these people are locked for the final test'
    assert os.environ.get('ASSISTIVE_FRICTION') == 'true' and os.environ.get('ASSISTIVE_BODY') == 'tubes'
    path, done = sys.argv[2], set()
    new = not os.path.exists(path)
    if not new:
        with open(path) as f:
            done = {(int(r['person']), r['way']) for r in csv.DictReader(f)}
    G = {}
    for p in range(lo, hi + 1):
        for w in ('before', 'after') if touched(p) else ('after',):
            if (p, w) not in done:
                G.setdefault((p % 5, size(p)[0], p), []).append((p, w))
    jobs = [G[k] for k in sorted(G)]
    print('%d runs to do, %d done' % (sum(map(len, jobs)), len(done)), flush=True)

    def given():
        for j in jobs:
            if time.time() < end:
                yield j
    with open(path, 'a', newline='') as f, mp.get_context('spawn').Pool(4, maxtasksperchild=6) as pool:
        w = csv.DictWriter(f, FIELDS)
        if new:
            w.writeheader()
        for rows in pool.imap_unordered(several, given()):
            w.writerows(rows)
            f.flush()


if __name__ == '__main__':
    main()
