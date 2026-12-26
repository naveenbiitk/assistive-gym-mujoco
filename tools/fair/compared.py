"""The simple controller after the long search beside our scripts and the learned methods, on used people whom no search has met (card 433).

    python -m tools.fair.compared                                       # tools/fair/results/compared_*.csv
    python -m tools.fair.compared --ours "speed=0.2137" tools/fair/results/repaired_sleeve_on.csv                 # which simple controller stands against the others
    python -m tools.fair.compared A.csv+B.csv                           # two files with the same people, one table

One person counts once (the towel's three places are added up), intervals and exact p as in the final analysis (tools/compare/analysis.py), not corrected for their number: practice, not the test.
"""
import argparse
import csv
import glob
from pathlib import Path

from tools.compare.analysis import pair, persons

HERE = Path(__file__).parent / 'results'


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('files', nargs='*', default=sorted(glob.glob(str(HERE / 'compared_*.csv'))))
    a.add_argument('--ours', default='', help='part of the name of the simple controller the others are held against')
    a = a.parse_args()
    print('| Task, body | Method | People | Good, 10 N | 15 N | Simple controller ahead, 10 N (95 %) | better, worse, p | ahead, 15 N (95 %) |\n|---|---|---:|---:|---:|---:|---|---:|')
    for f in a.files:
        R = [r for x in f.split('+') for r in csv.DictReader(open(x)) if not r['start']]
        ours = min((m for m in dict.fromkeys(r['method'] for r in R) if m.startswith('follows') and a.ours in m), key=lambda m: '=' in m)      # the numbers of the repository, if they were run under their plain name
        g10, g15 = persons(R, 'good'), persons(R, 'good15')
        only = {r['cond'] for r in R}                                   # the towel on one part of the body alone
        what = R[0]['task'] + (', only the ' + only.pop() if R[0]['task'] == 'towel' and len(only) == 1 else '')
        for m in sorted(g10, key=lambda m: -sum(v[0] for v in g10[m].values())):
            n = sum(v[1] for v in g10[m].values())
            share = lambda G: '%.0f %% (%d of %d)' % (100 * sum(v[0] for v in G[m].values()) / n, sum(v[0] for v in G[m].values()), n)      # noqa: E731
            d, e = (pair(G, ours, m) if m != ours else None for G in (g10, g15))
            print('| %s, %s | `%s` | %d | %s | %s | %s | %s | %s |' % (what, R[0]['sizes'] or 'usual', m, len(g10[m]), share(g10), share(g15), *(('', '', '') if m == ours else (
                '%+.0f (%+.0f to %+.0f)' % (d['points'], d['low'], d['high']), '%d, %d, p = %.2g' % (d['better'], d['worse'], d['p']), '%+.0f (%+.0f to %+.0f)' % (e['points'], e['low'], e['high'])))))


if __name__ == '__main__':
    main()
