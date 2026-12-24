"""The counts of RESULTS.md from the test's rows.

    python -m tools.hoop_off.results [folder]
"""
import csv
import os
import sys

import numpy as np

HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'results', 'test')


def main():
    from tools.measured_fabric.run import sign
    folder = sys.argv[1] if len(sys.argv) > 1 else HERE
    for name in ('real', 'told_5cm_wrong', 'usual'):
        path = os.path.join(folder, name + '.csv')
        if not os.path.exists(path):
            continue
        rows = list(csv.DictReader(open(path)))
        ways = {w: {r['person']: r for r in rows if r['way'] == w} for w in dict.fromkeys(r['way'] for r in rows)}
        print('\n' + name)
        groups = [('all', lambda r: True)] + [(b, lambda r, b=b: r['robot'] == b) for b in ('Baxter', 'Jaco', 'PR2', 'Panda', 'Sawyer')]
        if name == 'real':
            groups[1:1] = [('women', lambda r: r['gender'] == 'female'), ('men', lambda r: r['gender'] == 'male'), ('arm under 31.4 cm', lambda r: float(r['round_cm'] or 0) < 31.4), ('31.4 to 38', lambda r: 31.4 <= float(r['round_cm'] or 0) < 38), ('38 and more', lambda r: float(r['round_cm'] or 0) >= 38)]
        a = next(iter(ways.values()))                                    # the first way of the file; who belongs to a group goes by it
        for g, keep in groups:
            P = [p for p in a if keep(a[p]) and all(p in v for v in ways.values())]
            say = ['%d of %d (15 N %d)' % (sum(v[p]['good'] == '1' for p in P), len(P), sum(v[p]['good15'] == '1' for p in P)) for v in ways.values()]
            if len(ways) > 1:
                x, y = [[v[p]['good'] == '1' for p in P] for v in list(ways.values())[:2]]
                b, w = sum(i > j for i, j in zip(x, y)), sum(i < j for i, j in zip(x, y))
                say.append('first better %d, worse %d, p = %.2g' % (b, w, sign(b, w)))
            print('%-18s %s' % (g, ' | '.join(say)))
        for w, v in ways.items():
            R = list(v.values())
            f = lambda k, Q=R: np.array([float(r[k]) for r in Q if r[k] != ''] or [np.nan])               # noqa: E731
            no, empty = [r for r in R if not r['error']], lambda r: float(r['up']) <= 0                   # noqa: E731
            print(' %s\n   over 10 N %d, over 15 N %d, not up %d, errors %d | highest force: median %.1f, most %.1f | wheelchair over 10 N %d' % (w, sum(f('peak_n', no) > 10), sum(f('peak_n', no) > 15), sum(f('up', no) < 0.6), len(R) - len(no), np.median(f('peak_n', no)), f('peak_n', no).max(), sum(f('chair_n', no) > 10)))
            print('   said empty in %d runs, %d times, %d of them true | tries %s | stuck %d | sleeve not on the upper arm at the end %d' % (sum(r['said_empty'] not in ('', '0') for r in R), f('said_empty').sum(), f('was_empty').sum(), dict(zip(*[x.tolist() for x in np.unique(f('tries', no).astype(int), return_counts=True)])), f('stuck').sum(), sum(map(empty, no))))
            o = [r for r in R if r['out_n']]
            if o:
                print('   hoop out: tried %d, good all the way %d (15 N %d) | on the person median %.1f, most %.1f N, hoop or robot %.1f | sleeve %.2f, %.2f, 10 s later %.2f | in place %d, above the elbow %d' % (
                    len(o), sum(r['let_go'] == '1' for r in o), sum(r['let_go15'] == '1' for r in o), np.median(f('out_n', o)), f('out_n', o).max(), f('out_own_n', o).max(), np.median(f('up', o)), np.median(f('out_up', o)), np.median(f('up_10s', o)), sum(f('up_10s', o) >= 0.6), sum(f('up_10s', o) > 0)))
                for lo, hi in ((0, 35), (35, 50), (50, 99)):
                    s = [r for r in o if lo <= float(r['slope']) < hi]
                    if s:
                        print('      upper arm %d to %d degrees steep: above the elbow %d of %d, middle %.2f' % (lo, hi, sum(f('up_10s', s) > 0), len(s), np.median(f('up_10s', s))))


if __name__ == '__main__':
    main()
