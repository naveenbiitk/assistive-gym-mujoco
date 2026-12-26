"""Counts the results of ``run_test.py``: python summary.py [folder]. Needs no simulator."""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TEST = os.path.join(HERE, 'results', 'test')
GROUPS = ('usual', 'very broad', 'elbow stays bent', 'arm shakes', 'stiff shoulder')


def good(r):
    """The pass mark for one person, as in PLAN.md."""
    return bool(r['ok'] and r['washed'] >= 90 and r['peak'] <= 10 and r.get('clash', 0) == 0 and r['limits'] <= 3 and r['left'] <= 0.25)


def load(way, folder=TEST):
    path = os.path.join(folder, way.replace(':', '_').replace('=', '_') + '.jsonl')
    return {r['person']: r for r in map(json.loads, open(path))}


def middle(x):
    x = sorted(x)
    n = len(x)
    return (x[n // 2] + x[(n - 1) // 2]) / 2


def count(R):
    """One row of the table for a list of people."""
    n = len(R)
    return dict(people=n, good=sum(map(good, R)), washed=sum(r['washed'] for r in R) / n, worst=min(r['washed'] for r in R), enough=sum(r['washed'] >= 90 for r in R),
                force=middle([r['peak'] for r in R]), most=max(r['peak'] for r in R), gentle=sum(r['peak'] <= 10 for r in R), seconds=sum(r['time'] for r in R) / n,
                hold=max(r['hold'] for r in R))


def main():
    folder = sys.argv[1] if len(sys.argv) > 1 else TEST
    for f in sorted(os.listdir(folder)):
        if f.endswith('.jsonl'):
            R = [json.loads(x) for x in open(os.path.join(folder, f))]
            c = count(R)
            print('%-18s %3d of %3d good | washed %5.1f %% (worst %5.1f), at least 90 %%: %3d | force middle %5.1f, most %6.1f N, within 10 N: %3d | %3.0f s | hold %3.0f N' % (
                f[:-6], c['good'], c['people'], c['washed'], c['worst'], c['enough'], c['force'], c['most'], c['gentle'], c['seconds'], c['hold']))
            print('    ' + ', '.join('%s %d of %d' % (g, sum(good(r) for r in R if r['group'] == g), sum(r['group'] == g for r in R)) for g in GROUPS))


if __name__ == '__main__':
    main()
