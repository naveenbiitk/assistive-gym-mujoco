"""The figure of card 423: how often each method is good on the usual body and on real sizes, at most 10 N. Needs Pillow only.

    python -m tools.real_sizes.figure docs/media/real_sizes_methods.png tools/real_sizes/results/test_*.csv
"""
import sys

from PIL import Image, ImageDraw, ImageFont

from tools.real_sizes.table import NAMES, TITLES, load, methods, ok

S = 3                                                                   # drawn so many times larger than laid out
INK, SOFT, GRID, USUAL, REAL, JOIN = '#191919', '#666666', '#e4e4e4', '#257de0', '#f47230', '#bdbdbd'
LEFT, WIDE, ROW, HEAD, TOP, RIGHT = 262, 430, 23, 34, 74, 46


def font(size, bold=False):
    return ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans%s.ttf' % ('-Bold' if bold else ''), size * S)


def main():
    out, *paths = sys.argv[1:]
    R = load(paths)
    tasks = [t for t in TITLES if any(k[0] == t for k in R)]
    rows = {t: [m for m in methods(R, t) if m in NAMES] for t in tasks}
    high = TOP + sum(HEAD + ROW * len(v) for v in rows.values()) + 34
    im = Image.new('RGB', ((LEFT + WIDE + RIGHT) * S, high * S), 'white')
    d = ImageDraw.Draw(im)
    text = lambda x, y, s, f, c=INK, a='lm': d.text((x * S, y * S), s, font=f, fill=c, anchor=a)         # noqa: E731
    X = lambda v: LEFT + WIDE * v / 100                                                                  # noqa: E731
    dot = lambda x, y, c: (d.ellipse([(x - 7) * S, (y - 7) * S, (x + 7) * S, (y + 7) * S], fill='white'), d.ellipse([(x - 5) * S, (y - 5) * S, (x + 5) * S, (y + 5) * S], fill=c))      # noqa: E731
    text(12, 20, 'Good runs, at most 10 N on the person, same people on both bodies', font(12, True))
    for x, c, s in ((LEFT + 5, USUAL, 'usual body'), (LEFT + 115, REAL, 'real US adult sizes')):
        dot(x, 46, c), text(x + 11, 46, s, font(10), SOFT)
    y = TOP
    for t in tasks:
        n = len(rows[t])
        for v in (0, 25, 50, 75, 100):
            d.line([X(v) * S, (y + HEAD - 10) * S, X(v) * S, (y + HEAD + ROW * n - 6) * S], fill=GRID, width=S)
        text(12, y + 14, TITLES[t], font(11, True))
        y += HEAD
        for m in rows[t]:
            p = {}
            for s in ('usual', 'real'):
                v = [ok(r) for k, r in R.items() if k[:3] == (t, s, m)]
                if v:
                    p[s] = 100 * sum(v) / len(v)
            text(24, y + 3, NAMES[m], font(10))
            if len(p) == 2:
                d.line([X(p['usual']) * S, (y + 3) * S, X(p['real']) * S, (y + 3) * S], fill=JOIN, width=2 * S)
            for s, c in (('usual', USUAL), ('real', REAL)):
                if s in p:
                    dot(X(p[s]), y + 3, c)
            if 'real' in p:                                              # the number of the real sizes, on the side where nothing is
                side = -1 if p['real'] <= p.get('usual', 101) else 1
                if side < 0 and p['real'] < 9:
                    text(X(max(p.values())) + 12, y + 3, '%.0f' % p['real'], font(9), SOFT)
                else:
                    text(X(p['real']) + 12 * side, y + 3, '%.0f' % p['real'], font(9), SOFT, 'rm' if side < 0 else 'lm')
            y += ROW
    for v in (0, 25, 50, 75, 100):
        text(X(v), y + 8, '%d %%' % v, font(9), SOFT, 'mm')
    im.resize((im.width * 2 // S, im.height * 2 // S), Image.LANCZOS).save(out)


if __name__ == '__main__':
    main()
