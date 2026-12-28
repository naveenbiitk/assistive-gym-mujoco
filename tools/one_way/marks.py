"""The marks of PLAN.md (hub card #511).

    python -m tools.one_way.marks FOLDER          # test.csv (dry skin, both ways) and, if there, moves.csv
"""
import csv
import os
import sys

from tools.one_way.compare import NEW, OLD, load, mcnemar, number, ok, table, up

FIRST, SECOND = 40, 80                                                    # people at the look and at the end
EARLY, LATE, NEARLY = 0.005, 0.048, 2                                    # p at the look, p at the end; the look also ends it when the ways are this near to each other


def thin():
    """The people of the test: from 567000 on, by number, whoever has an arm up to 31.4 cm around."""
    from tools.cotton_gown.people import THIN, arm_radius
    from tools.hoop_off.people import gender
    return [n for n in range(567000, 567300) if arm_radius(n, 'real', gender(n)) <= THIN][:SECOND]


def verdict(a, b, who):
    """won, lost, p, and whether the test goes on ('go on', 'better', 'worse', 'no difference shown')."""
    won, lost = sum(ok(b[n], 'fair') and not ok(a[n], 'fair') for n in who), sum(ok(a[n], 'fair') and not ok(b[n], 'fair') for n in who)
    p = mcnemar(won, lost)
    if p < (EARLY if len(who) < SECOND else LATE):
        return won, lost, p, 'better' if won > lost else 'worse'
    return won, lost, p, 'go on' if len(who) < SECOND and abs(won - lost) > NEARLY else 'no difference shown'


def main():
    folder, everybody = sys.argv[1], thin()
    (w,) = load([os.path.join(folder, 'test.csv')]).values()
    a, b = w[OLD], w[NEW]
    who = everybody[:FIRST] if len(set(a) & set(b) & set(everybody)) < SECOND else everybody
    left = [n for n in who if n not in a or n not in b]
    if left:
        print('%d people are still missing: no verdict yet' % len(left))
        who = [n for n in who if n not in left]
    say = lambda n, text, met: print('%s. %-90s %s' % (n, text, 'met' if met else 'MISSED'))              # noqa: E731
    won, lost, p, end = verdict(a, b, who)
    print('after %d people: %s' % (len(who), end))
    say(1, 'the gentler way against the older one, the same people: won %d, lost %d, p = %.3f' % (won, lost, p), end == 'better')
    k = sum(ok(b[n], 'fair') for n in who)
    say(2, 'the gentler way good at 10 N: %d of %d (90 %%)' % (k, len(who)), k >= 0.9 * len(who))
    hard = [n for n in who if max(number(b[n], 'tool_n'), number(b[n], 'arm_n')) > 10]
    say(4, 'gentler way: a tool or a robot\'s arm itself over 10 N: %d of %d (5 %%)' % (len(hard), len(who)), len(hard) <= 0.05 * len(who))
    path = os.path.join(folder, 'moves.csv')
    if os.path.exists(path):
        for name, rows in ((NEW, b), (OLD, a)):
            with open(path) as f:
                m = {int(r['person']): r for r in csv.DictReader(f) if r['move'] == 'all' and ('large' in r['run']) == (name == NEW)}
            before = [n for n in who if up(rows[n]) and n in m]
            kept = [n for n in before if not m[n]['error'] and m[n]['locked'] == '1' and min(number(m[n], 'end_l'), number(m[n], 'end_r')) > 0]
            print('   %s way: %d of %d keep lock and both sleeves after moving' % (name, len(kept), len(before)), [n for n in before if n not in kept])
            if name == NEW:
                say(3, 'the gentler way after moving: %d of %d (95 %%)' % (len(kept), len(before)), before and len(kept) >= 0.95 * len(before))
    print()
    table({n: a[n] for n in who}, {n: b[n] for n in who})


if __name__ == '__main__':
    main()
