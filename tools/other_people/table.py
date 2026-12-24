"""Tables of card 396: python -m tools.other_people.table rows.csv ... [--by robot|scene|gender|start]

``costs`` compares with the usual people, the same persons in the same scenes. Sleeve off counts a person only if the sleeve was on at the start in both groups.
"""
import argparse
import csv
from collections import Counter

import numpy as np

from tools.compare.run import sign
from tools.other_people.run import GROUPS

HOLDS, COSTS = 80, 10                                                   # the plan's marks: at least so many % good, and at most so many points fewer than the usual people


def pairs(R, task, group):
    """{person and scene: (row, the same with the usual person)}, only starts that count."""
    key = lambda r: (r['person'], r['scene'] if task == 'towel' else '')                                 # noqa: E731
    U = {key(r): r for r in R if r['task'] == task and r['group'] == 'usual'}
    return {key(r): (r, U[key(r)]) for r in R if r['task'] == task and r['group'] == group and key(r) in U and 'was not on' not in (r['start'], U[key(r)]['start'])}


def line(R, task, group):
    P = pairs(R, task, group)
    n, g, u = len(P), sum(int(r['good']) for r, _ in P.values()), sum(int(x['good']) for _, x in P.values())
    b, w = (sum(int(r['good']) > int(x['good']) for r, x in P.values()), sum(int(r['good']) < int(x['good']) for r, x in P.values()))
    F = [float(r['peak_n']) for r, _ in P.values() if r['peak_n']]
    own = [int(r['good_own_limit']) for r, _ in P.values() if r['good_own_limit'] != '']
    return dict(task=task, group=group, n=n, good=g, usual=u, better=b, worse=w, p=sign(b, w), rate=100 * g / max(n, 1), costs=100 * (u - g) / max(n, 1), over=sum(f > 10 for f in F), median=float(np.median(F or [np.nan])), most=max(F, default=np.nan), own=sum(own) if own else None,
                why=Counter(r['why'] for r, _ in P.values() if not int(r['good'])), all=sum(r['task'] == task and r['group'] == group for r in R))


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('rows', nargs='+')
    a.add_argument('--by')
    a = a.parse_args()
    R = [r for p in a.rows for r in csv.DictReader(open(p))]
    L = [line(R, t, g) for t in GROUPS for g in GROUPS[t] if any(r['task'] == t and r['group'] == g for r in R)]
    print('| Task | People | Good | Usual people, same scenes | Costs, points | Better / worse | p | Over 10 N | Middle / largest force, N | Why not |\n|---|---|---:|---:|---:|---:|---:|---:|---:|---|')
    for x in L:
        print('| %s | %s | %.0f %% (%d of %d) | %.0f %% (%d) | %s | %s | %s | %.0f %% (%d) | %.1f / %.0f | %s |' % (
            x['task'], x['group'], x['rate'], x['good'], x['n'], 100 * x['usual'] / max(x['n'], 1), x['usual'], *(('', '', '') if x['group'] == 'usual' else ('%.0f' % x['costs'], '%d / %d' % (x['better'], x['worse']), '%.2g' % x['p'])), 100 * x['over'] / max(x['n'], 1), x['over'], x['median'], x['most'],
            ', '.join('%d %s' % (n, k) for k, n in x['why'].most_common()) + ('; good with the task\'s own limit: %d' % x['own'] if x['own'] is not None else '') + ('; sleeve not on at the start: %d' % (x['all'] - x['n']) if x['all'] != x['n'] else '')))
    E = Counter((r['task'], r['group'], r['error'][:70]) for r in R if r['error'])
    print('\nerrors: ' + ('; '.join('%d x %s, %s: %s' % (n, *k) for k, n in ((k, n) for k, n in E.items())) or 'none'))
    others = [x for x in L if x['group'] != 'usual']
    print('\nholds (at least %d %% good, costs at most %d points): %d of %d' % (HOLDS, COSTS, sum(x['rate'] >= HOLDS and x['costs'] <= COSTS for x in others), len(others)))
    print('lose most: ' + '; '.join('%s, %s: %.0f points' % (x['task'], x['group'], x['costs']) for x in sorted(others, key=lambda x: -x['costs'])[:6]))
    if a.by:
        for x in L:
            G = {}
            for r, u in pairs(R, x['task'], x['group']).values():
                G.setdefault(r[a.by], []).append((int(r['good']), int(u['good'])))
            print('%s, %s: %s' % (x['task'], x['group'], ', '.join('%s %d of %d (usual %d)' % (k, sum(g for g, _ in v), len(v), sum(u for _, u in v)) for k, v in sorted(G.items()))))


if __name__ == '__main__':
    main()
