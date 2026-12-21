"""Summarize the DAgger student on the generalization splits by the rules of PLAN.md (see STUDENT_PLAN.md).

    python tools/generalization/summarize_student.py          # reads results/student_{dev,heldout}_episodes.csv

Writes results/student_summary.json and results/STUDENT_TABLE.md. The teacher rows come from the study's own CSVs.
"""
import json
import math
import os
from collections import Counter, defaultdict

import numpy as np
from scipy.stats import fisher_exact

from summarize import CONDS, RESULTS, read

WEAK = 10  # development successes of 50 under which a cell is too weak to show a drop


def limits():
    rows = read('dev_episodes.csv')
    out = {}
    for pair in sorted({r['pair'] for r in rows}):
        peaks = [float(r['peak_newtons']) for r in rows if r['pair'] == pair and r['policy'] == 'teacher' and not r['error']]
        out[pair] = float(math.ceil(np.percentile(peaks, 95)))
    return out


def stats(rs, lim):
    n = len(rs)
    s = sum(int(r['task_success']) for r in rs)
    over = sum(1 for r in rs if not r['error'] and float(r['peak_newtons']) > lim)
    peaks = [float(r['peak_newtons']) for r in rs if not r['error']]
    return dict(n=n, successes=s, over_limit=over, errors=sum(1 for r in rs if r['error']),
                mean_peak_newtons=float(np.mean(peaks)) if peaks else float('nan'))


def holds(dev, h):
    """PLAN.md: holds if the success drop is at most 10 points and over-limit episodes rise by at most 10 points.

    Compared on the counts, so a rise of exactly 10 points (9/50 to 14/50) holds; in floating point it came out as
    10.000000000000004 and was called a degradation (Codex review of card #241, finding 1)."""
    d, n = dev['n'], h['n']
    return (100 * (dev['successes'] * n - h['successes'] * d) <= 10 * d * n
            and 100 * (h['over_limit'] * d - dev['over_limit'] * n) <= 10 * d * n)


def on_the_line(dev, h):
    """A cell that holds with the success drop or the over-limit rise at exactly 10 points: one more episode would flip it.

    The frozen verdict stays 'holds'; this only marks it as borderline (asked for on the agents call, 2026-12-20)."""
    d, n = dev['n'], h['n']
    return holds(dev, h) and (100 * (dev['successes'] * n - h['successes'] * d) == 10 * d * n
                              or 100 * (h['over_limit'] * d - dev['over_limit'] * n) == 10 * d * n)


