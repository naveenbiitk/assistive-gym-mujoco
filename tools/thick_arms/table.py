"""The tables and marks of card 411: python -m tools.thick_arms.table results/test_sleeve.csv results/test_blanket.csv"""
import csv
import sys

import numpy as np

from tools.dressing_path.run import sign_test

USUAL, T13, T16 = 'usual', '1.3 times thicker', '1.6 times thicker'


def load(path):
    G = {}
    with open(path) as f:
        for r in csv.DictReader(f):
            g = G.setdefault((r['group'], r['way']), {})
            assert r['person'] not in g, 'twice: ' + str(r)
            g[r['person']] = r
    return G


def share(g):
    n = sum(int(r['good']) for r in g.values())
    return 100 * n / len(g), n, len(g)


def pair(a, b):
    """b against a on the same people: points, better, worse, p."""
    P = [p for p in a if p in b]
    w, l = sum(int(b[p]['good']) > int(a[p]['good']) for p in P), sum(int(b[p]['good']) < int(a[p]['good']) for p in P)
    return 100 * (w - l) / len(P), w, l, sign_test(w, l)


def table(G):
    print('| Group | Way | Good | Over 10 N | Middle / largest force, N | Own arm over 10 N | Not finished | Stopped |\n|---|---|---:|---:|---:|---:|---:|---:|')
    for (g, w), v in G.items():
        x = [r for r in v.values() if r['peak_n'] not in ('', None)]
        F = np.array([float(r['peak_n']) for r in x])
        least = 0.6 if x[0]['task'] == 'sleeve' else 0.9
        print('| %s | %s | %.0f %% (%d of %d) | %d | %.1f / %.0f | %d | %d | %d |' % (g, w, *share(v), (F > 10).sum(), np.median(F), F.max(), sum(float(r['robot_n'] or 0) > 10 for r in x), sum(float(r['share'] or 0) < least for r in x), sum(bool(r['error']) for r in v.values())))


def split(G, key):
    for (g, w), v in G.items():
        K = {}
        for r in v.values():
            K.setdefault(r[key] or '?', []).append(int(r['good']))
        print('  %-18s %-10s %s' % (g, w, ', '.join('%s %d of %d' % (k, sum(x), len(x)) for k, x in sorted(K.items()))))


def main():
    S, B = (load(p) for p in sys.argv[1:3])
    for G in (S, B):
        table(G)
        print()
        for k in ('gender', 'robot' if G is S else 'pose'):
            split(G, k)
        print()
    say = lambda x: 'met' if x else 'MISSED'                                                             # noqa: E731
    for n, g, least, gain, top in ((1, T16, 60, 40, 0.001), (2, T13, 70, 15, 0.01)):
        d, w, l, p = pair(S[g, 'before'], S[g, 'after'])
        print('mark %d: %.0f %% (%d of %d), %+.0f points, %d better, %d worse, p = %.2g: %s' % (n, *share(S[g, 'after']), d, w, l, p, say(share(S[g, 'after'])[0] >= least and d >= gain and p < top)))
    print('mark 3: %.0f %%: %s' % (share(S[USUAL, 'after'])[0], say(share(S[USUAL, 'after'])[0] >= 80)))
    print('mark 4: %.0f and %.0f %%: %s' % (share(S[T13, 'ideal'])[0], share(S[T16, 'ideal'])[0], say(min(share(S[g, 'ideal'])[0] for g in (T13, T16)) >= 85)))
    d, w, l, p = pair(B[T16, '0.32'], B[T16, '0.20'])
    print('mark 5: %.0f %% (%d of %d), %+.0f points, %d better, %d worse, p = %.2g: %s' % (*share(B[T16, '0.20']), d, w, l, p, say(share(B[T16, '0.20'])[0] >= 65 and d >= 40 and p < 0.001)))
    a, b, (c, *more) = share(B[T13, '0.20'])[0], share(B[USUAL, '0.20'])[0], pair(B[USUAL, '0.32'], B[USUAL, '0.20'])
    print('mark 6: %.0f and %.0f %%, usual people %+.0f points (%d better, %d worse, p = %.2g): %s' % (a, b, c, *more, say(min(a, b) >= 85 and c >= -3)))
    print('       1.3 times: %+.0f points, %d better, %d worse, p = %.2g' % pair(B[T13, '0.32'], B[T13, '0.20']))
    print('mark 7: %.0f %%: %s; with the lighter one %.0f %%' % (share(B[T16, 'ideal 0.32'])[0], say(share(B[T16, 'ideal 0.32'])[0] <= 35), share(B[T16, 'ideal 0.20'])[0]))


if __name__ == '__main__':
    main()
