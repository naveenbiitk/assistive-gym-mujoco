"""Tables of card 505 from the rows of base_run.py:   python -m tools.dressing_path.base_table SCAN.jsonl ... -- ROWS.csv ...

Pairs: the same person, method, body and skin with the base as today (``old``) and with the check (``clear``). Weighted: the people whose base stays run as today, so the rate over all is the rate of the sample of them
and of everybody moved, each with its share of the people looked at.
"""
import csv
import json
import sys

import numpy as np

SAME = ('up', 'peak_n', 'robot_n', 'cloth_n', 'good', 'pair')


def number(x):
    return float(x) if x not in ('', None) else 0.0


def pressed(r, by='robot_n'):
    return not r['error'] and number(r[by]) > 10


def name(m):
    return 'our script' if m.startswith('way') else 'simple controller' if m.startswith('follows') else {'rl': 'PPO', 'copy': 'plain copying', 'diffusion': 'Diffusion Policy'}.get(m.partition('=')[0], m)


def read(paths):
    T = {}
    for p in paths:
        with open(p) as f:
            for r in csv.DictReader(f):
                T.setdefault((r['sizes'], r['skin'], name(r['method']), r['method'], int(r['person'])), {})[r['version']] = r
    return T


def interval(T, key, a='old', b='clear', draws=4000):
    """95 % interval of the difference b - a (points), whole people drawn."""
    P = {}
    for k, v in T.items():
        P.setdefault(k[-1], []).append(int(v[b][key]) - int(v[a][key]))
    d, n = np.array([sum(x) for x in P.values()]), np.array([len(x) for x in P.values()])
    i = np.random.default_rng(505).integers(0, len(d), (draws, len(d)))
    return np.percentile(100 * d[i].sum(1) / n[i].sum(1), (2.5, 97.5)) if len(d) else (0, 0)


def line(title, T, versions=('old', 'clear')):
    T = {k: v for k, v in T.items() if all(x in v for x in versions)}
    if not T:
        return
    a, b = versions[0], versions[-1]
    out = ['%-34s %4d runs %3d people' % (title, len(T), len({k[-1] for k in T}))]
    for key, n in (('good', 10), ('good15', 15)):
        lo, hi = interval(T, key, a, b)
        out.append('%d N: %s (%+.1f, %.1f to %.1f; %d better %d worse)' % (n, ' -> '.join(str(sum(int(v[x][key]) for v in T.values())) for x in versions), 100 * np.mean([int(v[b][key]) - int(v[a][key]) for v in T.values()]),
                                                                          lo, hi, sum(int(v[b][key]) > int(v[a][key]) for v in T.values()), sum(int(v[b][key]) < int(v[a][key]) for v in T.values())))
    for by, w in (('foot_n', 'foot'), ('robot_n', 'robot')):
        out.append('%s > 10 N: %s (people %s, most %s)' % (w, ' -> '.join(str(sum(pressed(v[x], by) for v in T.values())) for x in versions),
                                                          ' -> '.join(str(len({k[-1] for k, v in T.items() if pressed(v[x], by)})) for x in versions), ' -> '.join('%.0f' % max(number(v[x][by]) for v in T.values()) for x in versions)))
    print(' | '.join(out))


def groups(title, T, versions=('old', 'clear')):
    line(title, T, versions)
    for s in sorted({k[0] for k in T}, reverse=True):
        line('  ' + s, {k: v for k, v in T.items() if k[0] == s}, versions)
    for m in dict.fromkeys(k[2] for k in sorted(T, key=lambda k: k[3], reverse=True)):
        line('  ' + m, {k: v for k, v in T.items() if k[2] == m}, versions)
        for s in sorted({k[0] for k in T}, reverse=True):
            line('    %s, %s' % (m, s), {k: v for k, v in T.items() if k[2] == m and k[0] == s}, versions)


def main(scans, paths):
    T, S = read(paths), {}
    for p in scans:
        with open(p) as f:
            for x in f:
                r = json.loads(x)
                S[r['sizes'], r['person']] = r
    for s in sorted({k[0] for k in S}, reverse=True):
        A = [r for k, r in S.items() if k[0] == s]
        M = [r for r in A if r.get('base_moved')]
        print('%s: %d people looked at, %d moved (%.1f %%), %d without a place, %d without a start; moved by %s cm, ways %s' % (s, len(A), len(M), 100 * len(M) / len(A), sum(r.get('base_way') == 'none found' for r in A),
              sum(bool(r['error']) for r in A), '%.0f to %.0f' % (min(r['base_moved'] for r in M), max(r['base_moved'] for r in M)) if M else '-', {w: sum(r['base_way'] == w for r in M) for w in {r['base_way'] for r in M}}))
        M = [r for r in M if 'behind_new' in r and 'behind_old' in r]
        if M:
            print('   the hand falls behind the script\'s path by at most (cm), median and largest: today %.1f, %.1f; new place %.1f, %.1f; links nearest the person, median: %.1f, %.1f' % (
                *(f([r[k] for r in M]) for k in ('behind_old', 'behind_new') for f in (np.median, max)), *(np.median([r[k] for r in M]) for k in ('near_old', 'near_new'))))
    moved = {k for k, r in S.items() if r.get('base_moved')}
    if S:
        stay = {k: v for k, v in T.items() if (k[0], k[-1]) not in moved}
        T = {k: v for k, v in T.items() if (k[0], k[-1]) in moved}
        same = [all(v['old'][x] == v['clear'][x] for x in SAME) for v in stay.values() if 'old' in v and 'clear' in v]
        print('whose base stays, run both ways: %d of %d identical' % (sum(same), len(same)))
        O = {k: v['old'] for k, v in stay.items() if 'old' in v}
        for s in sorted({k[0] for k in O}, reverse=True):
            x = [r for k, r in O.items() if k[0] == s]
            print('  %s, base stays: %d runs, good %d and %d, foot > 10 N %d, robot > 10 N %d' % (s, len(x), sum(int(r['good']) for r in x), sum(int(r['good15']) for r in x), sum(pressed(r, 'foot_n') for r in x), sum(pressed(r) for r in x)))
    groups('moved', T)
    if any('aside' in v for v in T.values()):
        groups('moved, with the control', T, ('old', 'aside', 'clear'))
    print('one by one')
    for k, v in sorted(T.items()):
        if 'old' in v and 'clear' in v and (pressed(v['old']) or pressed(v['clear']) or v['old']['good'] != v['clear']['good']):
            print('  ', k[0], k[-1], v['old']['robot'], v['old']['cond'], k[1], k[2], '| room %s, %s cm %s |' % tuple(v['clear'][x] for x in ('base_room', 'base_moved', 'base_way')),
                  ' -> '.join('%s N robot (%s) %s N all, up %s, good %s %s %s' % (v[x]['robot_n'], v[x]['pair'], v[x]['peak_n'], v[x]['up'], v[x]['good'], v[x]['good15'], v[x]['error']) for x in ('old', 'clear')))


if __name__ == '__main__':
    i = sys.argv.index('--')
    main(sys.argv[1:i], sys.argv[i + 1:])
