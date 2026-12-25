"""Tables and pass marks of card 410's test: ``python -m tools.keep_clear.analyse <folder with seated.csv, arms.csv, broken.csv>``"""
import csv
import os
import sys

import numpy as np
from scipy.stats import beta, binomtest

from tools.hard_bite.people import GROUPS
from tools.keep_clear.episode import LONG, NEW, fed_at


def rows(file):
    out = list(csv.DictReader(open(file)))
    for r in out:
        if not r.get('error'):
            r.pop('error', None)
    return out


def share(k, n):
    lo = 0.0 if k == 0 else beta.ppf(0.025, k, n - k + 1)
    hi = 1.0 if k == n else beta.ppf(0.975, k + 1, n - k)
    return '%.1f %% (%d of %d; %.1f to %.1f)' % (100 * k / n, k, n, 100 * lo, 100 * hi)


def paired(a, b, f):
    """a, b: {person: row}. b minus a in points with its 95 % range (normal, paired), and the exact test."""
    who = sorted(set(a) & set(b))
    x, y = np.array([bool(f(a[k])) for k in who], int), np.array([bool(f(b[k])) for k in who], int)
    d, better, worse = y - x, int(((y - x) > 0).sum()), int(((y - x) < 0).sum())
    se = d.std(ddof=1) / np.sqrt(len(d))
    return dict(n=len(who), old=int(x.sum()), new=int(y.sum()), better=better, worse=worse, points=round(float(100 * d.mean()), 2), low=round(float(100 * (d.mean() - 1.96 * se)), 2), high=round(float(100 * (d.mean() + 1.96 * se)), 2),
                p=round(float(binomtest(better, better + worse).pvalue), 4) if better + worse else 1.0)


v = lambda r, k: float(r[k])                                                                        # noqa: E731
long_press = lambda r, limit=10: 'error' not in r and max(v(r, 'net_s_%d' % limit), v(r, 'arm_s_%d' % limit)) > LONG       # noqa: E731


def line(name, R):
    n, ok = len(R), [r for r in R if 'error' not in r]
    q = lambda f: sum(bool(f(r)) for r in ok)                                                      # noqa: E731
    near = np.array([v(r, 'near_body_mm') for r in ok])
    return '| %s | %d | %s | %d | %d / %d | %.1f N | %d / %d | %.0f / %.0f / %.0f | %d |' % (
        name, n, share(q(lambda r: fed_at(r, 10)), n), q(lambda r: fed_at(r, 15)), q(lambda r: v(r, 'arm') > 10), q(lambda r: v(r, 'arm') > 15), max(v(r, 'arm') for r in ok), q(long_press), q(lambda r: long_press(r, 15)),
        near.min(), np.percentile(near, 1), np.median(near), q(lambda r: r['opened']))


HEAD = '| | People | Fed well, 10 N (95 %) | Fed well, 15 N | The arm presses over 10 / 15 N | Hardest press of the arm | Long press over 10 / 15 N | Links to the body, mm: nearest / 1 % / middle | Holder opened |\n|---|---|---|---|---|---|---|---|---|'


def main(folder):
    new, old = [], []
    for part in ('seated', 'arms'):
        file = os.path.join(folder, part + '.csv')
        if not os.path.exists(file):
            continue
        R = rows(file)
        N, O = [r for r in R if r['who'].startswith('clear')], [r for r in R if r['who'].startswith('before')]
        both = {r['seed'] for r in O}
        print('\n### %s\n\n%s' % (part, HEAD))
        for g in GROUPS:
            print(line('new, ' + g, [r for r in N if r['group'] == g]))
        print(line('**new, all**', N))
        for g in GROUPS:
            print(line("card 399's, " + g, [r for r in O if r['group'] == g]))
        print(line("**card 399's, all**", O))
        print(line('**new, the same people**', [r for r in N if r['seed'] in both]))
        print('\nerrors:', sum('error' in r for r in R), 'did not move because not sure of the face', sum(r.get('unsure') == '1' for r in N), sum(r.get('unsure') == '1' for r in O), 'no free way', sum(not r.get('room_mm') for r in N))
        new += N
        old += O
    key = lambda R: {r['seed']: r for r in R}                                                      # noqa: E731
    print('\n### paired, all that met both\n')
    for limit in (10, 15):
        for name, some in [('all', None)] + [(g, g) for g in GROUPS]:
            print(limit, 'N', name, paired(key([r for r in old if some in (None, r['group'])]), key([r for r in new if some in (None, r['group'])]), lambda r: fed_at(r, limit)))
    ok = [r for r in new if 'error' not in r]
    d = paired(key(old), key(new), lambda r: fed_at(r, 10))
    soft = [r for r in ok if r['group'] != 'clamp']
    clamp = [r for r in ok if r['group'] == 'clamp']
    print('\n### marks\n')
    arm, press, far = sum(v(r, 'arm') > 10 for r in ok), sum(long_press(r) for r in ok), sum(v(r, 'near_body_mm') >= 20 for r in ok)
    print('1 arm over 10 N:', share(arm, len(new)), arm == 0)
    print('2 long presses:', share(press, len(new)), press == 0)
    print('3 at least 2 cm away:', share(far, len(new)), far >= 0.99 * len(new))
    print('4 food, paired:', d, d['low'] > -5)
    file = os.path.join(folder, 'broken.csv')
    if os.path.exists(file):
        R = rows(file)
        H, F = [r for r in R if 'pull=' in r['who']], [r for r in R if 'pull=' not in r['who']]
        print('5 broken program, long presses: with the holder', share(sum(map(long_press, H)), len(H)), 'without', share(sum(map(long_press, F)), len(F)), not any(map(long_press, H)))
        for k in range(1, 7):
            h, f = [r for r in H if r['who'].endswith('fault=%d' % k)], [r for r in F if r['who'].endswith('fault=%d' % k)]
            some = lambda R: 'long 10/15 N %d/%d of %d, longest %.2f s, highest %.1f N' % (sum(map(long_press, R)), sum(long_press(r, 15) for r in R), len(R), max(max(v(r, 'net_s_10'), v(r, 'arm_s_10')) for r in R), max(max(v(r, 'net'), v(r, 'arm')) for r in R))          # noqa: E731
            print('   direction', k, '| without:', some(f), '| with:', some(h), '| opened', sum(bool(r['opened']) for r in h))
    a, b = sum(bool(r['opened']) for r in soft), sum(bool(r['opened']) for r in clamp)
    print('6 opened needlessly: usual, firm, early', share(a, len(soft)), 'clamp', share(b, len(clamp)), a <= 0.01 * len(soft) and b <= 0.15 * len(clamp))
    print('\n### the worst\n')
    for r in sorted(ok, key=lambda r: -max(v(r, 'net'), v(r, 'arm')))[:12]:
        print(r['who'][:12], r['seed'], r['group'], 'net', r['net'], r['net_s_10'], 's; arm', r['arm'], r['arm_on'], '; opened', r['opened'], r['opened_by'], r['when'][:80])
    for r in sorted(ok, key=lambda r: v(r, 'near_body_mm'))[:8]:
        print('near', r['seed'], r['group'], r['near_body_mm'], r['near_body_who'], r['who'][-6:])
    for r in sorted((r for r in old if 'error' not in r), key=lambda r: v(r, 'near_body_mm'))[:8]:
        print('old near', r['seed'], r['group'], r['near_body_mm'], r['near_body_who'], 'arm', r['arm'], r['who'][-6:])


if __name__ == '__main__':
    assert NEW
    main(sys.argv[1])
