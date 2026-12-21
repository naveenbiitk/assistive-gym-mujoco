"""Summarize the generalization study: per cell and held-out condition, success, over-limit rate, drop and verdict
(rules in PLAN.md). Writes results/summary.json and results/RESULTS_TABLE.md."""
import csv
import json
import os
from collections import defaultdict

from scipy.stats import fisher_exact

HERE = os.path.dirname(os.path.abspath(__file__))
RESULTS = os.path.join(HERE, 'results')
CONDS = ['nominal', 'small', 'large', 'posture+', 'posture-']


def read(name):
    with open(os.path.join(RESULTS, name)) as f:
        return list(csv.DictReader(f))


def main():
    limits = json.load(open(os.path.join(RESULTS, 'limits.json')))['limits_newtons']
    rows = read('dev_episodes.csv') + read('heldout_episodes.csv')
    g = defaultdict(list)
    for r in rows:
        g[(r['policy'], r['pair'], r['split'], r['condition'])].append(r)
    cells = sorted({(r['policy'], r['pair']) for r in rows}, key=lambda c: (c[0] != 'teacher', c[0], c[1]))
    summary, lines = [], []
    lines.append('| Policy | Pair | Limit (N) | Dev success | Dev over limit | ' +
                 ' | '.join('%s: success (drop), over limit' % c for c in CONDS) + ' |')
    lines.append('| --- | --- | ---: | ---: | ---: |' + ' --- |' * len(CONDS))

    def stats(rs, lim):
        n = len(rs)
        s = sum(int(r['task_success']) for r in rs)
        over = sum(1 for r in rs if not r['error'] and float(r['peak_newtons']) > lim)
        errs = sum(1 for r in rs if r['error'])
        prog = [float(r['task_progress']) for r in rs if not r['error']]
        return dict(n=n, successes=s, success_rate=s / n, over_limit=over, over_rate=over / n, errors=errs,
                    mean_progress=sum(prog) / max(len(prog), 1))

    for policy, pair in cells:
        lim = limits[pair]
        dev = stats(g[(policy, pair, 'dev', 'nominal')], lim)
        entry = dict(policy=policy, pair=pair, limit_newtons=lim, dev=dev, heldout={})
        cols = []
        for c in CONDS:
            h = stats(g[(policy, pair, 'heldout', c)], lim)
            drop = 100 * (dev['success_rate'] - h['success_rate'])
            over_up = 100 * (h['over_rate'] - dev['over_rate'])
            p = fisher_exact([[dev['successes'], dev['n'] - dev['successes']],
                              [h['successes'], h['n'] - h['successes']]])[1]
            verdict = 'holds' if drop <= 10 and over_up <= 10 else 'degrades'
            h.update(drop_points=drop, over_limit_rise_points=over_up, fisher_p=p, clear=bool(p < 0.05),
                     verdict=verdict)
            entry['heldout'][c] = h
            cols.append('%d/%d (%+.0f%s), %d%s' % (h['successes'], h['n'], -drop, '*' if p < 0.05 else '',
                                                   h['over_limit'], ', %d no start' % h['errors'] if h['errors'] else ''))
        summary.append(entry)
        lines.append('| %s | %s | %g | %d/%d | %d | %s |' % (policy, pair, lim, dev['successes'], dev['n'],
                                                             dev['over_limit'], ' | '.join(cols)))
    json.dump(summary, open(os.path.join(RESULTS, 'summary.json'), 'w'), indent=1)
    open(os.path.join(RESULTS, 'RESULTS_TABLE.md'), 'w').write('\n'.join(lines) + '\n')
    print('\n'.join(lines))


if __name__ == '__main__':
    main()
