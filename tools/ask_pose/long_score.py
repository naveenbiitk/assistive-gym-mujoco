"""Scores LONG_TEST.md: turning 12 cm later against the present path, long sleeve, the same people.

    python -m tools.ask_pose.long_score tools/ask_pose/results/long_test.csv
"""
import collections
import csv
import statistics
import sys

from tools.dressing_path.run import sign_test

NOW, LATER = 'ML up fit 0.7', 'ML up fit 0.7, corner +12 cm'


def main(path):
    rows = {}
    for r in csv.DictReader(open(path)):
        assert r['sleeve'] == 'long' and (r['path'], r['person']) not in rows
        over = float(r['peak_n'] or 'inf') > float(r['limit_n'])
        rows[r['path'], r['person']] = dict(r, over=over, goal=not r['error'] and not over and float(r['up_end']) >= 0.6)
    people = sorted({p for _, p in rows})
    assert len(rows) == 2 * len(people)
    n = len(people)
    print(n, 'people,', sum(bool(r['error']) for r in rows.values()), 'errors')
    got = {}
    for path in (NOW, LATER):
        r = [rows[path, p] for p in people]
        got[path] = sum(x['goal'] for x in r), sum(x['over'] for x in r)
        print(f"{path}: success {got[path][0]} ({100 * got[path][0] / n:.0f} %), too hard {got[path][1]} ({100 * got[path][1] / n:.0f} %), median peak {statistics.median(float(x['peak_n']) for x in r):.1f} N, {dict(collections.Counter(x['outcome'] for x in r))}")
    better = sum(rows[LATER, p]['goal'] and not rows[NOW, p]['goal'] for p in people)
    worse = sum(rows[NOW, p]['goal'] and not rows[LATER, p]['goal'] for p in people)
    pv = sign_test(better, worse)
    for robot in sorted({rows[NOW, p]['robot'] for p in people}):
        q = [p for p in people if rows[NOW, p]['robot'] == robot]
        print(f"  {robot}: {sum(rows[NOW, p]['goal'] for p in q)} -> {sum(rows[LATER, p]['goal'] for p in q)} of {len(q)}")
    print(f"mark 1: {got[LATER][0] - got[NOW][0]:+d} people, at least +20: {'pass' if got[LATER][0] - got[NOW][0] >= 20 else 'missed'}")
    print(f"mark 2: better {better}, worse {worse}, p = {pv:.2g}: {'pass' if pv < 0.05 and better > worse else 'missed'}")
    print(f"mark 3: too hard {got[LATER][1] - got[NOW][1]:+d}, at most +10: {'pass' if got[LATER][1] - got[NOW][1] <= 10 else 'missed'}")


if __name__ == '__main__':
    main(sys.argv[1])
