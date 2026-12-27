"""The marks of PLAN.md (hub card #508).

    python -m tools.finer_mesh.marks FOLDER [pull.csv]
"""
import csv
import os
import sys

import numpy as np

from tools.finer_mesh.compare import load, ok, side_by_side

A, B, C = 'robot=1|rule=1', 'robot=1|rule=1|mesh=2', 'robot=1|rule=1|mesh=3|tol=1e-6'
ALL, SOME = range(558000, 558040), range(558000, 558012)


def main():
    folder = sys.argv[1]
    R = load([os.path.join(folder, f + '.csv') for f in ('coarse', 'four', 'nine') if os.path.exists(os.path.join(folder, f + '.csv'))])
    missing = [(w, p) for w, who in ((A, ALL), (B, ALL), (C, SOME)) for p in who if (w, p) not in R]
    if missing:
        print('%d runs are still missing' % len(missing))
    f = lambda w, p, k='fair': ok(R[w, p])[k]                                                            # noqa: E731
    both = [p for p in ALL if (A, p) in R and (B, p) in R]
    three = [p for p in SOME if (B, p) in R and (C, p) in R]
    thick = [p for p in both if float(R[A, p]['round_cm'] or 0) >= 34.99]
    say = lambda n, text, met: print('%s %-90s %s' % (n, text, 'met' if met else 'MISSED'))              # noqa: E731
    good = sum(f(B, p) for p in both)
    say(1, 'cut in 4, good at 10 N: %d of %d (32 of 40)' % (good, len(both)), good >= 32)
    lost, won = sum(f(A, p) > f(B, p) for p in both), sum(f(A, p) < f(B, p) for p in both)
    say(2, 'lost %d, won %d (lost less won at most 3)' % (lost, won), lost - won <= 3)
    k = sum(f(B, p) for p in thick)
    say(3, 'arms from 35 cm on, cut in 4, good at 10 N: %d of %d (14 of 17)' % (k, len(thick)), k >= 14)
    change = lambda x, y, k, who: float(np.median([float(R[y, p][k]) - float(R[x, p][k]) for p in who if R[x, p][k] and R[y, p][k]]))      # noqa: E731
    c = [change(A, B, k, both) for k in ('n_push', 'n_part')]
    say(4, 'median change of push %+.2f N, of the hardest part %+.2f N (not above 0)' % tuple(c), max(c) <= 0)
    if three:
        same = sum(f(B, p) == f(C, p) for p in three)
        d = [(change(A, B, k, three), change(B, C, k, three)) for k in ('n_push', 'n_part', 'peak')]
        say(5, 'cut in 9 against 4: same verdict %d of %d (11 of 12); changes push %+.2f then %+.2f, part %+.2f then %+.2f, sum %+.2f then %+.2f' % (same, len(three), *sum(d, ())), same >= 11 and all(abs(y) < abs(x) for x, y in d))
    if len(sys.argv) > 2:
        pull = {}
        for q in sys.argv[2:]:
            for r in csv.DictReader(open(q)):
                if 'firm' not in r['way'] and int(r['arm']) < 4:
                    pull.setdefault(('fine=1' in r['way']) + 2 * ('fine=2' in r['way']), []).append(float(r['pull_50']))
        m = {k: float(np.median(v)) for k, v in pull.items()}
        say(6, 'pull at 0.50 m: coarse %.2f, cut in 4 %.2f, cut in 16 %.2f N (20 %%)' % (m[0], m[1], m[2]), abs(m[2] / m[1] - 1) <= 0.2)
    print()
    for x, y, who in ((A, B, None), (B, C, None), (A, C, None)):
        side_by_side(R, x, y, who)
    for name, lo, hi in (('up to 31.4 cm', 0, 31.42), ('31.4 to 35 cm', 31.42, 34.99), ('from 35 cm on', 34.99, 99)):
        print('\narms', name)
        side_by_side(R, A, B, {p for p in both if lo <= float(R[A, p]['round_cm'] or 0) < hi})


if __name__ == '__main__':
    main()
