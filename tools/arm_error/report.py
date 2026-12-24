"""Tables, the size at which a third of the error-free successes is lost, and the figure.

    python -m tools.arm_error.report dev.csv [--figure out.png | --bars]"""
import argparse
import csv
from collections import defaultdict

import numpy as np

from tools.dressing_path.run import sign_test

UNIT = {'offset': 'cm', 'shake': 'cm', 'delay': 's', 'none': ''}
WHO = ('script', 'policy')
MEASURES = {'dressed': lambda r: int(r['success']),
            'within limit': lambda r: int(int(r['success']) and float(r['peak_n']) <= float(r['limit_n']))}


def load(path):
    """{(elbow, who, kind, size, fix): {(robot, seed): row}}"""
    cells = defaultdict(dict)
    with open(path) as f:
        for r in csv.DictReader(f):
            cells[r['elbow'], r['who'], r['kind'], float(r['size']), r['fix'].strip('0') and r['fix']][r['robot'], r['seed']] = r
    return cells


def count(cell, m):
    return sum(MEASURES[m](r) for r in cell.values())


def curve(cells, elbows, who, kind, m):
    """Sizes and, person by size, whether it worked; the first column is the error-free run."""
    sizes = [0.0] + sorted({k[3] for k in cells if k[:3] == (elbows[0], who, kind) and not k[4]})
    f = MEASURES[m]
    return sizes, np.array([[f(cells[e, who, kind if s else 'none', s, ''][k]) for s in sizes]
                            for e in elbows for k in cells[e, who, 'none', 0.0, '']])


def third(sizes, n):
    """First size, on straight lines between the points, where successes fall to 2/3 of the error-free ones."""
    goal = 2 * n[0] / 3
    for a, b, x, y in zip(sizes, sizes[1:], n, n[1:]):
        if y <= goal:
            return a + (b - a) * (x - goal) / (x - y)
    return None


def pairs(a, b, m):
    d = [MEASURES[m](a[k]) - MEASURES[m](b[k]) for k in a if k in b]
    return d.count(1), d.count(-1), sign_test(d.count(1), d.count(-1))


def summarize(path):
    cells = load(path)
    elbows = [e for e in ('usual', 'bent', 'moving') if any(k[0] == e for k in cells)]
    print('| Elbow | Told | Who | Dressed | Within limit | Median peak N |\n|---|---|---|---:|---:|---:|')
    for (e, w, k, s, f), c in sorted(cells.items(), key=lambda x: (elbows.index(x[0][0]), x[0][2] != 'none', x[0][2], x[0][3], x[0][1], x[0][4])):
        peaks = [float(r['peak_n']) for r in c.values() if r['peak_n']]
        print('| %s | %s | %s | %d/%d | %d | %.1f |' % (
            e, ('exact' if k == 'none' else '%s %g %s' % (k, s, UNIT[k])) + (', margin ' + f if f else ''), w, count(c, 'dressed'),
            len(c), count(c, 'within limit'), np.median(peaks) if peaks else float('nan')))
    print('\n| Error | Elbow | Who | A third fewer dressed at | A third fewer within limit at |\n|---|---|---|---:|---:|')
    rng = np.random.default_rng(0)
    for kind in ('offset', 'shake', 'delay'):
        for e in [(x,) for x in elbows] + [('usual', 'bent')]:
            for w in WHO:
                if len(curve(cells, e, w, kind, 'dressed')[0]) < 3:
                    continue
                at = []
                for m in MEASURES:
                    sizes, ok = curve(cells, e, w, kind, m)
                    say = lambda x: 'over %g' % sizes[-1] if x is None or x > sizes[-1] else '%.1f' % x                # noqa: E731
                    draws = [third(sizes, ok[rng.integers(0, len(ok), len(ok))].sum(axis=0)) or 1e9 for _ in range(2000)]
                    at.append('%s %s (%s to %s)' % (say(third(sizes, ok.sum(axis=0))), UNIT[kind], *map(say, np.percentile(draws, (5, 95)))))
                print('| %s | %s | %s | %s |' % (kind, ' and '.join(e), w, ' | '.join(at)))
    rows = [r for c in cells.values() for r in c.values()]
    print('\nerrors: %d of %d; people %d; bodies %d' % (sum(bool(r['error']) for r in rows), len(rows),
                                                       len({r['seed'] for r in rows}), len({(r['elbow'], r['body']) for r in rows})))


