"""Which rule for choosing the starting posture would have picked one that works? The outcome of all 13 is known (card 363).

    python -m tools.dressing_path.choose results/worst_grid_long.csv results/worst_look_long.csv [cond ...]
"""
import csv, sys, collections
import numpy as np
G, F = {}, {}
for r in csv.DictReader(open(sys.argv[1])): G.setdefault((r['cond'], int(r['person'])), {})[int(r['start'])] = (not r['error'] and float(r['up']) >= .6 and float(r['peak_n']) <= 10, float(r['robot_n'] or 0), float(r['up'] or 0))
for r in csv.DictReader(open(sys.argv[2])): F.setdefault((r['cond'], int(r['person'])), {}).setdefault(int(r['start']), {})[r['place']] = {k: float(r[k]) for k in r if k[:4] in ('room', 'behi')}
K = [k for k in G if k in F and (len(sys.argv) < 4 or k[0] in sys.argv[3:])]
P = ['guess'] + ['six%d' % i for i in range(6)]
v = lambda f, c, places=P: np.array([f[p]['room%d' % c] for p in places])
lag = lambda f, c: f['guess']['behind%d' % c]
R = collections.OrderedDict()
for c in (175, 160, 150):
    R['one guess, to %d' % c] = lambda f, c=c: (round(v(f, c)[0], 3), -lag(f, 175))
    R['worst of seven, to %d' % c] = lambda f, c=c: (round(v(f, c).min(), 3), -lag(f, 175))
    R['mean of seven, 0 to 3 cm, to %d' % c] = lambda f, c=c: (v(f, c).clip(0, .03).mean(), v(f, c)[0])
    R['mean of seven, up to 3 cm, to %d' % c] = lambda f, c=c: (v(f, c).clip(None, .03).mean(), v(f, c)[0])
    R['places with room, then worst, to %d' % c] = lambda f, c=c: ((v(f, c) > 0).sum(), v(f, c).min())
    R['no lag over 4 cm, one guess, to %d' % c] = lambda f, c=c: (lag(f, c) < .04, v(f, c)[0])
    R['no lag over 4 cm, worst, to %d' % c] = lambda f, c=c: (lag(f, c) < .04, v(f, c).min())
    R['true place, to %d' % c] = lambda f, c=c: (v(f, c, ['true'])[0],)
print(len(K), 'scenes; any start %.0f %%, some start works %.0f %%' % (100 * np.mean([np.mean([g[0] for g in G[k].values()]) for k in K]), 100 * np.mean([any(g[0] for g in G[k].values()) for k in K])))
base = None
for n, f in R.items():
    pick = {k: max((s for s in F[k] if s in G[k]), key=lambda s: f(F[k][s])) for k in K}; ok = {k: G[k][pick[k]][0] for k in K}
    base = base or ok
    print('%-45s %3d of %d good, %2d better %2d worse, own arm %d' % (n, sum(ok.values()), len(K), sum(ok[k] and not base[k] for k in K), sum(base[k] and not ok[k] for k in K), sum(G[k][pick[k]][1] > 10 for k in K)))
