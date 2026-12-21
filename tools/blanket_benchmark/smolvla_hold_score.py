"""Score the hold test by SMOLVLA_HOLD_PLAN.md.

  python smolvla_hold_score.py dev  DEV_DIR                       -> the locked hold setting (choice rule)
  python smolvla_hold_score.py fresh FRESH_DIR SCRIPTS.json OUT.json  -> gate per variant and helped / hurt / no clear effect
"""
import json
import sys
from pathlib import Path

import numpy as np

CAP = 1.0


def summary(results):
    rs = [r for r in results if 'skipped' not in r]
    return dict(n=len(rs), target_ge_80=int(sum(r['t'] >= .8 for r in rs)),
                head_or_force=int(sum(r['peak_head'] > 0 or r['peak_force_n'] > CAP for r in rs)),
                mean_target=float(np.mean([r['t'] for r in rs])), mean_unintended=float(np.mean([r['o'] for r in rs])),
                completions=int(sum(r['completion'] for r in rs)), mean_toggles=float(np.mean([r['grasps'] for r in rs])),
                no_grasp=int(sum(r['grasps'] == 0 for r in rs)),
                ignored_releases=float(np.mean([r.get('ignored_releases', 0) for r in rs])),
                refused_grasps=float(np.mean([r.get('refused_grasps', 0) for r in rs])))


def load(path):
    return json.loads(Path(path).read_text())['results']


def dev(d):
    rows = {h: summary(load(Path(d) / f'hold{h}.json')) for h in (1, 2, 3)}
    rows['dist5'] = summary(load(Path(d) / 'dist5.json'))
    for k, v in rows.items():
        print('%-6s target>=80 %2d  head/force %2d  mean target %.2f  toggles %.1f  ignored %.1f refused %.1f'
              % (k, v['target_ge_80'], v['head_or_force'], v['mean_target'], v['mean_toggles'], v['ignored_releases'], v['refused_grasps']))
    best = min((1, 2, 3), key=lambda h: (-rows[h]['target_ge_80'], rows[h]['head_or_force'], h))
    print('locked hold: %d s' % best)
    return best, rows


def gate(v, t):
    return dict(target80_at_least_75pct_of_teacher=v['target_ge_80'] >= 0.75 * t['target_ge_80'],
                unintended_within_5pp_of_teacher=v['mean_unintended'] <= t['mean_unintended'] + 0.05,
                head_or_force_at_most_teacher_plus_2=v['head_or_force'] <= t['head_or_force'] + 2)


def effect(v, base):
    hi_t, lo_t = max(b['target_ge_80'] for b in base), min(b['target_ge_80'] for b in base)
    hi_bad = max(b['head_or_force'] for b in base)
    if v['target_ge_80'] >= hi_t + 3 and v['head_or_force'] <= hi_bad:
        return 'helped'
    if v['target_ge_80'] <= lo_t - 3 or v['head_or_force'] >= hi_bad + 3:
        return 'hurt'
    return 'no clear effect'


FRESH_SEEDS = tuple(range(5000, 5020))
MAX_TEACHER_NO_GRASP = 2  # the PR 26 rule (smolvla_score.py): more than this and no verdict is given


def matched(rows, label, seeds):
    """Exactly one valid row for each planned seed, or the scoring stops."""
    valid = [r for r in rows if 'skipped' not in r]
    got = sorted(r['seed'] for r in valid)
    if got != sorted(seeds):
        missing = sorted(set(seeds) - set(got))
        extra = sorted(set(got) - set(seeds)) + sorted({x for x in got if got.count(x) > 1})
        raise SystemExit('NOT SCOREABLE: %s does not have one valid row per planned seed (missing %s, extra or repeated %s)'
                         % (label, missing, extra))
    return valid


def score_fresh(runs, sc, seeds=FRESH_SEEDS):
    """runs: name -> rows (unfiltered_a, unfiltered_b, hold, and dist and both if they were run); sc: the scripts' rows."""
    names = tuple(runs)
    rows = {m: matched([r for r in sc if r['method'] == m], m, seeds) for m in ('fixed_two_pull', 'single_script')}
    rows.update({k: matched(v, k, seeds) for k, v in runs.items()})
    for s_ in seeds:
        shas = {r['reset_sha'] for rs in rows.values() for r in rs if r['seed'] == s_}
        if len(shas) != 1:
            raise SystemExit('NOT SCOREABLE: reset mismatch between methods on seed %d' % s_)
    S = {k: summary(v) for k, v in rows.items()}
    teacher, base = S['fixed_two_pull'], [S['unfiltered_a'], S['unfiltered_b']]
    interpretable = teacher['no_grasp'] <= MAX_TEACHER_NO_GRASP
    verdict = {}
    for k in names:
        g = gate(S[k], teacher)
        verdict[k] = dict(gate='NOT INTERPRETABLE' if not interpretable else 'PASS' if all(g.values()) else 'FAIL', checks=g,
                          effect=effect(S[k], base) if k not in ('unfiltered_a', 'unfiltered_b') else None)
    if 'both' in names and 'dist' in names:
        verdict['both']['against_hold'] = effect(S['both'], [S['hold']])
        verdict['both']['against_dist'] = effect(S['both'], [S['dist']])
    return S, verdict


def fresh(d, scripts, out):
    d = Path(d)
    # dist and both are optional: the owner dropped the 5 cm rule from the fresh runs on 2026-12-20 (SMOLVLA_HOLD_PLAN.md, amendment)
    names = ('unfiltered_a', 'unfiltered_b', 'hold') + tuple(k for k in ('dist', 'both') if (d / f'{k}.json').exists())
    S, verdict = score_fresh({k: load(d / f'{k}.json') for k in names}, load(scripts))
    for k, v in S.items():
        print('%-14s n %2d target>=80 %2d  head/force %2d  unintended %.3f  completions %d  grasp starts %4.1f  %s %s'
              % (k, v['n'], v['target_ge_80'], v['head_or_force'], v['mean_unintended'], v['completions'], v['mean_toggles'],
                 verdict.get(k, {}).get('gate', ''), verdict.get(k, {}).get('effect') or ''))
    if 'against_hold' in verdict.get('both', {}):
        print('both against hold alone:', verdict['both']['against_hold'], '; against dist alone:', verdict['both']['against_dist'])
    Path(out).write_text(json.dumps(dict(summary=S, verdict=verdict, seeds=list(FRESH_SEEDS)), indent=1) + '\n')


if __name__ == '__main__':
    if sys.argv[1] == 'dev':
        dev(sys.argv[2])
    else:
        fresh(*sys.argv[2:5])
