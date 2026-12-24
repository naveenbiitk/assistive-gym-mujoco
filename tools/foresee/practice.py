"""Practice on used people: only those whom the script presses near or over the limit, or loses, because elsewhere the careful method seldom does anything else (card 391).

    python tools/friction/friction.py cone=1,impratio=100 tools.foresee.practice --rows SCRIPT_ROWS.csv --methods "foresee=NET.npz|risk=0.2" --above 7 --out rows.csv
"""
import argparse
import csv
import multiprocessing as mp
import os

os.environ.setdefault('OMP_NUM_THREADS', '1')


def main():
    from tools.compare.run import FIELDS, LOCKED, jobs_of, several
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('--rows', required=True)
    a.add_argument('--methods', required=True)
    a.add_argument('--above', type=float, default=7.0, help='N in the run of the script; 0: everybody')
    a.add_argument('--workers', type=int, default=4)
    a.add_argument('--out', required=True)
    a = a.parse_args()
    with open(a.rows) as f:
        S = {int(r['person']): r for r in csv.DictReader(f)}
    people = sorted(p for p, r in S.items() if float(r['peak_n']) >= a.above)
    assert not set(people) & set(LOCKED)
    names, R = a.methods.split(';'), []
    with open(a.out, 'x', newline='') as f, mp.get_context('spawn').Pool(a.workers, maxtasksperchild=20) as pool:
        w = csv.DictWriter(f, FIELDS, restval='')
        w.writeheader()
        for some in pool.imap_unordered(several, [j[i:i + 4] for j in jobs_of('sleeve on', names, people) for i in range(0, len(j), 4)]):
            w.writerows(dict({k: v for k, v in r.items() if k in FIELDS}, task='sleeve on', body='tubes') for r in some)
            f.flush()
            R += some
    ok = lambda p: int(S[p]['good'])                                                                     # noqa: E731
    print('%d people of %d; the script: good %d, over 10 N %d' % (len(people), len(S), sum(map(ok, people)), sum(float(S[p]['peak_n']) > 10 for p in people)))
    for m in names:
        v = [r for r in R if r['method'] == m]
        print('%s: good %d (better %d, worse %d), over 10 N %d (cloth %d, robot %d), errors %d' % (
            m, sum(r['good'] for r in v), sum(r['good'] > ok(r['person']) for r in v), sum(r['good'] < ok(r['person']) for r in v), sum(r['peak_n'] > 10 for r in v),
            sum(r.get('cloth_n', 0) > 10 for r in v), sum(r.get('robot_n', 0) > 3 and r['peak_n'] > 10 for r in v), sum(bool(r['error']) for r in v)))


if __name__ == '__main__':
    main()