def bars(path):
    """PLAN.md's bars on the test, usual and bent together; the second p is from the totals of the seeds."""
    cells = load(path)

    def get(who, kind, fix=''):
        size = 0.0 if kind == 'none' else 2.0
        return {(e, *k): r for e in ('usual', 'bent') for k, r in cells[e, who, kind, size, fix].items()}

    def compare(a, b, m):
        better, worse, p = pairs(a, b, m)
        seeds = defaultdict(int)
        for k in a:
            seeds[k[2]] += MEASURES[m](a[k]) - MEASURES[m](b[k])
        up, down = sum(v > 0 for v in seeds.values()), sum(v < 0 for v in seeds.values())
        print('  %s: %d against %d of %d, better %d, worse %d, p = %.2g; seeds better %d, worse %d, p = %.2g' % (
            m, count(a, m), count(b, m), len(a), better, worse, p, up, down, sign_test(up, down)))
        return p < 0.01, count(a, m) - count(b, m)

    exact, shift, fixed = ({w: get(w, k, f) for w in WHO} for k, f in (('none', ''), ('offset', ''), ('offset', '2,2,0')))
    print('policy, shift against exact')
    r = [compare(shift['policy'], exact['policy'], m) for m in MEASURES]
    print('bar 1:', 'pass' if all(sure and d < 0 for sure, d in r) else 'missed')
    print('script, shift against exact')
    r = [compare(shift['script'], exact['script'], m) for m in MEASURES]
    print('bar 2:', 'pass' if r[0][1] >= -15 else 'missed')
    for bar, w in ((3, 'script'), (4, 'policy')):
        print(w + ', shift with margin against shift without')
        r = [compare(fixed[w], shift[w], m) for m in MEASURES]
        lost = count(exact[w], 'within limit') - count(shift[w], 'within limit')
        print('bar %d: %s; the shift cost %d within the limit, the margin gives %+d' % (
            bar, 'pass' if r[1][0] and r[1][1] > 0 and 2 * r[1][1] >= lost else 'missed', lost, r[1][1]))
    kinds = {tuple((who, MEASURES['within limit'](get(who, k, f)[key])) for who in WHO for k, f in (('none', ''), ('offset', ''), ('offset', '2,2,0')))
             + (get('script', 'none')[key]['peak_n'],) for key in exact['script']}
    print('different people by the outcome of all six episodes and the peak force:', len(kinds))


def figure(path, out):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    plt.style.use('figstyle.mplstyle')
    cells = load(path)
    names = {'offset': 'Constant shift', 'shake': 'Shaking, new every step', 'delay': 'Delay'}
    fig, axes = plt.subplots(2, 3, figsize=(7.2, 4.4), sharey=True)
    for row, m in zip(axes, MEASURES):
        for ax, kind in zip(row, names):
            for w, colour in zip(WHO, ('#0072B2', '#D55E00')):
                for e, style in (('usual', '-'), ('bent', '--'), ('moving', ':')):
                    x, ok = curve(cells, (e,), w, kind, m)
                    if len(x) > 1:
                        ax.plot(x, 100 * ok.mean(axis=0), style, color=colour, marker='o', ms=3.5, lw=1.4,
                                label='%s, %s' % (w, {'usual': 'elbow 90°', 'bent': 'elbow 105°', 'moving': 'elbow bends mid-pull'}[e]))
            ax.set_ylim(0, 104)
            ax.grid(axis='y', color='#dddddd', lw=0.5)
            if row is axes[0]:
                ax.set_title(names[kind])
            else:
                ax.set_xlabel('Error of the reported arm (%s)' % UNIT[kind])
        row[0].set_ylabel({'dressed': 'Dressed (%)', 'within limit': 'Dressed within\ncontact limit (%)'}[m])
    h, l = axes[0, 2].get_legend_handles_labels()
    fig.legend(h, l, loc='lower center', ncol=2, bbox_to_anchor=(0.5, -0.1))
    fig.tight_layout()
    fig.savefig(out)


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('csv')
    p.add_argument('--figure')
    p.add_argument('--bars', action='store_true')
    p = p.parse_args()
    figure(p.csv, p.figure) if p.figure else bars(p.csv) if p.bars else summarize(p.csv)
