"""The marks and tables of PLAN.md (hub card #527).

    python -m tools.gown_final.marks FOLDER [--ends FOLDER ...]       # rows adults.csv, thick.csv and, if there, usual.csv, coarse.csv
"""
import argparse
import csv
import os

import numpy as np
from scipy.stats import beta

from tools.cotton_gown.larger import why
from tools.cotton_gown.run import fair, good

WAY, OLD = 'robot=1|rule=1|mesh=2|skin=arm|tol=1e-6', 'robot=1|rule=1'
ADULTS = tuple(range(566000, 566040))
THICK = (566040, 566041, 566042, 566046, 566049, 566050, 566052, 566055, 566058, 566059, 566067, 566077, 566080, 566081, 566082, 566085)
GROUPS = (('up to 31.4 cm', 0, 31.42), ('31.4 to 35 cm', 31.42, 34.99), ('from 35 cm on', 34.99, 99))
f = lambda r, k: float(r[k] or 0)                                                                         # noqa: E731
low = lambda r, k='low': min(f(r, k + '_l'), f(r, k + '_r'))                                              # noqa: E731
up = lambda r: int(not r['error'] and r['locked'] == '1' and low(r) > 0)                                  # noqa: E731
itself = lambda r: max(f(r, 'tool_n'), f(r, 'arm_n'))                                                     # noqa: E731


def load(path, way):
    if not os.path.exists(path):
        return {}
    with open(path) as x:
        return {int(r['person']): r for r in csv.DictReader(x) if r['way'] == way}


def between(k, n):
    """Exact 95 % interval of a rate, in %."""
    return '%.0f to %.0f %%' % (100 * (beta.ppf(0.025, k, n - k + 1) if k else 0), 100 * (beta.ppf(0.975, k + 1, n - k) if k < n else 1))


def line(name, v):
    if not v:
        return
    n, a = len(v), [r for r in v if not r['error']]
    c = [sum(x) for x in ([fair(r, 10) for r in v], [fair(r, 15) for r in v], [good(r, 10) for r in v], [good(r, 15) for r in v], [up(r) for r in v])]
    print('%-34s %3d people | push and part, 10 N (15 N): %d (%d), %s | all added up: %d (%d) | up and locked %d' % (name, n, c[0], c[1], between(c[0], n), c[2], c[3], c[4]))
    for k, t in (('n_push', "robots' push"), ('n_part', 'hardest part'), ('peak', 'all added up'), ('low', 'lower sleeve'), ('hem', 'its seam'), ('sinks_mm', 'sinks in, by force, mm'), ('deepest_mm', 'sinks in, deepest, mm'), ('wall', 'minutes a run')):
        x = [low(r, k) if k in ('low', 'hem') else f(r, k) / (60 if k == 'wall' else 1) for r in a if k not in r or r[k] != '']
        if x:
            print('      %-24s median %6.2f, 90 %% %6.2f, most %6.2f, least %6.2f' % (t, np.median(x), np.percentile(x, 90), max(x), min(x)))


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('folder')
    p.add_argument('--ends', nargs='*', default=[])
    a = p.parse_args()
    at = lambda n: os.path.join(a.folder, n + '.csv')                                                     # noqa: E731
    A, T = load(at('adults'), WAY), load(at('thick'), WAY)
    left = [q for q in ADULTS if q not in A] + [q for q in THICK if q not in T]
    if left:
        print('%d runs are still missing: no verdict yet' % len(left))
    say = lambda n, text, met: print('%s. %-80s %s' % (n, text, 'met' if met else 'MISSED'))              # noqa: E731
    every, adults = {**A, **T}, list(A.values())
    thick = [r for r in every.values() if f(r, 'round_cm') >= 34.99]
    k = sum(fair(r, 10) for r in adults)
    say(1, 'US adults, good at 10 N: %d of %d (32 of 40)' % (k, len(adults)), k >= 32)
    k = sum(fair(r, 10) for r in thick)
    say(2, 'arms from 35 cm on, good at 10 N: %d of %d (24 of 30)' % (k, len(thick)), k >= 24)
    hard = [q for q, r in every.items() if itself(r) > 10]
    say(3, 'a tool or a robot arm itself over 10 N: %d of %d (at most 3 of 56) %s' % (len(hard), len(every), hard), len(hard) <= 3)
    if a.ends:
        from tools.finer_mesh.through_cloth import look
        files = [os.path.join(e, x) for e in a.ends for x in sorted(os.listdir(e)) if x.endswith('.npz') and int(x[:6]) in every and up(every[int(x[:6])])]
        bad = [os.path.basename(x)[:6] for x in files if max(look(x)[1])]
        say(4, 'an arm sticks through the cloth: %d of %d good or up (none) %s' % (len(bad), len(files), bad), not bad)
    print()
    line('US adults as they come', adults)
    for name, lo, hi in GROUPS:
        line('  of them ' + name, [r for r in adults if lo <= f(r, 'round_cm') < hi])
    line('all arms from 35 cm on', thick)
    line('usual bodies', list(load(at('usual'), WAY).values()))
    old = load(at('coarse'), OLD)
    line("US adults, today's mesh and contact", list(old.values()))
    both = [q for q in old if q in A]
    if both:
        x, y = [fair(old[q], 10) for q in both], [fair(A[q], 10) for q in both]
        print('      the same %d people: good only on the old %d, only on the new %d' % (len(both), sum(i > j for i, j in zip(x, y)), sum(i < j for i, j in zip(x, y))))
    print('\nMissed at 10 N:')
    for q, r in sorted({**every, **load(at('usual'), WAY)}.items()):
        if not fair(r, 10):
            print('  %d %-5s %.1f cm: %s; push %.1f, part %.1f (%s), sleeves %.2f %.2f' % (q, r['kind'], f(r, 'round_cm'), why(r, 10, fair), f(r, 'n_push'), f(r, 'n_part'), r['part_of'], f(r, 'low_l'), f(r, 'low_r')))


if __name__ == '__main__':
    main()
