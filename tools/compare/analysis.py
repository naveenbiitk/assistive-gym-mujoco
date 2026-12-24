"""The final analysis, written before the final test (cards 389, 414): the main table and the questions of the plan.

    python -m tools.compare.analysis --plan tools/compare/final_plan.json --rows "final/*.csv"

One person counts once: the towel's three places of a person are added up. The test between two methods is exact: every person's difference could as well have had the other sign (with one run a person
this is the sign test). The p values of the questions of one body are taken together by Holm's rule, at 10 N. Differences are given in points with a 95 % interval over the persons.
A person whose sleeve was not on at the start counts for no method. No starting posture, or a method that crashed: a miss, and never counted as pressed (such a row carries 99 N as a placeholder).
"""
import argparse
import csv
import glob
import json
import math
from collections import Counter, defaultdict

LIMITS = (('good', 10), ('good15', 15))


def signs(d):
    """Exact two-sided p of the sum of ``d`` when every sign could be the other one."""
    d, sums = [x for x in d if x], Counter({0: 1})
    for x in d:
        new = Counter()
        for s, n in sums.items():
            new[s + x] += n
            new[s - x] += n
        sums = new
    return sum(n for s, n in sums.items() if abs(s) >= abs(sum(d))) / 2 ** len(d)


def holm(p):
    """Every p value corrected for their number."""
    out, most = {}, 0.0
    for i, k in enumerate(sorted(p, key=p.get)):
        most = max(most, min(1.0, (len(p) - i) * p[k]))
        out[k] = most
    return out


def persons(rows, column):
    """{method: {person: (good, runs)}}."""
    G = defaultdict(lambda: defaultdict(lambda: [0, 0]))
    for r in rows:
        g = G[r['method']][int(r['person'])]
        g[0] += int(r[column])
        g[1] += 1
    return G


def pair(G, a, b):
    """a against b on the same persons: points, their 95 % interval, how many persons each was better for, exact p."""
    assert set(G[a]) == set(G[b]) and all(G[a][p][1] == G[b][p][1] for p in G[a]), 'not the same persons: %s, %s' % (a, b)
    d, runs = [G[a][p][0] - G[b][p][0] for p in G[a]], [G[a][p][1] for p in G[a]]
    x, m = [100 * u / v for u, v in zip(d, runs)], 100 * sum(d) / sum(runs)
    half = 1.96 * math.sqrt(sum((v - m) ** 2 for v in x) / (len(x) - 1) / len(x))
    return dict(points=m, low=m - half, high=m + half, better=sum(v > 0 for v in d), worse=sum(v < 0 for v in d), p=signs(d))


def word(p10, at10, at15):
    """What the paper may say, fixed on card 414."""
    if at10['low'] >= -5 and at10['high'] <= 5 and p10 >= 0.05:
        return 'as good as'
    if p10 >= 0.05:
        return 'not shown'
    lead, there = (at10['points'], at15['points']) if at10['points'] > 0 else (-at10['points'], -at15['points'])
    name = 'better' if at10['points'] > 0 else 'worse'
    return name if there > 0 and not (there <= 5 < lead) else ('gentler, not better' if name == 'better' else 'less gentle, not worse')


def started(rows):
    """Without the persons whose sleeve was not on at the start. It must be the same persons for every method."""
    out = defaultdict(set)
    for r in rows:
        out[r['method']].add(int(r['person'])) if r['start'] else out[r['method']]
    some = list(out.values())
    assert all(x == some[0] for x in some), 'the sleeve was on at the start for some methods and not for others: ' + str({m: len(x) for m, x in out.items()})
    return [r for r in rows if int(r['person']) not in some[0]], len(some[0])


def table(rows, methods):
    lines = ['| Method | 10 N | 15 N | over 10 N | over 15 N | no start or crash |', '|---|---|---|---|---|---|']
    for m in methods:
        S = [r for r in rows if r['method'] == m]
        if not S:
            lines.append('| %s | not made | | | | |' % m.replace('|', ', '))
            continue
        ran = [float(r['peak_n'] or 0) for r in S if not r['error']]
        rate = ['%.0f %% (%d of %d)' % (100 * n / len(S), n, len(S)) for n in (sum(int(r[c]) for r in S) for c, _ in LIMITS)]
        lines.append('| %s | %s | %s | %d | %d | %d |' % (m.replace('|', ', '), *rate, *(sum(f > most for f in ran) for _, most in LIMITS), len(S) - len(ran)))
    return lines


def clasp(rows, methods):
    """The bib: is its magnet still shut at the end? Beside the rule of the task, which asks for what is covered."""
    lines = []
    for m in methods:
        S = [json.loads(r['raw'] or '{}').get('magnet') for r in rows if r['method'] == m and not r['error']]
        known = [float(x) for x in S if x is not None]
        lines.append('- %s: %s' % (m.replace('|', ', '), 'not measured' if not known else 'shut at the end for %.0f %% (%d of %d)%s' % (100 * sum(x == 2 for x in known) / len(known), sum(x == 2 for x in known), len(known), ', %d not measured' % (len(S) - len(known)) if len(known) < len(S) else '')))
    return lines


def report(plan, rows):
    """The text of the result. ``rows``: {part: its rows}."""
    out, asked = [], defaultdict(dict)
    for name, part in plan['parts'].items():
        R = rows.get(name)
        out += ['', '## ' + name, '']
        if not R:
            out.append('not made')
            continue
        R, left = started(R)
        out += table(R, part['methods'])
        if left:
            out += ['', 'The sleeve of %d people was not on at the start; they count for no method.' % left]
        if part['task'] == 'bib':
            out += ['', 'The magnet behind the neck:', *clasp(R, part['methods'])]
        at = {c: persons(R, c) for c, _ in LIMITS}
        for a, b in part.get('questions', []):
            asked[part.get('sizes', 'usual')][name, a, b] = [pair(at[c], a, b) for c, _ in LIMITS]
    for size, Q in asked.items():
        p = holm({k: v[0]['p'] for k, v in Q.items()})
        out += ['', '## The questions, body: %s (%d p values together, Holm)' % (size, len(p)), '', '| Part | Is this | against | points at 10 N | better / worse | p | p after Holm | points at 15 N | |', '|---|---|---|---|---|---|---|---|---|']
        for (name, a, b), (x, y) in Q.items():
            out.append('| %s | %s | %s | %+.1f [%+.1f, %+.1f] | %d / %d | %.2g | %.2g | %+.1f [%+.1f, %+.1f] | **%s** |' % (name, a.replace('|', ', '), b.replace('|', ', '), x['points'], x['low'], x['high'], x['better'], x['worse'], x['p'], p[name, a, b], y['points'], y['low'], y['high'], word(p[name, a, b], x, y)))
    return '\n'.join(out)


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('--plan', required=True)
    a.add_argument('--rows', required=True, help='files made with --plan; their notes say which part they are')
    a = a.parse_args()
    from tools.compare import plan as fixed
    with open(a.plan) as f:
        plan = json.load(f)
    rows = {}
    for path in sorted(glob.glob(a.rows)):
        with open(path + '.txt') as f:
            note = json.load(f)[-1]
        assert note['plan'] == fixed.sha(a.plan), path + ' was made with another plan'
        name = next(k for k, v in plan['parts'].items() if (v['task'], v.get('sizes', 'usual'), ';'.join(v['methods'])) == (note['task'], note['sizes'], note['methods']))
        assert name not in rows, 'two files of ' + name
        rows[name] = fixed.rows_of(path)
    print(report(plan, rows))


if __name__ == '__main__':
    main()