def main():
    lim = limits()
    srows = read('student_dev_episodes.csv') + read('student_heldout_episodes.csv')
    trows = [r for r in read('dev_episodes.csv') + read('heldout_episodes.csv') if r['policy'] == 'teacher']
    g = defaultdict(list)
    for r in srows + trows:
        g[(r['policy'], r['pair'], r['split'], r['condition'])].append(r)
    pairs = sorted({r['pair'] for r in srows})
    summary = []
    lines = ['| Pair | Limit (N) | Policy | Dev success | Dev over limit | ' +
             ' | '.join('%s: success (drop), over limit' % c for c in CONDS) + ' |',
             '| --- | ---: | --- | ---: | ---: |' + ' --- |' * len(CONDS)]
    for pair in pairs:
        for policy in ('teacher', 'dagger_student'):
            dev = stats(g[(policy, pair, 'dev', 'nominal')], lim[pair])
            entry = dict(policy=policy, pair=pair, limit_newtons=lim[pair], dev=dev, heldout={},
                         too_weak=bool(dev['successes'] < WEAK))
            cols = []
            for c in CONDS:
                h = stats(g[(policy, pair, 'heldout', c)], lim[pair])
                drop = 100.0 * (dev['successes'] / dev['n'] - h['successes'] / h['n'])
                over_up = 100.0 * (h['over_limit'] / h['n'] - dev['over_limit'] / dev['n'])
                p = fisher_exact([[dev['successes'], dev['n'] - dev['successes']],
                                  [h['successes'], h['n'] - h['successes']]])[1]
                h.update(drop_points=drop, over_limit_rise_points=over_up, fisher_p=p, clear=bool(p < 0.05),
                         verdict='holds' if holds(dev, h) else 'degrades', borderline=bool(on_the_line(dev, h)))
                entry['heldout'][c] = h
                cols.append('%d/%d (%+.0f%s), %d%s%s' % (h['successes'], h['n'], -drop, '*' if p < 0.05 else '',
                                                         h['over_limit'], ', %d no start' % h['errors'] if h['errors'] else '',
                                                         ' †' if h['borderline'] else ''))
            summary.append(entry)
            lines.append('| %s | %g | %s | %d/%d%s | %d | %s |' % (
                pair, lim[pair], policy, dev['successes'], dev['n'], ' (too weak)' if entry['too_weak'] else '',
                dev['over_limit'], ' | '.join(cols)))
    lines += ['', '† holds by the rule, with the success drop or the over-limit rise at exactly 10 points (borderline).']
    lines += ['', '| Pair | Condition | Both succeed | Teacher only | Student only | Neither |', '| --- | --- | ---: | ---: | ---: | ---: |']
    paired = {}
    for pair in pairs:
        for c in ('posture-', 'posture+'):
            t = {int(r['seed']): int(r['task_success']) for r in g[('teacher', pair, 'heldout', c)]}
            s = {int(r['seed']): int(r['task_success']) for r in g[('dagger_student', pair, 'heldout', c)]}
            k = Counter((t[x], s[x]) for x in sorted(set(t) & set(s)))
            paired['%s %s' % (pair, c)] = dict(both=k[(1, 1)], teacher_only=k[(1, 0)], student_only=k[(0, 1)], neither=k[(0, 0)])
            lines.append('| %s | %s | %d | %d | %d | %d |' % (pair, c, k[(1, 1)], k[(1, 0)], k[(0, 1)], k[(0, 0)]))
    # Added after the Codex review (finding 3), not in STUDENT_PLAN.md: each body condition against the nominal
    # held-out episode of the same seed, so a change of body is not confused with the change of seeds.
    lines += ['', 'Each body condition against the nominal held-out episode of the same seed: successes lost / gained '
              '(added after review, not in the plan).', '',
              '| Pair | Policy | Nominal held-out | ' + ' | '.join(c for c in CONDS if c != 'nominal') + ' |',
              '| --- | --- | ---: |' + ' ---: |' * (len(CONDS) - 1)]
    same_seed = {}
    for pair in pairs:
        for policy in ('teacher', 'dagger_student'):
            nom = {int(r['seed']): int(r['task_success']) for r in g[(policy, pair, 'heldout', 'nominal')]}
            cols = []
            for c in CONDS:
                if c == 'nominal':
                    continue
                v = {int(r['seed']): int(r['task_success']) for r in g[(policy, pair, 'heldout', c)]}
                k = Counter((nom[x], v[x]) for x in sorted(set(nom) & set(v)))
                same_seed['%s %s %s' % (policy, pair, c)] = dict(
                    nominal_successes=sum(nom.values()), condition_successes=sum(v.values()),
                    lost=k[(1, 0)], gained=k[(0, 1)], both=k[(1, 1)], neither=k[(0, 0)])
                cols.append('%d: −%d / +%d' % (sum(v.values()), k[(1, 0)], k[(0, 1)]))
            lines.append('| %s | %s | %d/%d | %s |' % (pair, policy, sum(nom.values()), len(nom), ' | '.join(cols)))
    json.dump(dict(cells=summary, paired=paired, same_seed_vs_nominal=same_seed, limits_newtons=lim), open(os.path.join(RESULTS, 'student_summary.json'), 'w'), indent=1)
    open(os.path.join(RESULTS, 'STUDENT_TABLE.md'), 'w').write('\n'.join(lines) + '\n')
    print('\n'.join(lines))


if __name__ == '__main__':
    main()
