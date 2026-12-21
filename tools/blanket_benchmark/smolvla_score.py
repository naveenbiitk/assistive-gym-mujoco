"""Score held-out results by SMOLVLA_PLAN.md: smolvla vs the teacher (fixed_two_pull), with Dot's single pull."""
import argparse
import json
from pathlib import Path

import numpy as np

CAP = 1.0
METHODS = ('smolvla', 'fixed_two_pull', 'single_script')


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--smolvla', type=Path, required=True)
    ap.add_argument('--scripts', type=Path, required=True)
    ap.add_argument('--out', type=Path, required=True)
    a = ap.parse_args()
    rows = json.loads(a.smolvla.read_text())['results'] + json.loads(a.scripts.read_text())['results']
    skipped = sorted({r['seed'] for r in rows if 'skipped' in r})
    by = {}
    for r in rows:
        if 'skipped' not in r:
            by.setdefault(r['seed'], {})[r['method']] = r
    seeds = sorted(s for s in by if s not in skipped and all(m in by[s] for m in METHODS))
    for s in seeds:
        assert len({by[s][m]['reset_sha'] for m in METHODS}) == 1, f'reset mismatch on seed {s}'

    def bad(r):
        return r['peak_head'] > 0 or r['peak_force_n'] > CAP

    stats = {}
    for m in METHODS:
        rs = [by[s][m] for s in seeds]
        stats[m] = dict(mean_target_exposed=float(np.mean([r['t'] for r in rs])),
                        mean_unintended_exposed=float(np.mean([r['o'] for r in rs])),
                        target_ge_80=int(sum(r['t'] >= .8 for r in rs)),
                        completions=int(sum(r['completion'] for r in rs)),
                        head_or_force_scenes=int(sum(bad(r) for r in rs)),
                        no_grasp=int(sum(r['grasps'] == 0 for r in rs)),
                        mean_grasp_toggles=float(np.mean([r['grasps'] for r in rs])))
    v, t = stats['smolvla'], stats['fixed_two_pull']
    checks = {
        'target80_at_least_75pct_of_teacher': v['target_ge_80'] >= 0.75 * t['target_ge_80'],
        'unintended_within_5pp_of_teacher': v['mean_unintended_exposed'] <= t['mean_unintended_exposed'] + 0.05,
        'head_or_force_at_most_teacher_plus_2': v['head_or_force_scenes'] <= t['head_or_force_scenes'] + 2,
    }
    interpretable = t['no_grasp'] <= 2 and len(seeds) > 0
    verdict = 'NOT INTERPRETABLE' if not interpretable else 'PASS' if all(checks.values()) else 'FAIL'
    out = dict(scenes_scored=len(seeds), skipped_seeds=skipped, verdict=verdict, checks=checks, stats=stats,
               per_scene=[{'seed': s, **{m: dict(t=round(by[s][m]['t'], 3), o=round(by[s][m]['o'], 3),
                                                  force=round(by[s][m]['peak_force_n'], 2), grasps=by[s][m]['grasps'],
                                                  completion=by[s][m]['completion']) for m in METHODS}}
                          for s in seeds])
    a.out.write_text(json.dumps(out, indent=1, allow_nan=False) + '\n')
    print(json.dumps({k: v for k, v in out.items() if k != 'per_scene'}, indent=1))


if __name__ == '__main__':
    main()
