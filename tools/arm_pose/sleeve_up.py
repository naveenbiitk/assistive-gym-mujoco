"""Scores the test of SLEEVE_UP_PLAN.md: sleeve at least 60 % up the upper arm at the end, never above the contact limit.

    python -m tools.arm_pose.sleeve_up rows.csv
"""
import csv
import sys

import numpy as np

from tools.dressing_path.run import sign_test

GOAL = 0.6


def main(path, a='adaptive up far', b='ML up fit'):
    with open(path) as f:
        rows = list(csv.DictReader(f))
    good = lambda r: int(not r['error'] and float(r['up_end']) >= GOAL and float(r['peak_n']) <= float(r['limit_n']))         # noqa: E731
    over = lambda r: int(not r['error'] and float(r['peak_n']) > float(r['limit_n']))                                        # noqa: E731
    easy = lambda r: int(r['dressed'] == '1' and float(r['peak_n']) <= float(r['limit_n']))                                  # noqa: E731
    who, poses = list(dict.fromkeys(r['who'] for r in rows)), list(dict.fromkeys(r['elbow'] + '/' + r['shoulder'] for r in rows))
    poses.sort(key=lambda p: [int(x) for x in p.split('/')])
    get = lambda w, p=None: {(r['robot'], r['elbow'] + '/' + r['shoulder'], r['person']): r for r in rows if r['who'] == w and p in (None, r['elbow'] + '/' + r['shoulder'])}  # noqa: E731
    med = lambda c, k: np.median([float(r[k]) for r in c.values() if not r['error']])                                        # noqa: E731
    print('| elbow/raised | runs | ' + ' | '.join('%s: **up and within limit**, share up, median peak N' % w for w in who) + ' |\n|---|---:|' + '---:|' * len(who))
    for p in poses + [None]:
        c = [get(w, p) for w in who]
        print('| %s | %d | ' % (p or 'all', len(c[0])) + ' | '.join('**%d**, %.0f %%, %.1f' % (sum(map(good, x.values())), 100 * med(x, 'up_end'), med(x, 'peak_n')) for x in c) + ' |')
    c = {w: get(w) for w in who}
    print("the benchmark's own rule, within the limit: " + ', '.join('%s %d' % (w, sum(map(easy, x.values()))) for w, x in c.items()))
    print('per robot: ' + '; '.join('%s %s' % (r, ' '.join('%s %d' % (w, sum(good(v) for k, v in x.items() if k[0] == r)) for w, x in c.items())) for r in sorted({k[0] for k in c[a]})))
    print('no start pose: %d' % sum(bool(r['error']) for r in c[a].values()))
    assert set(c[a]) == set(c[b])
    tot = lambda x: {s: sum(good(r) for k, r in x.items() if k[2] == s) for s in {k[2] for k in x}}                          # noqa: E731
    x, y = tot(c[a]), tot(c[b])
    up, down, n = sum(y[s] > x[s] for s in x), sum(y[s] < x[s] for s in x), len(c[a])
    p = sign_test(up, down)
    say = lambda ok: 'pass' if ok else 'MISSED'                                                                              # noqa: E731
    print('mark 1: %d against %d of %d; people better %d, worse %d, p = %.2g: %s' % (sum(y.values()), sum(x.values()), n, up, down, p, say(p < 0.01 and up > down)))
    print('mark 2: %.1f %% of the runs reach the goal: %s' % (100 * sum(y.values()) / n, say(sum(y.values()) >= 0.7 * n)))
    d = {q: sum(map(good, get(b, q).values())) - sum(map(good, get(a, q).values())) for q in poses}
    print('mark 3: difference per pose %s: %s' % (d, say(min(d.values()) >= -10)))
    print('mark 4: runs above the limit %d against %d: %s' % (sum(map(over, c[b].values())), sum(map(over, c[a].values())), say(sum(map(over, c[b].values())) <= sum(map(over, c[a].values())))))


if __name__ == '__main__':
    main(*sys.argv[1:])
