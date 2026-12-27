"""The curves as a picture (SVG, written by hand: no plotting package is needed).

    REAL_PULLS=... python -m tools.real_pull.picture out.svg runs.csv 'name:way' ...
"""
import csv
import sys

import numpy as np

from tools.real_pull.real import recordings, value

X = np.round(np.arange(0.0, 0.601, 0.01), 2)
COLOURS = ('#2a78d6', '#eb6834', '#1baf7a', '#8a63d2')
W, H, LEFT, TOP, GAP = 400, 300, 50, 46, 60


def stopped(y):
    """After the stop at 10 N a run stays there."""
    y = np.array(y, float)
    last = np.flatnonzero(~np.isnan(y))[-1]
    y[last + 1:] = 10.0
    return y


def real(kind):
    out = []
    for _, t, p, _ in recordings(kind):
        out.append(stopped([value(t, p, x) for x in X]))
    return np.array(out)


def ours(file, way, where):
    out = []
    for r in csv.DictReader(open(file)):
        if r['way'] == '|'.join(filter(None, ['where=' + where, way])) and r['end_m'] != 'nan':
            y = np.array([float(a) for a in r['curve'].split()])
            out.append(stopped(np.interp(X, 0.005 * np.arange(1, len(y) + 1), y, right=np.nan)))
    return np.array(out)


def main():
    out, file = sys.argv[1:3]
    ways = [a.split(':', 1) for a in sys.argv[3:]]
    s = ['<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" font-family="sans-serif" font-size="12"><rect width="100%%" height="100%%" fill="white"/>' % (2 * W + GAP + LEFT + 20, H + TOP + 60 + 18 * (1 + len(ways)))]
    for n, (where, title) in enumerate((('on', 'The sleeve goes on'), ('beside', 'The hand passes beside the sleeve'))):
        x0 = LEFT + n * (W + GAP)
        px, py = (lambda x: x0 + x / 0.6 * W), (lambda y: TOP + H - np.clip(y, 0, 10) / 10 * H)      # noqa: E731, B023
        s.append('<text x="%d" y="%d" font-size="14" font-weight="bold" fill="#222">%s</text>' % (x0, TOP - 14, title))
        for y in range(0, 11, 2):
            s.append('<line x1="%d" x2="%d" y1="%.1f" y2="%.1f" stroke="#e4e4e4"/><text x="%d" y="%.1f" text-anchor="end" fill="#555">%d</text>' % (x0, x0 + W, py(y), py(y), x0 - 6, py(y) + 4, y))
        for x in np.arange(0, 0.61, 0.1):
            s.append('<text x="%.1f" y="%d" text-anchor="middle" fill="#555">%.1f</text>' % (px(x), TOP + H + 16, x))
        s.append('<text x="%.1f" y="%d" text-anchor="middle" fill="#555">travel of the plate, m</text>' % (x0 + W / 2, TOP + H + 34))
        path = lambda y: ' '.join('%.1f,%.1f' % (px(a), py(b)) for a, b in zip(X, y))                                                    # noqa: E731, B023
        r = real(where)
        lo, hi = r.min(axis=0), r.max(axis=0)
        s.append('<polygon points="%s %s" fill="#bbbbbb" opacity="0.45"/>' % (path(hi), ' '.join(reversed(path(lo).split()))))
        s.append('<polyline points="%s" fill="none" stroke="#222" stroke-width="2.5"/>' % path(np.median(r, axis=0)))
        for (name, way), c in zip(ways, COLOURS):
            q = ours(file, way, where)
            s.append('<polyline points="%s" fill="none" stroke="%s" stroke-width="2"/>' % (path(np.median(q, axis=0)), c))
    s.append('<text x="14" y="%d" transform="rotate(-90 14 %d)" text-anchor="middle" fill="#555">pull on the plate, N</text>' % (TOP + H / 2, TOP + H / 2))
    for k, (name, c) in enumerate([('real recordings: median, and in grey all %d and %d of them' % (len(real('on')), len(real('beside'))), '#222')] + [(a[0], c) for a, c in zip(ways, COLOURS)]):
        y = TOP + H + 58 + 18 * k
        s.append('<line x1="%d" x2="%d" y1="%d" y2="%d" stroke="%s" stroke-width="2.5"/><text x="%d" y="%d" fill="#222">%s</text>' % (LEFT, LEFT + 26, y - 4, y - 4, c, LEFT + 34, y, name))
    open(out, 'w').write('\n'.join(s) + '\n</svg>\n')


if __name__ == '__main__':
    main()
