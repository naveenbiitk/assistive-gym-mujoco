"""The tables of card 423: every method on the usual body and on real sizes, at 10 and 15 N, and whether their order changes.

    python -m tools.real_sizes.table rows.csv ... [--pairs] [--sizes-of-people] [--markdown] [--without 553405,553416]

``--without`` leaves people out (those who fell out of the bed, card 424); ``--sizes-of-people`` splits real sizes by the person's place among US adults.

Rows come from tools/compare/run.py. A run that stopped or whose sleeve was not on at the start is a miss, for every method alike. p of a difference: sign test on the same people (towel:
the three places of a person count together, by changing signs). ``change``: how much the lead of one method over another grows or shrinks from the usual body to real sizes, on the same people.
"""
import csv
import sys

import numpy as np

ORDER = ('nothing', 'fixed', 'follows', 'gives way', 'follows, tuned for real sizes', 'script', 'script, searched', 'script, camera', 'script, thick bodies', 'foresee=joints|least=0.02', 'posture=plan', 'ideal')


NAMES = {'follows': 'Simple path', 'follows, tuned for real sizes': 'Simple path, tuned on real sizes', 'script': 'Script', 'script, searched': 'Script, searched numbers', 'script, camera': 'Script, by camera',
         'script, thick bodies': 'Script, repaired for thick bodies', 'foresee=joints|least=0.02': 'Script + stops before its arm presses', 'posture=plan': "Script + plans the arm's posture"}
TITLES = {'sleeve on': "Sleeve on, in the robot's hand", 'sleeve off': 'Sleeve off', 'bib': 'Bib', 'blanket': 'Blanket, 0.32 kg/m²', 'blanket | density=0.2': 'Blanket, 0.20 kg/m²', 'towel': 'Towel, three places'}


def load(paths):
    R = {}
    for path in paths:
        with open(path) as f:
            for r in csv.DictReader(f):
                k = (r['task'] + (' | ' + r['more'] if r['more'] else ''), r['sizes'], r['method'], int(r['person']), r['cond'] if r['task'] == 'towel' else '')
                assert k not in R, k
                R[k] = r
    return R


def ok(r, most=10):
    return 0 if r['start'] or r['error'] else int(r['good' if most == 10 else 'good15'])


def by_person(R, task, sizes, method, most=10):
    out = {}
    for (t, s, m, p, c), r in R.items():
        if (t, s, m) == (task, sizes, method):
            out.setdefault(p, {})[c] = ok(r, most)
    return out


def flips(z, n=20000):
    """Two-sided p: would the sum be this far from 0 if every person's difference had a random sign?"""
    z = np.array([x for x in z if x])
    if not len(z):
        return 1.0
    if len(z) <= 16:
        S = np.array(np.meshgrid(*[[-1, 1]] * len(z), indexing='ij')).reshape(len(z), -1)
        return float((np.abs(z @ S) >= abs(z.sum()) - 1e-9).mean())
    S = np.random.default_rng(423).choice([-1, 1], (n, len(z)))
    return float((1 + (np.abs(S @ z) >= abs(z.sum()) - 1e-9).sum()) / (1 + n))


def wilson(k, n, z=1.96):
    if not n:
        return 0.0, 0.0
    p, d = k / n, 1 + z * z / n
    m, w = (p + z * z / 2 / n) / d, z * np.sqrt(p * (1 - p) / n + z * z / 4 / n / n) / d
    return 100 * (m - w), 100 * (m + w)


def lead(R, task, a, b, most=10, sizes=('usual', 'real')):
    """How far ``a`` is ahead of ``b`` on each body (points), how many are better and worse, p; and the change of the lead."""
    out, Z = {}, {}
    for s in sizes:
        A, B = by_person(R, task, s, a, most), by_person(R, task, s, b, most)
        P = [p for p in A if p in B]
        n = sum(len(A[p]) for p in P)
        if not n:
            return None
        Z[s] = {p: sum(A[p][c] - B[p][c] for c in A[p]) for p in P}
        out[s] = dict(points=100 * sum(Z[s].values()) / n, better=sum(A[p][c] > B[p][c] for p in P for c in A[p]), worse=sum(A[p][c] < B[p][c] for p in P for c in A[p]), p=flips(Z[s].values()), n=n)
    if len(sizes) == 2:
        both = [p for p in Z['real'] if p in Z['usual']]
        z = [Z['real'][p] - Z['usual'][p] for p in both]
        out['change'] = dict(points=out['real']['points'] - out['usual']['points'], p=flips(z))
    return out


