"""The test of card #408 against its marks (PLAN.md):  python -m tools.measured_fabric.results"""
import csv
import glob
import os

from tools.measured_fabric.run import sign

FOLDER = os.path.join(os.path.dirname(__file__), 'results', 'test')
NEW = ('on', 'cotton,hoop=90,side', 'around')


def main():
    rows = [r for p in glob.glob(os.path.join(FOLDER, '*.csv')) for r in csv.DictReader(open(p))]
    W = {}
    for r in rows:
        W.setdefault((r['task'], r['sleeve'], r['method']), {})[int(r['person'])] = r
    ok = {k: {p: int(r['good']) and r['counted'] == '1' for p, r in v.items()} for k, v in W.items()}
    for k, v in W.items():
        q = [r for r in v.values() if r['counted'] == '1']
        hard = [r for r in q if r['peak_n'] and float(r['peak_n']) > 10]
        print('%s: %d of %d good, %d people, over 10 N %d (of them the robot itself %d, highest %.0f N), errors %d' % (' / '.join(k), sum(ok[k].values()), len(q), len(v), len(hard), sum(float(r['robot_n'] or 0) > 5 for r in hard),
              max([float(r['peak_n']) for r in q if r['peak_n']]), sum(bool(r['error']) for r in v.values())))
        for by in ('robot', 'cond'):
            print('   ', ', '.join('%s %d of %d' % (x, sum(int(r['good']) for r in q if r[by] == x), sum(r[by] == x for r in q)) for x in sorted({r[by] for r in q})))
    for k in W:
        for j in W:
            if k < j and k[0] == j[0]:
                same = [p for p in W[k] if p in W[j] and W[k][p]['counted'] == W[j][p]['counted'] == '1']
                b, w = sum(ok[j][p] > ok[k][p] for p in same), sum(ok[j][p] < ok[k][p] for p in same)
                print('%s against %s, %d people: %d better, %d worse, p = %.2g' % (' / '.join(j), ' / '.join(k), len(same), b, w, sign(b, w)))


if __name__ == '__main__':
    main()
