"""Tables of card #518: python -m tools.sleeve_mesh.report A.csv B.csv [C.csv ...]: the same people in every file, each file against the first; a method missing in a file is left out there."""
import csv
import json
import statistics as st
import sys

from tools.compare.run import sign


def rows(file):
    with open(file) as f:
        return {(r['method'], int(r['person'])): r for r in csv.DictReader(f)}


def main(files):
    R = [rows(f) for f in files]
    for m in dict.fromkeys(k for r in R for k, _ in r):
        first = {p: r for (k, p), r in R[0].items() if k == m}
        for file, all_ in zip(files, R):
            r = {p: x for (k, p), x in all_.items() if k == m and p in first}
            if not r:
                continue
            out = '%-18s %-26s %2d people' % (m, file.split('/')[-1], len(r))
            for g in ('good', 'good15'):
                a, b = {p: int(first[p][g]) for p in r}, {p: int(r[p][g]) for p in r}
                lost, won = sum(a[p] > b[p] for p in r), sum(a[p] < b[p] for p in r)
                out += ' | %s %2d, first %2d, lost %d won %d p = %.2f' % (g, sum(b.values()), sum(a.values()), lost, won, sign(won, lost))
            x, y = ([float(q[p]['cloth_n']) for p in r if not q[p]['error']] for q in (first, r))
            out += ' | press median %.2f (first %.2f) N, 9th of 10 %.1f (%.1f), most %.1f (%.1f)' % (st.median(y), st.median(x), sorted(y)[int(0.9 * len(y))], sorted(x)[int(0.9 * len(x))], max(y), max(x))
            out += ' | same person: %+.0f %%' % (100 * (st.median(b / a for a, b in zip(x, y) if a > 0.5) - 1))
            out += ' | up median %.2f' % st.median(float(q['up'] or 0) for q in r.values())
            out += ' | sinks %.2f mm' % st.median(float(json.loads(q['raw'])['sink_by_force_mm'] or 0) for q in r.values())
            print(out)


if __name__ == '__main__':
    main(sys.argv[1:])
