"""Two ways to put the gown on, person by person (hub card #511).

    python -m tools.one_way.compare rows.csv ... [--people 567000-567079] [--each]

For every kind of person and skin: how many are good with card #425's way and with the gentler one, by the count that Naveen chose for the gown (the robots' push and the hardest pressed part) and by all
presses added up, who is won and lost, and the exact McNemar test.
"""
import argparse
import csv
from math import comb

import numpy as np

from tools.cotton_gown.run import people, settings

OLD, NEW = "card #425's", 'gentler'


def number(r, k):
    return float(r.get(k) or 0)


def up(r):
    return not r['error'] and r['locked'] == '1' and min(number(r, 'low_l'), number(r, 'low_r')) > 0


def ok(r, count, most=10):
    """'fair': robots' push and hardest part, each; 'sum': all presses added up; 'up': locked and both sleeves up, whatever it pressed."""
    return up(r) and (count == 'up' or (max(number(r, 'n_push'), number(r, 'n_part')) if count == 'fair' else number(r, 'peak')) <= most)


def mcnemar(won, lost):
    n = won + lost
    return min(1.0, 2 * sum(comb(n, k) for k in range(min(won, lost) + 1)) / 2 ** n) if n else 1.0


def load(files):
    """{(kind, setting without the way): {OLD or NEW: {person: row}}}"""
    out = {}
    for f in files:
        with open(f) as h:
            for r in csv.DictReader(h):
                v = settings(r['way'])
                name = NEW if v.pop('large', 0) else OLD
                for k in ('robot', 'rule', 'lining'):
                    v.pop(k, 0)
                key = r['kind'], '|'.join('%s=%g' % kv if isinstance(kv[1], float) else '%s=%s' % kv for kv in sorted(v.items()))
                out.setdefault(key, {OLD: {}, NEW: {}})[name][int(r['person'])] = r
    return out


def table(a, b):
    both = sorted(set(a) & set(b))
    print('  %d people with both ways' % len(both))
    for name, count, most in (('push and part 10 N', 'fair', 10), ('push and part 15 N', 'fair', 15), ('all added up 10 N', 'sum', 10), ('all added up 15 N', 'sum', 15), ('sleeves up, locked', 'up', 0)):
        x, y = ([ok(q[p], count, most) for p in both] for q in (a, b))
        won, lost = sum(v and not u for u, v in zip(x, y)), sum(u and not v for u, v in zip(x, y))
        print('  %-20s %3d -> %3d   won %d, lost %d, p = %.3f' % (name, sum(x), sum(y), won, lost, mcnemar(won, lost)))
    for k, name in (('n_push', "robots' push"), ('n_part', 'hardest part'), ('peak', 'all added up')):
        print('  %-20s %s' % (name, ' -> '.join('%.1f / %.1f / %.1f' % (*np.percentile(q, (50, 90)), max(q)) for q in ([number(r[p], k) for p in both] for r in (a, b)))), 'N, median / 90 % / most')
    low = [np.median([min(number(r[p], 'low_l'), number(r[p], 'low_r')) for p in both]) for r in (a, b)]
    print('  %-20s %.2f -> %.2f' % ('lower sleeve, median', *low))


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('files', nargs='+')
    p.add_argument('--people')
    p.add_argument('--each', action='store_true')
    q = p.parse_args()
    some = set(people(q.people)) if q.people else None
    for key, w in load(q.files).items():
        a, b = ({n: r for n, r in w[k].items() if some is None or n in some} for k in (OLD, NEW))
        print(*key)
        if q.each:
            for n in sorted(set(a) | set(b)):
                print('   %d %-9s %4.1f cm' % (n, (a.get(n) or b[n])['impairment'], number(a.get(n) or b[n], 'round_cm')), *('| %-11s %s %s push %4.1f part %4.1f sum %4.1f low %.2f %.2f %s' % (
                    k, *('X.'[ok(r[n], 'fair', m)] for m in (10, 15)), *(number(r[n], c) for c in ('n_push', 'n_part', 'peak', 'low_l', 'low_r')), (r[n]['error'] or r[n]['part_of'])[:26]) if n in r else '| %-11s -' % k for k, r in ((OLD, a), (NEW, b))))
        if set(a) & set(b):
            table(a, b)


if __name__ == '__main__':
    main()
