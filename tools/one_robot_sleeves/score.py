"""python -m tools.one_robot_sleeves.score rows.csv [two_robots_end.csv]: Baxter, beside two robots and ideal hands on the same people."""
import csv
import sys

from tools.dressing_path.run import sign_test

SIDES = ('left', 'right')
WAYS = (('at its best moment', 'best'), ('at the end', 'end'), ('at the end, whole ring', 'ring'))


def main():
    with open(sys.argv[1]) as f:
        rows = list(csv.DictReader(f))
    other = {}
    if len(sys.argv) > 2:
        with open(sys.argv[2]) as f:
            for r in csv.DictReader(f):
                other.setdefault((float(r['bend']), r['who']), {})[r['seed']] = r
    two = lambda r, k: not r['error'] and all(r['%s_%s' % (k, s)] == '1' for s in SIDES)               # noqa: E731
    for b in sorted({float(r['bend']) for r in rows}):
        mine = {r['person']: r for r in rows if float(r['bend']) == b}
        fine = [r for r in mine.values() if not r['error']]
        big = lambda k: max((float(r[k]) for r in fine), default=0)                                    # noqa: E731
        print('elbows about %d: %d people, %d without a start | touched the person %d (most %.0f N), the chair %d, arm on arm %d | cloth median %.1f, most %.1f N | behind at most %.1f cm' % (
            90 if b == 0 else 105, len(mine), len(mine) - len(fine), sum(float(r['person_n']) > 0 for r in fine), big('person_n'), sum(float(r['chair_n']) > 0 for r in fine), sum(float(r['arms_n']) > 0 for r in fine),
            sorted(float(r['cloth_n']) for r in fine)[len(fine) // 2], big('cloth_n'), big('behind_cm')))
        for name, k in WAYS:
            text = '  both sleeves %s: Baxter %.0f %% (%d)' % (name, 100 * sum(two(r, k) for r in mine.values()) / len(mine), sum(two(r, k) for r in mine.values()))
            for (bb, who), v in other.items():
                if bb == b and set(v) >= set(mine):
                    up, down = (sum(two(mine[p], k) - two(v[p], k) == d for p in mine) for d in (1, -1))
                    text += ' | %s %.0f %% (%d), Baxter more in %d, fewer in %d, p = %.2g' % (who, 100 * sum(two(v[p], k) for p in mine) / len(mine), sum(two(v[p], k) for p in mine), up, down, sign_test(up, down))
            print(text)


if __name__ == '__main__':
    main()
