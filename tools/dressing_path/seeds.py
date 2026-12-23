"""The table of card 270: five trainings of each kind, tested on the same 900 scenes.

    python -m tools.dressing_path.seeds
"""
import csv
import statistics
from pathlib import Path

HERE = Path(__file__).parent / 'results'
CONDS = ('nominal', 'small', 'large', 'posture+', 'posture-', 'elbow bends mid-pull')


def rows(kind, seed):
    f = HERE / 'student_test.csv' if seed == 0 else HERE / 'seeds' / ('test_%s_s%d.csv' % (kind, seed))
    with open(f) as h:
        return [r for r in csv.DictReader(h) if seed or r['path'] == kind]


def good(r):
    return r['success'] == '1' and float(r['peak_n']) <= float(r['limit_n'])


def main():
    G = {}
    for kind in ('varied', 'one'):
        for s in range(5):
            R = rows(kind, s)
            assert len(R) == 900
            for c in CONDS:
                G.setdefault((kind, c), []).append(sum(good(r) for r in R if r['cond'] == c))
    print('| Condition | 13 bodies, seeds 0 to 4 | middle (lowest to highest) | one body, seeds 0 to 4 | middle (lowest to highest) | 13 bodies better in |\n|---|---|---:|---|---:|---:|')
    show = lambda v: '%.0f %% (%.0f to %.0f)' % tuple(100 * x / 150 for x in (statistics.median(v), min(v), max(v)))      # noqa: E731
    for c in CONDS:
        a, b = G['varied', c], G['one', c]
        print('| %s | %s | %s | %s | %s | %d of 5 |' % (c, ' / '.join(map(str, a)), show(a), ' / '.join(map(str, b)), show(b), sum(x > y for x, y in zip(a, b))))
    for kind in ('varied', 'one'):
        v = [sum(G[kind, c][s] for c in CONDS) for s in range(5)]
        print(kind, 'all six conditions, of 900:', v, show([x / 6 for x in v]))


if __name__ == '__main__':
    main()