def why(R, task, sizes, method):
    n = {}
    for (t, s, m, p, c), r in R.items():
        if (t, s, m) != (task, sizes, method) or ok(r):
            continue
        f = lambda k: float(r[k] or 0)                                                                   # noqa: E731
        w = 'sleeve not on at the start' if r['start'] else 'stopped' if r['error'] else None
        if not w:
            place = f('up') >= 0.6 if t.startswith('sleeve on') else f('up') == 0 if t.startswith('sleeve off') else f('up') >= 0.9
            w = 'robot presses' if f('robot_n') > (10 if t.startswith('sleeve') else 1) else 'cloth over 10 N' if f('cloth_n') > 10 or f('peak_n') > 10 else 'cloth not in place' if not place else 'face, neck or furniture'
        n[w] = n.get(w, 0) + 1
    return ', '.join('%s %d' % x for x in sorted(n.items(), key=lambda x: -x[1]))


def by_size(R, task, method, cuts=((0, 34), (34, 67), (67, 101))):
    out = []
    for a, b in cuts:
        v = [r for k, r in R.items() if k[:3] == (task, 'real', method) and r['percentile'] and a <= float(r['percentile']) < b]
        out.append('%d of %d' % (sum(ok(r) for r in v), len(v)))
    return 'slim, middle, heavy third: ' + ', '.join(out)


def markdown(R):
    """One table with both bodies side by side. A method that comes later gets its row here as soon as its rows are among the files."""
    print('| Task | Method | Usual body, 10 N | Real sizes, 10 N | Change | Usual body, 15 N | Real sizes, 15 N |\n|---|---|---:|---:|---:|---:|---:|')
    for task in [t for t in TITLES if any(k[0] == t for k in R)]:
        for m in methods(R, task):
            c = {}
            for s in ('usual', 'real'):
                v = [r for k, r in R.items() if k[:3] == (task, s, m)]
                for most in (10, 15):
                    c[s, most] = 100 * sum(ok(r, most) for r in v) / len(v) if v else None
            show = lambda x: '' if x is None else '%.0f %%' % x                                          # noqa: E731
            change = '' if c['usual', 10] is None or c['real', 10] is None else '%+.0f' % (c['real', 10] - c['usual', 10])
            print('| %s | %s | %s | %s | %s | %s | %s |' % (TITLES[task], NAMES.get(m, m) if m != 'ideal' else '*ideal hands, no method*', show(c['usual', 10]), show(c['real', 10]), change, show(c['usual', 15]), show(c['real', 15])))


def methods(R, task):
    M = dict.fromkeys(k[2] for k in R if k[0] == task)
    return sorted(M, key=lambda m: (ORDER.index(m) if m in ORDER else 99, m))


def main():
    left_out = {int(p) for p in sys.argv[sys.argv.index('--without') + 1].split(',')} if '--without' in sys.argv else set()
    R = {k: r for k, r in load([p for p in sys.argv[1:] if p.endswith('.csv')]).items() if k[3] not in left_out}
    if '--markdown' in sys.argv:
        return markdown(R)
    for task in dict.fromkeys(k[0] for k in R):
        print('\n### ' + task)
        for m in methods(R, task):
            t = []
            for s in ('usual', 'real'):
                v = [r for k, r in R.items() if k[:3] == (task, s, m)]
                if not v:
                    t.append('%-44s' % '-')
                    continue
                a, b = sum(ok(r) for r in v), sum(ok(r, 15) for r in v)
                t.append('%s %3.0f %% (%d of %d) [%.0f-%.0f], 15 N %3.0f %% (%d)' % (s, 100 * a / len(v), a, len(v), *wilson(a, len(v)), 100 * b / len(v), b))
            print('%-32s %-46s | %s' % (m, *t))
        for m in methods(R, task):
            print('   misses, real, %s: %s' % (m, why(R, task, 'real', m)))
            if '--sizes-of-people' in sys.argv:
                print('      ' + by_size(R, task, m))
        if '--pairs' in sys.argv:
            M = methods(R, task)
            for i, b in enumerate(M):
                for a in M[i + 1:]:
                    for most in (10, 15):
                        x = lead(R, task, a, b, most)
                        if x:
                            print('   %-28s over %-28s %d N: usual %+4.0f (%d/%d, p %.2g), real %+4.0f (%d/%d, p %.2g), change %+4.0f (p %.2g)' % (a, b, most, *(x['usual'][k] for k in ('points', 'better', 'worse', 'p')), *(x['real'][k] for k in ('points', 'better', 'worse', 'p')), x['change']['points'], x['change']['p']))


if __name__ == '__main__':
    main()
