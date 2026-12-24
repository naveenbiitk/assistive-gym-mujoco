"""The test of card #420 against its marks (PLAN.md):  python -m tools.real_holder.results"""
import csv
import os

from tools.measured_fabric.run import sign

HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'results', 'test')
NAMES = {'own wrist': 'wrist.front75', 'card 408, by itself': 'magic', 'servo': 'motor.front75', 'free swivel': 'swivel.front75'}


def main():
    T = {k: {int(r['person']): r for r in csv.DictReader(open(os.path.join(HERE, f + '.csv')))} for k, f in NAMES.items()}
    ok = {k: {p: int(r['good']) for p, r in t.items()} for k, t in T.items()}
    base = ok['card 408, by itself']
    print('| Holder | Good at 10 N | Good at 15 N | Not up | Over 10 N | because of holder or robot | Errors | Median N | Worst N | Better / worse than card 408 | p |\n%s' % ('|---' * 11 + '|'))
    for k, t in T.items():
        q = [r for r in t.values() if not r['error']]
        f = sorted(float(r['peak_n']) for r in q)
        b, w = sum(ok[k][p] > base[p] for p in base if p in t), sum(ok[k][p] < base[p] for p in base if p in t)
        print('| %s | %d of %d | %d | %d | %d | %d | %d | %.1f | %.1f | %d / %d | %.2g |' % (k, sum(ok[k].values()), len(t), sum(int(r['good15']) for r in t.values()), sum(float(r['up']) < 0.6 for r in q), sum(x > 10 for x in f),
              sum(float(r['peak_n']) > 10 and float(r['own_n']) > float(r['cloth_n']) for r in q), len(t) - len(q), f[len(f) // 2], f[-1], b, w, sign(b, w)))
    for key in ('robot', 'cond', 'gender'):
        print('\nGood by %s' % key)
        for k, t in T.items():
            G = {}
            for p, r in t.items():
                G.setdefault(r[key] or '?', []).append(ok[k][p])
            print('  %-20s %s' % (k, ', '.join('%s %d/%d' % (g, sum(x), len(x)) for g, x in sorted(G.items()))))
    own = T['own wrist']
    robots = {}
    for p, r in own.items():
        robots.setdefault(r['robot'], []).append(ok['own wrist'][p])
    over, chair = sum(float(r['peak_n']) > 10 for r in own.values()), sum(float(r['chair_n'] or 0) > 10 for r in own.values())
    n, m = sum(ok['own wrist'].values()), sum(base.values())
    print('\nMarks')
    for text, passed in (('1. good %d of %d, at least 90' % (n, len(own)), n >= 90), ('2. %d against %d, at most 10 fewer' % (n, m), n >= m - 10), ('3. over 10 N on the person: %d, at most 8' % over, over <= 8),
                         ('4. each robot at least 14 of 20: %s' % {k: sum(v) for k, v in robots.items()}, min(sum(v) for v in robots.values()) >= 14), ('5. chair over 10 N: %d, at most 5' % chair, chair <= 5)):
        print('  %s: %s' % (text, 'pass' if passed else 'MISSED'))
    print('\nMisses, own wrist')
    for p, r in sorted(own.items()):
        if not ok['own wrist'][p]:
            print('  %d %-6s %-22s up %s, %s N (cloth %s, holder or robot %s) at step %s, holder off its way by %s mm %s' % (p, r['robot'], r['cond'], r['up'], r['peak_n'], r['cloth_n'], r['own_n'], r['at'], r['miss_mm'], r['error']))


if __name__ == '__main__':
    main()
