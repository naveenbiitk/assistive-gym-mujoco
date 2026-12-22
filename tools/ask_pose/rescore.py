"""Runs stored rows again, checks that they come out the same, and adds the corrected measure of tools/dressing_path/ring.py (card 317).

    python -m tools.ask_pose.rescore --rows tools/ask_pose/results/sleeves_test.csv --workers 8 --out rescored.csv
    python -m tools.ask_pose.rescore --summarize rescored.csv

Rows of tools/ask_pose/where.py work too; their way is the path.
"""
import argparse
import csv
import multiprocessing as mp
import time

from tools.ask_pose import where, whole
from tools.dressing_path.ring import ring_up
from tools.dressing_path.run import sign_test

MORE = ('up_ring', 'up_cross', 'same')


def one(job):
    p, sleeve, rows = job
    real, found = whole.run, []

    def spy(env, *a, **k):
        found.append((0.0, 0.0))
        out = real(env, *a, **k)
        found[-1] = ring_up(env.unwrapped)
        return out
    whole.run = spy
    fields, key = (where.FIELDS, 'path') if 'path' in rows[0] else (whole.FIELDS, 'how')
    try:
        new = [where.one((p, sleeve, r['path'], float(r['bend']))) for r in rows] if key == 'path' else whole.scene((p, [r['how'].split(' | ')[0] for r in rows], sleeve))
    finally:
        whole.run = real
    out = []
    for r, x, (a, b) in zip(rows, new, found):
        n = dict(zip(fields, map(str, x)))
        assert n[key] == r[key] and n['person'] == r['person']
        out.append([n[k] for k in fields] + [round(a, 3), round(b, 3), int(all(n[k] == r[k] for k in ('peak_n', 'up_end', 'steps', 'error')))])
    return out


def summarize(path):
    with open(path) as f:
        rows = list(csv.DictReader(f))
    G = {}
    for r in rows:
        if 'path' in r:
            r['how'] = '%s | %s' % (r['path'], r['sleeve'])
        G.setdefault(r['how'].split(' | ')[0], {})[r['person'], r.get('sleeve')] = r
    ways, ok = list(G), lambda r: not r['error'] and float(r['peak_n']) <= float(r['limit_n'])             # noqa: E731
    old, new, cross = (lambda r, k=k: int(ok(r) and float(r[k]) >= 0.6) for k in ('up_end', 'up_ring', 'up_cross'))
    print(len(rows), 'rows,', sum(bool(r['error']) for r in rows), 'errors, the same as stored:', sum(r['same'] == '1' for r in rows))
    pc = lambda g, f: '%.0f %% (%d)' % (100 * sum(map(f, g.values())) / len(g), sum(map(f, g.values())))   # noqa: E731
    print('| Way | People | Success, benchmark measure | Success, corrected | the same by place on the arm | Too hard | on, but not seen by the benchmark | seen by the benchmark, but not on |\n|---|---:|---:|---:|---:|---:|---:|---:|')
    for w in ways:
        v = G[w].values()
        print('| %s | %d | %s | %s | %s | %s | %d | %d |' % (w, len(v), pc(G[w], old), pc(G[w], new), pc(G[w], cross), pc(G[w], lambda r: int(not r['error'] and not ok(r))), sum(not r['error'] and float(r['up_ring']) > 0 and float(r['up_end']) == 0 for r in v), sum(not r['error'] and float(r['up_ring']) == 0 and float(r['up_end']) > 0 for r in v)))
    for i, a in enumerate(ways):
        for b in ways[i + 1:]:
            for n, f in (('benchmark', old), ('corrected', new)):
                P = [p for p in G[a] if p in G[b]]
                x, y = sum(f(G[a][p]) > f(G[b][p]) for p in P), sum(f(G[a][p]) < f(G[b][p]) for p in P)
                print('%s against %s, %s: better %d, worse %d, p = %.2g' % (a, b, n, x, y, sign_test(x, y)))
    kinds = sorted({r['how'].partition(' | ')[2] for r in rows})
    for z in kinds if len(kinds) > 1 else []:
        print('  %-9s' % (z or 'usual'), ', '.join('%s: %d -> %d of %d' % (w, *(sum(f(r) for r in G[w].values() if r['how'].partition(' | ')[2] == z) for f in (old, new)), sum(r['how'].partition(' | ')[2] == z for r in G[w].values())) for w in ways))


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('--rows')
    a.add_argument('--people', help='only these, for a look')
    a.add_argument('--workers', type=int, default=8)
    a.add_argument('--out')
    a.add_argument('--summarize')
    a = a.parse_args()
    if a.summarize:
        return summarize(a.summarize)
    jobs, t = {}, time.time()
    lo, hi = map(int, a.people.split('-')) if a.people else (0, 10 ** 9)
    with open(a.rows) as f:
        stored = csv.DictReader(f)
        fields = where.FIELDS if 'path' in stored.fieldnames else whole.FIELDS
        for r in stored:
            if lo <= int(r['person']) <= hi:
                jobs.setdefault((int(r['person']), r['sleeve'] if 'path' in r else r['how'].partition(' | ')[2] or 'usual'), []).append(r)
    with open(a.out, 'x', newline='') as f, mp.Pool(a.workers, maxtasksperchild=8) as pool:
        w = csv.writer(f)
        w.writerow(fields + MORE)
        for rows in pool.imap_unordered(one, [(p, z, r) for (p, z), r in sorted(jobs.items())]):
            w.writerows(rows)
            f.flush()
    print('%.0f s' % (time.time() - t))
    summarize(a.out)


if __name__ == '__main__':
    main()
