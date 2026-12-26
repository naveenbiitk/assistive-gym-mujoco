"""Tables of card #457: the same rows by two counts of the force, for several ways on the same people.

    python -m tools.cotton_gown.larger rows.csv ...
"""
import csv
import sys

import numpy as np

from tools.cotton_gown.results import f, low, pairs_by, share
from tools.cotton_gown.run import fair, good

COUNTS = (('push and hardest part', fair), ('all added up', good))
ROUND = ((0, 31.4), (31.4, 35), (35, 38), (38, 99))


def why(r, most, count):
    """The first thing that went wrong."""
    if r['error']:
        return 'no run: ' + r['error'][:40]
    if count(r, most):
        return 'good'
    if min(f(r, 'held_l'), f(r, 'held_r')) <= 0.12 and r['locked'] != '1':
        return 'a sleeve not up'
    if r['locked'] != '1':
        return 'lock open'
    if low(r) <= 0:
        return 'a sleeve slid down'
    return 'too hard: ' + ((r['push_when'] if f(r, 'n_push') > f(r, 'n_part') else r['part_of']) if count is fair else r['what'])


def main():
    ways = {}
    for p in sys.argv[1:]:
        with open(p) as x:
            for r in csv.DictReader(x):
                ways.setdefault((p.split('/')[-1][:-4], r['kind'], r['way']), {})[int(r['person'])] = r
    for (name, kind, way), R in ways.items():
        v = list(R.values())
        done = [r for r in v if not r['error']]
        print('\n== %s, %s bodies, %d people: %s' % (name, kind, len(v), way or 'as it stands, ideal hands'))
        for title, count in COUNTS:
            print('  %-22s 10 N: %s; 15 N: %s' % (title, share(sum(count(r, 10) for r in v), len(v)), share(sum(count(r, 15) for r in v), len(v))))
            for lo, hi in ROUND:
                w = [r for r in v if lo <= f(r, 'round_cm') < hi]
                if w:
                    print('      arm %2.0f to %2.0f cm: %d of %d at 10 N, %d at 15 N' % (lo, hi, sum(count(r, 10) for r in w), len(w), sum(count(r, 15) for r in w)))
            missed = [(why(r, 10, count), int(r['person'])) for r in v if not count(r, 10)]
            for w in sorted({w for w, _ in missed}):
                print('      %s: %s' % (w, ' '.join(str(n) for x, n in missed if x == w)))
        print('  locked %d; both sleeves above the elbow for ten seconds %d; a tool or an arm itself over 10 N: %s' % (sum(r['locked'] == '1' for r in v), sum(low(r) > 0 and r['locked'] == '1' for r in v), [int(r['person']) for r in v if max(f(r, 'tool_n'), f(r, 'arm_n')) > 10]))
        up = [r for r in done if r['locked'] == '1']
        for k, t in (('n_push', 'push'), ('n_part', 'hardest part'), ('peak', 'all'), ('tool_n', 'tool itself')):
            x = [f(r, k) for r in done]
            if x:
                print('  %-13s median %.1f, 90 %% %.1f, most %.1f N (%d)' % (t, np.median(x), np.percentile(x, 90), max(x), int(max(done, key=lambda r: f(r, k))['person'])))
        if up:
            print('  at rest: hardest part %.1f (most %.1f), all %.1f N (most %.1f); lower sleeve %.2f of the upper arm, its seam %.2f; %.0f s' % (np.median([f(r, 'rest_part') for r in up]), max(f(r, 'rest_part') for r in up), np.median([f(r, 'n_alone') for r in up]), max(f(r, 'n_alone') for r in up),
                  np.median([low(r) for r in up]), np.median([low(r, 'hem') for r in up]), np.median([f(r, 'seconds') - 10 for r in up])))
    k = list(ways)
    for i in range(len(k)):
        for j in range(i + 1, len(k)):
            if k[i][1] == k[j][1] and set(ways[k[i]]) & set(ways[k[j]]):
                for title, count in COUNTS:
                    for most in (10, 15):
                        print('%s, %d N: %s against %s, the same %d people: %d better, %d worse, p = %.2g' % (title, most, k[i][0], k[j][0], *pairs_by(ways[k[i]], ways[k[j]], most, count)))


if __name__ == '__main__':
    main()
