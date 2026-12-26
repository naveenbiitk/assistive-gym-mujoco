"""The tables of RESULTS.md and the marks of PLAN.md, from the rows of the one test (card 390).

    python -m tools.classic.table
"""
import csv
import os
import statistics

from tools.classic.run import METHODS, TASKS
from tools.compare.run import sign

HERE = os.path.join(os.path.dirname(__file__), 'results')


def rows(task):
    with open(os.path.join(HERE, 'test_%s.csv' % task.replace(' ', '_'))) as f:
        return [r for r in csv.DictReader(f) if (r['counts'] or '1') == '1']


def pairs(R, a, b):
    G = {(r['method'], r['person']): int(r['good']) for r in R}
    P = [p for m, p in G if m == a and (b, p) in G]
    better, worse = sum(G[a, p] > G[b, p] for p in P), sum(G[a, p] < G[b, p] for p in P)
    return 100 * (better - worse) / len(P), better, worse, sign(better, worse)


def main():
    T = {t: rows(t) for t in TASKS if os.path.exists(os.path.join(HERE, 'test_%s.csv' % t.replace(' ', '_')))}
    share = lambda v, f: '%.0f %% (%d of %d)' % (100 * sum(map(f, v)) / len(v), sum(map(f, v)), len(v))      # noqa: E731
    force = lambda r: float(r['peak_n'] or 0)                                                            # noqa: E731
    for name, cell in (('good', lambda v: share(v, lambda r: int(r['good']))), ('over 10 N', lambda v: share(v, lambda r: force(r) > 10)),
                       ('median of the largest force, N', lambda v: '%.1f' % statistics.median(map(force, v))),
                       ('cloth in place, whatever the force', lambda v: share(v, lambda r: int(r['done']))),
                       ('robot itself presses with more than 10 N', lambda v: str(sum(float(r['robot_n'] or 0) > 10 for r in v))),
                       ('stopped or error', lambda v: str(sum(bool(r['error']) for r in v))),
                       ('good with 20 N (blanket)', lambda v: share(v, lambda r: int(r['good20'] or 0)))):
        print('\n%s\n| | %s |' % (name, ' | '.join(T)))
        for m in METHODS:
            print('| %s | %s |' % (m, ' | '.join(cell([r for r in T[t] if r['method'] == m]) if 'blanket' not in name or t == 'blanket' else '' for t in T)))
    print('\npairs: points, better, worse, p')
    for a, b in (('script', 'follows'), ('follows', 'fixed'), ('gives way', 'follows'), ('ideal', 'script')):
        print('%s against %s: %s' % (a, b, '; '.join('%s %+.0f (%d, %d, p %.2g)' % (t, *pairs(T[t], a, b)) for t in T)))
    for t in T:
        kinds = sorted({k for r in T[t] for k in r['scene'].split(', ')})
        print('\n%s\n| | %s |' % (t, ' | '.join(kinds)))
        for m in METHODS[1:]:
            v = [r for r in T[t] if r['method'] == m]
            print('| %s | %s |' % (m, ' | '.join('%d of %d' % (sum(int(r['good']) for r in v if k in r['scene'].split(', ')), sum(k in r['scene'].split(', ') for r in v)) for k in kinds)))


if __name__ == '__main__':
    main()
