"""Score answers to the physical-outcome question set, and run the scorer's sanity check (pass bar 3).

    python benchmark/physical_outcome/score.py --set benchmark/physical_outcome/set --answers ANSWERS.jsonl
    python benchmark/physical_outcome/score.py --set benchmark/physical_outcome/set --sanity

ANSWERS.jsonl: one {"id": ..., "answer": "yes" | "no"} per line. A missing item, or an answer that is neither yes nor
no, counts as wrong. Accuracy is reported per family and overall, with a 95 % Wilson interval and a two-sided exact
binomial test against 50 %.
"""
import argparse, json, math
from pathlib import Path

import numpy as np


def wilson(k, n, z=1.96):
    if n == 0:
        return (float('nan'),) * 2
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return c - h, c + h


def binom_p(k, n):
    """Two-sided exact test of k successes in n against p = 0.5."""
    pk = [math.comb(n, i) / 2 ** n for i in range(n + 1)]
    return min(1.0, sum(x for x in pk if x <= pk[k] * (1 + 1e-9)))


def normalise(a):
    a = str(a or '').strip().lower().strip('.!" ')
    return a if a in ('yes', 'no') else None


def score(items, answers):
    fams = sorted({it['family'] for it in items})
    out = {}
    for fam in fams + ['all']:
        sel = [it for it in items if fam == 'all' or it['family'] == fam]
        k = sum(normalise(answers.get(it['id'])) == it['answer'] for it in sel)
        n = len(sel)
        lo, hi = wilson(k, n)
        out[fam] = dict(correct=k, n=n, accuracy=k / n, ci95=[round(lo, 3), round(hi, 3)], p_vs_half=binom_p(k, n))
    return out


def load(path):
    return [json.loads(l) for l in open(path) if l.strip()]


def main():
    p = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    p.add_argument('--set', required=True)
    p.add_argument('--answers')
    p.add_argument('--sanity', action='store_true')
    p.add_argument('--out')
    a = p.parse_args()
    items = load(Path(a.set) / 'items.jsonl')
    if a.sanity:
        rng = np.random.default_rng(0)
        cases = {
            'oracle': {it['id']: it['answer'] for it in items},
            'inverted': {it['id']: {'yes': 'no', 'no': 'yes'}[it['answer']] for it in items},
            'always_yes': {it['id']: 'yes' for it in items},
            'always_no': {it['id']: 'no' for it in items},
            'random_seed0': {it['id']: rng.choice(['yes', 'no']) for it in items},
            'unparseable': {it['id']: 'maybe' for it in items},
        }
        res = {k: score(items, v) for k, v in cases.items()}
        ok = (res['oracle']['all']['accuracy'] == 1.0 and res['inverted']['all']['accuracy'] == 0.0
              and all(0.4 <= res[k]['all']['accuracy'] <= 0.6 for k in ('always_yes', 'always_no', 'random_seed0'))
              and res['unparseable']['all']['accuracy'] == 0.0)
        res['pass_bar_3'] = ok
        for k, v in res.items():
            print(k, v if isinstance(v, bool) else '%.3f' % v['all']['accuracy'])
    else:
        ans = {r['id']: r['answer'] for r in load(a.answers)}
        res = score(items, ans)
        for fam, v in res.items():
            print('%-6s %3d/%3d  %.3f  CI %s  p=%.3g' % (fam, v['correct'], v['n'], v['accuracy'], v['ci95'], v['p_vs_half']))
    if a.out:
        json.dump(res, open(a.out, 'w'), indent=1)


if __name__ == '__main__':
    main()
