"""Tables, the size at which a third of the error-free successes is lost, and the figure.

    python -m tools.arm_error.report dev.csv [--figure out.png]"""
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


def curve(cells, elbow, who, kind, m, fix=''):
    sizes = [0.0] + sorted({k[3] for k in cells if k[:3] == (elbow, who, kind) and k[4] == fix})
    first = cells.get((elbow, who, 'none', 0.0, ''), {})
    return sizes, [count(first, m)] + [count(cells[elbow, who, kind, s, fix], m) for s in sizes[1:]]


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
    for kind in ('offset', 'shake', 'delay'):
        for e in elbows:
            for w in WHO:
                if (cv := curve(cells, e, w, kind, 'dressed'))[0][1:]:
                    at = [third(*curve(cells, e, w, kind, m)) for m in MEASURES]
                    print('| %s | %s | %s | %s |' % (kind, e, w, ' | '.join(
                        'over %g %s' % (cv[0][-1], UNIT[kind]) if x is None else '%.1f %s' % (x, UNIT[kind]) for x in at)))
    rows = [r for c in cells.values() for r in c.values()]
    print('\nerrors: %d of %d; people %d; bodies %d' % (sum(bool(r['error']) for r in rows), len(rows),
                                                       len({r['seed'] for r in rows}), len({(r['elbow'], r['body']) for r in rows})))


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
                    x, n = curve(cells, e, w, kind, m)
                    if len(x) > 1:
                        total = len(cells[e, w, 'none', 0.0, ''])
                        ax.plot(x, [100 * v / total for v in n], style, color=colour, marker='o', ms=3.5, lw=1.4,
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
    p = p.parse_args()
    figure(p.csv, p.figure) if p.figure else summarize(p.csv)
