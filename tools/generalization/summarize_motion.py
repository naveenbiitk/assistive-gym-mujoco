"""Summarize the moving-person card (MOTION_PLAN.md): per cell and schedule, paired against the still control.

    python tools/generalization/summarize_motion.py   # writes results/MOTION_TABLE.md and results/motion_summary.json
"""
import csv
import json
import math
import os
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
RESULTS = os.path.join(HERE, 'results')
SCHEDULES = ['move+', 'move-', 'fidget-']


def sign_test_p(b, c):
    """Exact two-sided sign test on discordant pairs (b still-only successes, c moved-only successes)."""
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    p = sum(math.comb(n, i) for i in range(0, k + 1)) / 2 ** n
    return min(1.0, 2 * p)


def fisher_p(a, n1, c, n2):
    """Two-sided Fisher exact on a/n1 vs c/n2 successes."""
    tot = a + c
    def pmf(x):
        return math.comb(n1, x) * math.comb(n2, tot - x) / math.comb(n1 + n2, tot)
    p0 = pmf(a)
    return min(1.0, sum(pmf(x) for x in range(max(0, tot - n2), min(n1, tot) + 1) if pmf(x) <= p0 * (1 + 1e-9)))


def main():
    rows = list(csv.DictReader(open(os.path.join(RESULTS, 'motion_episodes.csv'))))
    limits = json.load(open(os.path.join(RESULTS, 'limits.json')))['limits_newtons']
    pr27 = defaultdict(int)
    for r in csv.DictReader(open(os.path.join(RESULTS, 'heldout_episodes.csv'))):
        if r['condition'] == 'nominal':
            pr27[(r['pair'], r['policy'])] += int(r['task_success'])
    by = defaultdict(dict)
    for r in rows:
        by[(r['pair'], r['policy'], r['schedule'])][int(r['seed'])] = r
    cells = sorted({(p, pol) for p, pol, _ in by})
    out, lines = [], ['| Policy | Pair | Still | Harness (PR 27 nominal) | move+ | move− | fidget− | Moved° (move−) |',
                      '| --- | --- | ---: | --- | --- | --- | --- | ---: |']
    for pair, pol in cells:
        still = by[(pair, pol, 'still')]
        lim = limits.get(pair, float('inf'))

        def over(rs):
            return sum(1 for r in rs.values() if r['peak_newtons'] not in ('', 'nan') and float(r['peak_newtons']) > lim)
        s_succ = sum(int(r['task_success']) for r in still.values())
        s_over = over(still)
        n = len(still)
        harness_p = fisher_p(s_succ, n, pr27[(pair, pol)], 50) if (pair, pol) in pr27 else None
        harness = ('n/a' if harness_p is None else '%d/50, %s' % (pr27[(pair, pol)], 'ok' if harness_p >= 0.05
                                                                     else 'DIFFERS p=%.3f' % harness_p))
        cell = dict(pair=pair, policy=pol, still=s_succ, n=n, still_over=s_over, harness_pr27=pr27.get((pair, pol)),
                    harness_p=harness_p, errors=sum(1 for r in still.values() if r['error']), schedules={})
        txt = []
        moved_deg = ''
        for sch in SCHEDULES:
            mv = by.get((pair, pol, sch), {})
            m_succ = sum(int(r['task_success']) for r in mv.values())
            b = sum(1 for s, r in still.items() if int(r['task_success']) and s in mv and not int(mv[s]['task_success']))
            c = sum(1 for s, r in still.items() if not int(r['task_success']) and s in mv and int(mv[s]['task_success']))
            p = sign_test_p(b, c)
            drop = 100.0 * (s_succ - m_succ) / max(n, 1)
            m_over = over(mv)
            over_up = 100.0 * (m_over - s_over) / max(n, 1)
            verdict = 'holds' if drop <= 10 and over_up <= 10 else 'degrades'
            if p < 0.05 and drop >= 30:
                verdict = 'breaks'
            degs = [float(r['moved_deg']) for r in mv.values() if r['moved_deg'] not in ('', 'nan')]
            md = sorted(degs)[len(degs) // 2] if degs else float('nan')
            if sch == 'move-':
                moved_deg = '%.1f' % md
            cell['schedules'][sch] = dict(success=m_succ, drop_points=drop, sign_p=p, over=m_over,
                                          over_up_points=over_up, verdict=verdict, median_moved_deg=md,
                                          errors=sum(1 for r in mv.values() if r['error']))
            txt.append('%d (%s%s, over %d)' % (m_succ, verdict, ', p=%.3f' % p if p < 0.05 else '', m_over))
        out.append(cell)
        lines.append('| %s | %s | %d (over %d) | %s | %s | %s | %s | %s |' % (pol, pair, s_succ, s_over, harness, *txt,
                                                                          moved_deg))
    with open(os.path.join(RESULTS, 'MOTION_TABLE.md'), 'w') as f:
        f.write('Successes of 50 per schedule (seeds 174000-174049). Verdict vs the still control on the same seeds; '
                'p = exact sign test on discordant seeds; over = episodes above the PR 27 contact limit.\n\n')
        f.write('\n'.join(lines) + '\n')
    with open(os.path.join(RESULTS, 'motion_summary.json'), 'w') as f:
        json.dump(out, f, indent=1)
    print('\n'.join(lines))


if __name__ == '__main__':
    main()
