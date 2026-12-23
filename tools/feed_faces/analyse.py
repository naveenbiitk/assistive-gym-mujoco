"""Tables and pass marks from the csv files: ``python -m tools.feed_faces.analyse tools/feed_faces/results/test``"""
import csv
import glob
import json
import os
import sys

import numpy as np
from scipy.stats import beta, binomtest

from tools.feed_faces.run import WAYS


def load(folder):
    out = {}
    for name in sorted(glob.glob(os.path.join(folder, '*.csv'))):
        way = os.path.basename(name).rsplit('-', 2)[0]
        for r in csv.DictReader(open(name)):
            out.setdefault(way, {})[int(r['seed'])] = r
    return out


def num(rows, k):
    return np.array([float(r[k]) if r.get(k) not in (None, '') else np.nan for r in rows])


def share(k, n):
    lo, hi = (0 if k == 0 else beta.ppf(0.025, k, n - k + 1)), (1 if k == n else beta.ppf(0.975, k + 1, n - k))
    return '%.0f %% (%d of %d; %.0f to %.0f %%)' % (100 * k / n, k, n, 100 * lo, 100 * hi)


def paired(a, b):
    """Good with a and not with b, the other way round, and the exact paired test."""
    both = sorted(set(a) & set(b))
    x = sum(a[s]['good'] == '1' and b[s]['good'] != '1' for s in both)
    y = sum(a[s]['good'] != '1' and b[s]['good'] == '1' for s in both)
    ga, gb = sum(a[s]['good'] == '1' for s in both), sum(b[s]['good'] == '1' for s in both)
    return dict(n=len(both), a=ga, b=gb, only_a=x, only_b=y, points=100 * (ga - gb) / len(both), p=binomtest(min(x, y), x + y).pvalue if x + y else 1.0)


def main(folder):
    d = load(folder)
    ways = [w for w in WAYS if w in d]
    print('| Way | Fed well | 6 of 8 pieces in the mouth | Spoon out again | Never above 10 N | Not too deep | By the gym\'s rule | Food in the mouth |\n|---|---|---|---|---|---|---|---|')
    for w in ways:
        r = [x for x in d[w].values()]
        n = len(r)
        ok = [x for x in r if x.get('eaten') not in (None, '')]
        count = lambda f: sum(f(x) for x in ok)
        pct = lambda k: '%d of %d (%.0f %%)' % (k, n, 100 * k / n)
        print('| %s | %s | %s | %s | %s | %s | %s | %.0f %% |' % (w, share(count(lambda x: x['good'] == '1'), n), pct(count(lambda x: int(x['eaten']) >= 6)), pct(count(lambda x: float(x['out_mm']) >= 10)), pct(count(lambda x: float(x['force']) <= 10)),
              pct(count(lambda x: float(x['deep_mm']) <= 55)), pct(count(lambda x: int(x['gym_rule']) >= 6)), 100 * sum(int(x['eaten']) for x in ok) / (8 * n)))
        if len(ok) < n:
            print('| | %d with an error, counted as not fed | | | | | | |' % (n - len(ok)))
    kinds = ['usual', 'opens little', 'opens late', 'closes early', 'weak lips']
    print('\nFed well, by how the person eats and by what makes it hard:\n\n| Way | %s |\n|---|%s' % (' | '.join(kinds), '---|' * len(kinds)))
    for w in ways:
        print('| %s | %s |' % (w, ' | '.join('%d of %d' % (sum(x['good'] == '1' for x in v), len(v)) for v in ([x for x in d[w].values() if x.get('kind') == k] for k in kinds))))
    impairments = ['none', 'weakness', 'limits', 'tremor']
    print('\n| Way | %s |\n|---|%s' % (' | '.join(impairments), '---|' * 4))
    for w in ways:
        print('| %s | %s |' % (w, ' | '.join('%d of %d' % (sum(x['good'] == '1' for x in v), len(v)) for v in ([x for x in d[w].values() if x.get('impairment') == k] for k in impairments))))
    print('\nForce on the person (N): middle / 90 %% / most; most by plain sum; seconds from start to end (middle)\n')
    for w in ways:
        r = [x for x in d[w].values() if x.get('force')]
        f, p = num(r, 'force'), num(r, 'plain')
        print('* %s: %.1f / %.1f / %.1f; %.1f; %.1f s' % (w, *np.percentile(f, [50, 90, 100]), p.max(), np.median(num(r, 'seconds'))))
    if 'sight' in d:
        r = list(d['sight'].values())
        e = [x for x in r if x.get('sees_mm') not in (None, '', 'nan')]
        print('\nThe mouth it found: off by %.1f mm in the middle, %.1f mm for 90 %% of people; the jaw by %.1f degrees; not sure of the face %d; ' % (
            np.median(num(e, 'sees_mm')), np.percentile(num(e, 'sees_mm'), 90), np.median(num(e, 'jaw_deg')), sum(x.get('unsure') == '1' for x in r)))
        never = sum("'in'" not in x.get('log', '') for x in r)
        print('never went in: %d' % never)
    print('\nPairs on the same people:\n')
    for a, b in (('told', 'sight'), ('told', 'hand'), ('told', 'script-pr31'), ('sight', 'script-pr31'), ('told', 'stiff-holder'), ('told', 'gym-spoon'), ('told', 'off5'), ('told', 'off10'), ('told', 'off20'),
                 ('told', 'told-hard-bite'), ('told', 'told-stiff-lips'), ('sight', 'sight-hard-bite'), ('sight', 'sight-stiff-lips')):
        if a in d and b in d:
            t = paired(d[a], d[b])
            print('* %s %d, %s %d of %d: %+.0f points, only %s %d, only %s %d, p = %.2g' % (a, t['a'], b, t['b'], t['n'], t['points'], a, t['only_a'], b, t['only_b'], t['p']))
    low = [float(x['lowest_mm']) for w in ways for x in d[w].values() if x.get('lowest_mm')]
    print('\nLowest piece that counts as in the mouth, mm above the lips: %.0f' % min(low) if low else '')
    misses = {}
    for w in ('told', 'sight'):
        for x in d.get(w, {}).values():
            if x['good'] != '1':
                why = 'error' if x.get('eaten') in (None, '') else 'above 10 N' if float(x['force']) > 10 else 'too deep' if float(x['deep_mm']) > 55 else 'not sure of the face, did not move' if x.get('unsure') == '1' else 'never went in' if "'in'" not in x['log'] else 'spoon stayed in' if float(x['out_mm']) < 10 else 'food lost' if int(x['lost']) > int(x['on_spoon']) else 'food came back out on the spoon'
                misses.setdefault(w, {}).setdefault(why, []).append(int(x['seed']))
    print('\nMisses: %s' % json.dumps(misses))


if __name__ == '__main__':
    main(sys.argv[1])
