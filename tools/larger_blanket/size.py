"""How large must a blanket be, by arithmetic, so that 90 % of a lying body seen from above is under it? No cloth is simulated (card 429).

    export ASSISTIVE_FRICTION=true ASSISTIVE_BODY=real
    python -m tools.larger_blanket.size --people 541100-541169 --out rows.csv
    python -m tools.larger_blanket.size --summarize rows.csv

The person of real size lies in the bed. The blanket lies over them as a tight skin would: its way across the bed is the shortest one over the body (the upper hull of each
cross section), its middle is the body's middle, its front edge a straight line 5 cm below the lowest point of the chin. Real cloth sags and lies in folds, so this is the least it needs.
"""
import argparse
import csv
import multiprocessing as mp
import os

os.environ.setdefault('OMP_NUM_THREADS', '1')

import numpy as np                                                                                       # noqa: E402

WIDTHS = (1.1, 1.3, 1.5, 1.68, 1.78, 1.9, 2.1, 2.29)
LENGTHS = (1.6, 1.8, 2.0, 2.29)
FIELDS = ('person', 'gender', 'pose', 'waist_cm', 'top', 'round_most', 'needs_width', 'needs_length', *('w%g_l%g' % (w, k) for w in WIDTHS for k in LENGTHS), 'bare_w1.3', 'error')


def hull(x, z):
    """The shortest line over the points (x rising): its height at every x."""
    keep = []
    for i in range(len(x)):
        while len(keep) > 1 and (z[keep[-1]] - z[keep[-2]]) * (x[i] - x[keep[-2]]) <= (z[i] - z[keep[-2]]) * (x[keep[-1]] - x[keep[-2]]):
            keep.pop()
        keep.append(i)
    return np.interp(x, x[keep], z[keep])


def along(x, z):
    """How far along the line every point is, m."""
    return np.concatenate([[0.0], np.cumsum(np.hypot(np.diff(x), np.diff(z)))])


def reach(area, floor):
    """For every cell of the body: how far from the blanket's middle line, and how far from its front edge, the cloth over it is."""
    a = area
    top = np.where(a.top > 0, np.maximum(a.top, floor), floor)
    side = np.zeros_like(top)
    for j in range(len(a.y)):
        if a.body[:, j].any():
            s = along(a.x, hull(a.x, top[:, j]))
            side[:, j] = np.abs(s - np.interp(a.middle, a.x, s))
    edge = float(a.chin.min()) - 0.05
    ridge = np.where(a.body, a.top, floor).max(axis=0)
    s = along(a.y, hull(a.y, np.maximum(ridge, floor)))
    down = np.interp(edge, a.y, s) - s                                   # below 0: above the edge, always bare
    return side, np.broadcast_to(down, top.shape)


def episode(seed):
    from tools.blanket_cover.run import way_of
    from tools.blanket_cover.scene import MATTRESS, Cover, Way, person
    from tools.thick_bodies.run import of_body
    from tools.thick_bodies.sizes import waist
    p = person(seed)
    more, trunk = of_body('real', seed, p)
    row = dict(person=seed, gender=p.gender, pose=p.pose, waist_cm=round(waist(trunk, p.gender), 1), error='')
    try:
        c = Cover(seed, Way(**way_of('wide|in_bed=True' + more)))
    except Exception as x:                                                                               # noqa: BLE001
        return dict(row, error='%s: %s' % (type(x).__name__, str(x)[:100]))
    a = c.area
    side, down = reach(a, MATTRESS)
    n, ok = a.body.sum(), a.body & (down >= 0)
    share = lambda w, k: float((ok & (side <= w / 2) & (down <= k)).sum() / n)                            # noqa: E731
    fits = lambda values, f: next((round(float(v), 2) for v in values if f(v) >= 0.9), '')                # noqa: E731
    row.update({'w%g_l%g' % (w, k): round(share(w, k), 3) for w in WIDTHS for k in LENGTHS}, top=round(float(a.top.max()), 3), round_most=round(2 * float(side[a.body].max()), 2),
               needs_width=fits(np.arange(0.6, 3.0, 0.02), lambda w: share(w, 9)), needs_length=fits(np.arange(1.0, 3.0, 0.02), lambda k: share(9, k)))
    bare = a.body & ~(ok & (side <= 0.65) & (down <= 1.8))
    row['bare_w1.3'] = ' '.join('%s:%.3f' % (k[5:], np.isin(a.part, [q for q in np.unique(a.part) if q.endswith(v)])[bare].sum() / n) for k, v in a.PARTS.items())
    return row


def summarize(path):
    with open(path) as f:
        rows = [r for r in csv.DictReader(f) if not r['error']]
    for name, lo, hi in (('all', 0, 999), ('waist under 95 cm', 0, 95), ('95 to 110 cm', 95, 110), ('over 110 cm', 110, 999)):
        v = [r for r in rows if lo <= float(r['waist_cm']) < hi]
        w = [float(r['needs_width'] or 9) for r in v]
        k = [float(r['needs_length'] or 9) for r in v]
        print('%-18s %3d people | width for 90 %%: middle %.2f, for 9 of 10 %.2f, most %.2f m | length: most %.2f m' % (name, len(v), np.median(w), np.quantile(w, 0.9), max(w), max(k)))
        for length in LENGTHS:
            print('      length %.2f: ' % length + ', '.join('%.2f m wide %.0f %%' % (x, 100 * np.mean([float(r['w%g_l%g' % (x, length)]) >= 0.9 for r in v])) for x in WIDTHS))
        bare = [dict((q.split(':')[0], float(q.split(':')[1])) for q in r['bare_w1.3'].split()) for r in v]
        print('      bare under 1.3 x 1.8 m, share of the body: ' + ', '.join('%s %.1f %%' % (q, 100 * np.mean([b[q] for b in bare])) for q in bare[0]))


def main():
    from tools.blanket_cover.run import people_of
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('--people')
    a.add_argument('--workers', type=int, default=4)
    a.add_argument('--out')
    a.add_argument('--summarize')
    a = a.parse_args()
    if a.summarize:
        return summarize(a.summarize)
    with open(a.out, 'x', newline='') as f, mp.get_context('spawn').Pool(a.workers) as pool:
        w = csv.DictWriter(f, FIELDS, restval='')
        w.writeheader()
        for r in pool.imap_unordered(episode, people_of(a.people)):
            w.writerow(r)
            f.flush()
    summarize(a.out)


if __name__ == '__main__':
    main()
