"""Table: teacher, old best (all-day batch) and DAgger student per pair, held-out seeds 130000-130049.

    python tools/distill_compare.py --old runs/all_day_rl/runs --new docs/experiments/2026-12-15-dagger-generalist/summary.json
"""
import argparse
import glob
import json
import os


def old_best(root):
    best = {}
    for f in glob.glob(os.path.join(root, '*', 'summary.json')):
        s = json.load(open(f))
        e = s['chosen_eval']
        if s['pair'] not in best or e['success_rate'] > best[s['pair']][1]['success_rate']:
            best[s['pair']] = (os.path.basename(os.path.dirname(f)), e)
    return best


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--old', required=True)
    p.add_argument('--new', required=True, action='append')
    a = p.parse_args()
    old = old_best(a.old)
    print('| Pair | Teacher (train seeds) | Old best (job) | New student | Peak force mean, N (old / new) |')
    print('| --- | ---: | --- | ---: | ---: |')
    for path in a.new:
        s = json.load(open(path))
        for pair, t in s['test'].items():
            te = s['teacher'][pair]
            job, o = old.get(pair, ('-', {'successes': 0, 'count': 0, 'mean_peak_n': float('nan')}))
            print('| %s | %d/%d | %d/%d (`%s`) | **%d/%d** | %.1f / %.1f |' % (
                pair, te['successes'], te['episodes'], o['successes'], o['count'], job, t['successes'],
                t['episodes'], o['mean_peak_n'], t['mean_peak_n']))


if __name__ == '__main__':
    main()
