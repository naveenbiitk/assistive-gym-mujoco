"""The marks of MATTRESS_PLAN.md:  python -m tools.<task>.mattress_check results.csv   (task: blanket_cover or towel)"""
import csv
import importlib
import os
import sys
from collections import Counter
from math import comb

TASK = os.path.basename(os.path.dirname(os.path.abspath(__file__)))
TOWEL = TASK == 'towel'
TIPS = 11.5                                                              # N on the hand at 1.1 m: our robot tips forward (pull_check.py)


def sign_test(up, down):
    n = up + down
    return min(1.0, 2 * sum(comb(n, k) for k in range(min(up, down) + 1)) / 2 ** n) if n else 1.0


def reason(r):
    share, force = (r['target_min'], 10) if TOWEL else (r['cover_min'], 20)
    if r['error']:
        return 'stuck' if 'stuck' in r['error'] else 'other error'
    if float(r['cloth_n']) > force:
        return 'over %d N' % force
    if float(r['head_max']) > 0.10 or float(r['head_after']) > 0.02:
        return 'over the chin'
    return 'under 90 % covered' if float(share) < 0.9 else 'robot touches'


def main():
    good = importlib.import_module('tools.%s.run' % TASK).good
    D = {}
    for r in csv.DictReader(open(sys.argv[1])):
        D.setdefault(r['way'], {})[r['person'], r.get('target', '')] = r
    new, give = (next(w for w in D if k in w) for k in ('mattress=', 'give='))      # the rows are in the order in which they were finished
    old = next(w for w in D if w not in (new, give))
    for w in (old, new, give):
        v = D[w]
        pull = [float(r['grip_n'] or 0) for r in v.values()]
        print('%s: good %.1f %% (%d of %d) | misses %s | largest pull on a hand %.1f N, under %.1f N in %d | cloth over 10 N in %d, most %.1f N' % (
            w, 100 * sum(map(good, v.values())) / len(v), sum(map(good, v.values())), len(v), dict(Counter(reason(r) for r in v.values() if not good(r))), max(pull), TIPS, sum(p < TIPS for p in pull),
            sum(float(r['cloth_n'] or 0) > 10 for r in v.values()), max(float(r['cloth_n'] or 0) for r in v.values())))
        for k in ('target', 'pose') if TOWEL else ('pose',):
            print('    ' + ', '.join('%s %d of %d' % (t, sum(good(r) for r in v.values() if r[k] == t), sum(r[k] == t for r in v.values())) for t in dict.fromkeys(r[k] for r in v.values())))
    for w in (new, give):
        up, down = (sum(good(D[a][k]) and not good(D[b][k]) for k in D[a]) for a, b in ((w, old), (old, w)))
        print('%s against %s, per run: %d better, %d worse, sign test p = %.2g' % (w, old, up, down, sign_test(up, down)))
        if TOWEL:
            n = lambda way, p: sum(good(r) for (q, _), r in D[way].items() if q == p)                    # noqa: E731
            d = [n(w, p) - n(old, p) for p in {p for p, _ in D[w]}]
            print('    per person (three body parts each): %d better, %d worse, %d the same, sign test p = %.2g' % (sum(x > 0 for x in d), sum(x < 0 for x in d), sum(x == 0 for x in d), sign_test(sum(x > 0 for x in d), sum(x < 0 for x in d))))


if __name__ == '__main__':
    main()
