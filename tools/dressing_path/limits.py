"""Tables of card 487 (the slow-down rule knows the joints' limits): python -m tools.dressing_path.limits FILE.csv ... [--presses] [--new=limits]

Old: the rule as it was (``base``). New: ``needed``; who has no row with it never needed it, and the run is the old one. A stopped run is a miss, not a press.
"""
import csv
import sys

import numpy as np

from tools.compare.run import sign

NEW = 'needed'


def number(x):
    return float(x or 0)


def read(paths, new=NEW):
    """{(task, sizes, skin, method, person): (old row, new row)}, and whether those who never needed it came out the same."""
    W, same, checked = {}, 0, 0
    for path in paths:
        with open(path) as f:
            for r in csv.DictReader(f):
                W.setdefault((r['task'], r['sizes'], r['skin'], r['method'], int(r['person'])), {})[r['version']] = r
    out = {}
    for k, v in W.items():
        if 'base' not in v or v['base']['start']:                       # a sleeve that was not on cannot come off
            continue
        old = v['base']
        assert new in v or not (int(old['past']) or old['error']), 'no new row for %s' % (k,)
        if new in v and not int(old['past']) and not old['error']:
            checked += 1
            same += all(old[x] == v[new][x] for x in ('up', 'peak_n', 'robot_n', 'cloth_n', 'good'))
        out[k] = old, v.get(new, old)
    return out, same, checked


def pressed(r):
    return not r['error'] and number(r['robot_n']) > 10


def at_limit(r):
    return int(r['press_steps']) > 0 and 2 * int(r['press_past']) >= int(r['press_steps'])


def interval(d, people, draws=4000):
    """95 % interval of the mean difference in points; whole people are drawn, with all their runs."""
    who, i = np.unique(people, return_inverse=True)
    s, n = np.bincount(i, d), np.bincount(i)
    pick = np.random.default_rng(487).integers(0, len(who), (draws, len(who)))
    return 100 * np.percentile(s[pick].sum(1) / n[pick].sum(1), [2.5, 97.5])


def line(name, R):
    P = list(R.values())
    n, who = len(P), [k[-1] for k in R]
    text = '%-34s %4d runs |' % (name, n)
    for g in ('good', 'good15'):
        a, b = (np.array([int(p[i][g]) for p in P]) for i in (0, 1))
        lo, hi = interval(b - a, who)
        text += ' %s %d -> %d (%+.1f points, %.1f to %.1f; %d better, %d worse, p = %.2g) |' % ('10 N' if g == 'good' else '15 N', a.sum(), b.sum(), 100 * (b - a).mean(), lo, hi, (b > a).sum(), (b < a).sum(), sign(int((b > a).sum()), int((b < a).sum())))
    a, b = (np.array([pressed(p[i]) for p in P]) for i in (0, 1))
    lim = a & np.array([at_limit(p[0]) for p in P])
    top = [sorted((number(p[i]['robot_n']) for p in P if not p[i]['error']), reverse=True)[:3] for i in (0, 1)]
    cloth = [max(number(p[i]['cloth_n']) for p in P) for i in (0, 1)]
    text += ' robot over 10 N %d -> %d (people %d -> %d, gone %d, new %d; at a joint limit %d -> %d) | largest by robot %s -> %s, by cloth %.0f -> %.0f | changed %d, stopped %d -> %d' % (
        a.sum(), b.sum(), len({w for w, x in zip(who, a) if x}), len({w for w, x in zip(who, b) if x}), (a & ~b).sum(), (b & ~a).sum(), lim.sum(), (lim & b).sum(), *('/'.join('%.0f' % x for x in t) for t in top), *cloth,
        sum(p[0]['peak_n'] != p[1]['peak_n'] or p[0]['up'] != p[1]['up'] for p in P), sum(bool(p[0]['error']) for p in P), sum(bool(p[1]['error']) for p in P))
    print(text)


def short(m):
    return m.replace('tools/compare/policies/', '').replace('.npz', '').replace('|slow=0.03', '')


def main(paths, presses, new):
    R, same, checked = read(paths, new)
    print('who never needed the repair and ran with it all the same: %d of %d identical' % (same, checked))
    for task in sorted({k[0] for k in R}, reverse=True):
        T = {k: v for k, v in R.items() if k[0] == task}
        line(task, T)
        for size in sorted({k[1] for k in T}, reverse=True):
            line('  ' + size, {k: v for k, v in T.items() if k[1] == size})
        names = {k[3]: short(k[3]).replace('_real_sizes', '').replace('_repaired_body', '').replace(', tuned for real sizes', '').replace(', thick bodies', '') for k in T}
        for m in dict.fromkeys(names.values()):
            line('  ' + m, {k: v for k, v in T.items() if names[k[3]] == m})
        for size in sorted({k[1] for k in T}, reverse=True):
            for m in dict.fromkeys(k[3] for k in T if k[1] == size):
                line('    %s, %s' % (size, short(m)), {k: v for k, v in T.items() if k[1] == size and k[3] == m})
    if presses:
        for k, (a, b) in sorted(R.items()):
            if pressed(a) or pressed(b):
                print(*k[:3], short(k[3]), k[4], a['robot'], a['cond'], '| robot %s -> %s, all %s -> %s, good %s -> %s | at a limit %s of %s' % (a['robot_n'], b['robot_n'], a['peak_n'], b['peak_n'], a['good'], b['good'], a['press_past'], a['press_steps']), a['pair'] or '', '|', b['pair'] or '')


if __name__ == '__main__':
    v = next((x[6:] for x in sys.argv if x.startswith('--new=')), NEW)
    main([p for p in sys.argv[1:] if not p.startswith('--')], '--presses' in sys.argv, v)
