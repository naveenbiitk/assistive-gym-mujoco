"""python tools/by_sight/table.py SLEEVE.csv BLANKET.csv: the marks of PLAN.md and how far off the cameras were."""
import csv
import math
import sys


def rows(path):
    with open(path) as f:
        return list(csv.DictReader(f))


def sign(b, w):
    n = b + w
    return min(1.0, 2 * sum(math.comb(n, i) for i in range(min(b, w) + 1)) / 2 ** n) if n else 1.0


def wilson(k, n, z=1.96):
    p, d = k / n, 1 + z * z / n
    m, h = (p + z * z / 2 / n) / d, z * math.sqrt(p * (1 - p) / n + z * z / 4 / n / n) / d
    return 100 * (m - h), 100 * (m + h)


def quant(v, q):
    v = sorted(v)
    return v[min(len(v) - 1, int(q * len(v)))]


def main(sleeve, blanket):
    share = {}
    for path in (sleeve, blanket):
        R = rows(path)
        ways = [w for w in ('script, exact arm', 'script, exact', 'script', 'camera', 'camera, one look') if any(r['method'] == w for r in R)]
        G = {(r['method'], r['person']): r for r in R}
        people = sorted({r['person'] for r in R})
        print('\n' + R[0]['task'], len(people), 'people')
        for w in ways:
            S = [G[w, p] for p in people if (w, p) in G]
            k, F = sum(int(r['good']) for r in S), [float(r['peak_n']) for r in S if not r['error']]
            share[R[0]['task'], w] = 100 * k / len(S)
            print('  %-18s %3d of %3d (%.0f to %.0f %%) | force: middle %.1f, 90 %% %.1f, most %.1f N, over 10 N %d | stopped %d' % (w, k, len(S), *wilson(k, len(S)), quant(F, 0.5), quant(F, 0.9), max(F), sum(f > 10 for f in F), len(S) - len(F))
                  + (' | with 20 N %d' % sum(int(r['good20'] or 0) for r in S) if S[0].get('good20') else ''))
        for a in ways:
            for b in ways:
                if ways.index(a) > ways.index(b):
                    P = [p for p in people if (a, p) in G and (b, p) in G]
                    x, y = sum(G[a, p]['good'] > G[b, p]['good'] for p in P), sum(G[a, p]['good'] < G[b, p]['good'] for p in P)
                    print('  %s against %s: %d better, %d worse, p = %.2g' % (a, b, x, y, sign(x, y)))
        for by in ('robot', 'cond'):
            for v in sorted({r[by] for r in R if r[by]}):
                print('    %-22s' % v, ', '.join('%s %d/%d' % (w, sum(int(r['good']) for r in R if r['method'] == w and r[by] == v), sum(r['method'] == w and r[by] == v for r in R)) for w in ways))
    C = [r for r in rows(sleeve) if r['method'] == 'camera' and r['mid_s']]
    print('\nArm, mm off: (middle person, 90 % of the people, worst)')
    for k in ('first_s', 'first_e', 'first_w', 'mid_s', 'mid_e', 'mid_w', 'far_s', 'far_e', 'far_w'):
        v = [float(r[k]) for r in C]
        print('  %-8s %4.0f %4.0f %4.0f | at most 2 cm: %d of %d' % (k, quant(v, 0.5), quant(v, 0.9), max(v), sum(x <= 20 for x in v), len(v)))
    v = [float(r['elbow_hidden']) for r in C]
    print('  elbow not to be seen: middle %.0f %% of a run, 90 %% %.0f, worst %.0f' % (100 * quant(v, 0.5), 100 * quant(v, 0.9), 100 * max(v)))
    for k in ('elbow_off_seen', 'elbow_off_hidden'):
        v = [float(r[k]) for r in C if r[k] not in ('', 'nan')]
        print('  %s %.0f %.0f %.0f mm (%d people)' % (k, quant(v, 0.5), quant(v, 0.9), max(v), len(v)))
    T = {r['person']: r for r in rows(sleeve) if r['method'] == 'script'}
    for lo, hi in ((0, 0.15), (0.15, 0.3), (0.3, 1.01)):
        S = [r for r in C if lo <= float(r['elbow_hidden']) < hi]
        print('  elbow hidden %2.0f to %3.0f %% of the run: %d people, camera %d good, told 2 cm wrong %d good' % (100 * lo, 100 * min(hi, 1), len(S), sum(int(r['good']) for r in S), sum(int(T[r['person']]['good']) for r in S)))
    B = [r for r in rows(blanket) if r['method'] == 'camera' and r['gap_stop']]
    print('Blanket, mm off, without sign:')
    for k in ('chin_first', 'chin_mm', 'gap_mm', 'gap_stop', 'high_mm', 'middle_mm'):
        v = [abs(float(r[k])) for r in B]
        print('  %-10s %4.0f %4.0f %4.0f' % (k, quant(v, 0.5), quant(v, 0.9), max(v)))
    n, m = len(C), len(B)
    one, cam = ({r['person']: int(r['good']) for r in rows(sleeve) if r['method'] == w} for w in ('camera, one look', 'camera'))
    b, w = sum(cam[p] > one[p] for p in cam if p in one), sum(cam[p] < one[p] for p in cam if p in one)
    joints = [100 * sum(float(r[k]) <= 20 for r in C) / n for k in ('mid_s', 'mid_e', 'mid_w')]
    near = 100 * sum(abs(float(r['gap_stop'])) <= 40 for r in B) / m
    s = share
    print('\nMarks')
    for i, (text, ok) in enumerate((
            ('sleeve by camera %.0f %%, at least 80' % s['sleeve on', 'camera'], s['sleeve on', 'camera'] >= 80),
            ('sleeve, camera less 2 cm %+.0f, at least -5' % (s['sleeve on', 'camera'] - s['sleeve on', 'script']), s['sleeve on', 'camera'] - s['sleeve on', 'script'] >= -5),
            ('blanket by camera %.0f %%, at least 75' % s['blanket', 'camera'], s['blanket', 'camera'] >= 75),
            ('blanket, camera less 2 cm %+.0f, at least -5' % (s['blanket', 'camera'] - s['blanket', 'script']), s['blanket', 'camera'] - s['blanket', 'script'] >= -5),
            ('joints at most 2 cm off in %.0f, %.0f, %.0f %% of the people, each at least 90' % tuple(joints), min(joints) >= 90),
            ('edge to chin at most 4 cm off at the stop in %.0f %%, at least 80' % near, near >= 80),
            ('looks all the time against one look: %d better, %d worse, p = %.2g, below 0.05' % (b, w, sign(b, w)), b > w and sign(b, w) < 0.05)), 1):
        print('  %d %s: %s' % (i, 'met   ' if ok else 'MISSED', text))


if __name__ == '__main__':
    main(*sys.argv[1:3])
