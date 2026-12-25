"""The same search for the simple controller as the scripts got (card 414): CMA-ES over the numbers of ``follows`` (blanket and towel: ``follows, looks``).

    ASSISTIVE_FRICTION=true python -m tools.fair.tune --task "sleeve off" --out DIR --workers 4
    python -m tools.fair.tune --tell DIR

Card 392 gave every script 1,200 runs of search and got 0 to 2 points on other people (3 to 5 on the bib). ``follows`` had 168 to 260 runs (card 390). Here it gets 480 more: 5 rounds, 8 settings, 12 people. Then the found
setting and card 390's on the same 120 other used people. Every run is a row of runs.csv; it goes on where it stopped.
"""
import argparse
import csv
import json
import multiprocessing as mp
import os
import pickle
from pathlib import Path

os.environ.setdefault('OMP_NUM_THREADS', '1')

import numpy as np                                                                                       # noqa: E402

from tools.classic.numbers import numbers                                                                # noqa: E402
from tools.classic.run import BODY, one                                                                  # noqa: E402
from tools.classic.search import RANGE                                                                   # noqa: E402
from tools.compare.run import LOCKED, sign                                                               # noqa: E402

PEOPLE = {'sleeve on': (400000, 405000), 'sleeve off': (427000, 421004), 'blanket': (7000, 2000), 'towel': (8000, 9000)}      # used people: the first for the search, from the second on for the comparison
ROUNDS, SETTINGS, SCENES, CHECK = 5, 8, 12, 120
FIELDS = ('phase', 'task', 'method', 'person', 'scene', 'good', 'good15', 'place', 'peak_n', 'counts', 'error', 'score')


def score(r):
    """As in card 392: 1 for a good run and up to 0.1 more the further its force is below 10 N; a failed one at most 0.3 for what it did, less for force over the limit."""
    n = float(r['peak_n']) if r['peak_n'] not in ('', None) else 99.0
    if int(r['good']):
        return 1.0 + 0.1 * max(0.0, 1 - n / 10)
    if r['error'] or r.get('place') in ('', None):
        return 0.0
    share = max(0.0, 1 - float(r['place']) / 9) if r['task'] == 'sleeve off' else min(float(r['place']) / (0.6 if r['task'] == 'sleeve on' else 0.9), 1.0)
    return 0.3 * share - 0.1 * min(max(n - 10, 0) / 20, 1)


def run(job):
    phase, task, method, person = job
    r = one((task, method, person))
    return dict(r, phase=phase, good15=int(bool(int(r['done']) and r['peak_n'] not in ('', None) and float(r['peak_n']) <= 15)), score=round(score(r), 4))


def go(a, pool, phase, methods, people):
    path = Path(a.out, 'runs.csv')
    new = not path.exists() or not path.stat().st_size                  # stopped before the first line was written
    rows = [] if new else [r for r in csv.DictReader(open(path)) if r['phase'] == phase]
    have = {(r['method'], int(r['person'])) for r in rows}
    todo = [(phase, a.task, m, p) for p in sorted(people, key=lambda p: (p % 5, p)) for m in methods if (m, p) not in have]
    with open(path, 'a', newline='') as f:
        w = csv.DictWriter(f, FIELDS, restval='', extrasaction='ignore')
        if new:
            w.writeheader()
            f.flush()
        for r in pool.imap_unordered(run, todo, chunksize=2):
            w.writerow(r)
            f.flush()
            rows.append(r)
    return rows


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--task', choices=list(PEOPLE))
    p.add_argument('--out')
    p.add_argument('--workers', type=int, default=4)
    p.add_argument('--rounds', type=int, default=ROUNDS, help='more than before: the same search goes on')
    p.add_argument('--tell')
    a = p.parse_args()
    if a.tell:
        return tell(a.tell)
    from assistive_mujoco.handover.cmaes import CMAES
    os.environ['ASSISTIVE_BODY'], os.environ['ASSISTIVE_FRICTION'] = BODY[a.task], 'true'
    Path(a.out).mkdir(parents=True, exist_ok=True)
    R = {k: v for k, v in RANGE[a.task].items() if k != 'cuff'}          # which end of the sleeve is settled: the cuff
    lo, hi = np.array(list(R.values())).T
    base = 'follows, looks' if a.task in ('blanket', 'towel') else 'follows'
    now = numbers(a.task, base)
    text = lambda x: base + '|' + '|'.join('%s=%.4g' % (k, v) for k, v in zip(R, lo + (hi - lo) * np.clip(x, 0, 1)))      # noqa: E731
    state, first, other = Path(a.out, 'state.pkl'), *PEOPLE[a.task]
    es, done = pickle.loads(state.read_bytes()) if state.exists() else (CMAES((np.array([now[k] for k in R]) - lo) / (hi - lo), 0.2, np.random.default_rng([414, len(a.task)]), SETTINGS), 0)
    assert not set(range(first, first + a.rounds * SCENES)) & set(LOCKED)
    with mp.get_context('spawn').Pool(a.workers, maxtasksperchild=8) as pool:
        for r in range(done, a.rounds):
            _, inside = es.ask()
            ways = [text(x) for x in inside]
            rows = go(a, pool, 'round %d' % r, ways, range(first + r * SCENES, first + (r + 1) * SCENES))
            S = [np.mean([float(q['score']) for q in rows if q['method'] == w and str(q['counts']) != '0']) for w in ways]
            es.tell(inside, [1 - s for s in S])
            state.write_bytes(pickle.dumps((es, r + 1)))
            print('%s round %d: score %.3f on average, best %.3f, step %.3f' % (a.task, r, np.mean(S), max(S), es.sigma), flush=True)
        found = text(es.mean)
        go(a, pool, 'check', [found, base], range(other, other + CHECK))
    Path(a.out, 'found.json').write_text(json.dumps(dict(task=a.task, base=base, found=found, runs=a.rounds * SETTINGS * SCENES)))
    tell(a.out)


def tell(folder):
    I = json.loads(Path(folder, 'found.json').read_text())
    R = [r for r in csv.DictReader(open(Path(folder, 'runs.csv'))) if r['phase'] == 'check' and r['counts'] != '0']
    G = {(r['method'], r['person']): r for r in R}
    P = [p for m, p in G if m == I['base'] and (I['found'], p) in G]
    for c in ('good', 'good15'):
        x, y = [int(G[I['found'], p][c]) for p in P], [int(G[I['base'], p][c]) for p in P]
        b, w = sum(i > j for i, j in zip(x, y)), sum(i < j for i, j in zip(x, y))
        print('%s, %s: found %d of %d, card 390 %d: %+.1f points (%d better, %d worse, p %.2g)' % (I['task'], '10 N' if c == 'good' else '15 N', sum(x), len(P), sum(y), 100 * (b - w) / len(P), b, w, sign(b, w)))
    print('  ', I['found'])


if __name__ == '__main__':
    main()
