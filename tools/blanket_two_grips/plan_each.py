"""The ceiling of planning: for each scene, search a path for the two ideal grips in the simulator itself (card #327).

    python tools/blanket_two_grips/plan_each.py --seeds 9040-9051 --workers 8 --out rows.csv

Four rounds of 16 paths for each scene, starting from the script's path; every round moves toward the best third (cross-entropy method).
A scene stops after the round with its first whole success. Then its best path and the script's path are run over the full 25 s.
"""
import argparse
import csv
import json
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

import numpy as np

from two_grips import FIELDS, HIGH, LOW, SPREAD, episode, score

SCRIPT = tuple(json.loads(Path(__file__).with_name('path.json').read_text())['paths']['two']['params'])


def main():
    from scene_check import seeds
    a = argparse.ArgumentParser()
    a.add_argument('--seeds', required=True)
    a.add_argument('--rounds', type=int, default=4)
    a.add_argument('--population', type=int, default=16)
    a.add_argument('--workers', type=int, default=8)
    a.add_argument('--out', required=True)
    a = a.parse_args()
    S = seeds(a.seeds)
    mean, sd = {s: np.array(SCRIPT) for s in S}, {s: np.array(SPREAD) for s in S}
    seen, open_ = {s: [] for s in S}, set(S)
    with open(a.out, 'x', newline='') as f, ProcessPoolExecutor(a.workers) as ex:
        w = csv.writer(f)
        w.writerow(FIELDS + ['path'])

        def go(jobs):
            rows = []
            for x in as_completed(futures := {ex.submit(episode, j): j for j in jobs}):
                r = x.result()
                w.writerow([*r, ' '.join('%g' % v for v in futures[x][1])])
                f.flush()
                rows.append((dict(zip(FIELDS, r)), futures[x][1]))
            return rows
        for g in range(a.rounds):
            jobs = []
            for s in sorted(open_):
                rng = np.random.default_rng((s, g))
                pop = [mean[s]] + [np.clip(rng.normal(mean[s], sd[s]), LOW, HIGH) for _ in range(a.population - 1)]
                jobs += [('r%d' % g, tuple(round(float(v), 4) for v in p), s, 130) for p in pop]
            for r, p in go(jobs):
                seen[r['seed']].append((score(r), r['success'], p))
            for s in sorted(open_):
                now = sorted(seen[s][-a.population:], key=lambda x: -x[0])[:a.population // 3]
                e = np.array([x[2] for x in now])
                mean[s], sd[s] = e.mean(0), np.maximum(e.std(0), np.array(SPREAD) * 0.3)
            open_ -= {s for s in S if any(x[1] for x in seen[s])}
            print(time.strftime('%H:%M:%S'), 'round', g, '| scenes solved %d of %d | still open %s' % (len(S) - len(open_), len(S), sorted(open_)), flush=True)
            if not open_:
                break
        best = {s: max(seen[s], key=lambda x: (x[1], x[0]))[2] for s in S}
        full = go([('best', best[s], s, 250) for s in S] + [('two', SCRIPT, s, 250) for s in S])
    for m in ('two', 'best'):                    # 'script' is the name of the one-arm robot's script in two_grips.episode
        v = [r for r, _ in full if r['method'] == m]
        print('%-6s over the full time: %d of %d scenes | cloth on the person, peak N, median %.1f, most %.1f | errors %d' % (
            m, sum(r['success'] for r in v), len(v), np.median([r['cloth_n'] for r in v]), max(r['cloth_n'] for r in v), sum(bool(r['error']) for r in v)))
    print('paths tried in each scene:', {s: len(seen[s]) for s in S})


if __name__ == '__main__':
    main()
