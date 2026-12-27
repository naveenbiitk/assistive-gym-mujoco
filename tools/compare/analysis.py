"""The final analysis, written before the final test (cards 389, 414): the main table and the questions of the plan.

    python -m tools.compare.analysis --plan tools/compare/final_plan.json --rows "final/*.csv"

One person counts once: the towel's three places of a person are added up. The test between two methods is exact: every person's difference could as well have had the other sign (with one run a person
this is the sign test). With three runs against one it is not exact, because the size of a difference then goes with its sign; for 300 persons it still finds a difference
that is not there in 4.3 to 5.6 % of all cases at 5 %, and in 0.6 to 0.8 % at 0.05/7 (simulated, tools/fair/three_against_one.py). Networks that were trained several times (``together`` in the plan) are judged as one method: a person's share of good runs over all trainings, against the other method on the same
person; each training stands beside it by itself. This says something about these trainings, not about how much another one would differ. The p values of the plan's questions are taken together by Holm's rule, at 10 N; all other methods stand beside the part's script with their interval and without a verdict. Differences are given in points with a 95 % interval over the persons (approximate: normal).
A person whose sleeve was not on at the start counts for no method. No starting posture, or a method that crashed: a miss; it counts as pressed only with a force that was measured (99 N is a placeholder).
It reads only the whole test: every part of the frozen plan, every run once, one commit and one machine. ``--practice`` reads what is there, and says so.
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


def join(G, groups):
    """The trainings of one method as one more method: a person's good runs and runs of all of them. ``groups``: {name: its methods}; a group that is not whole is left out."""
    for name, members in groups.items():
        if all(m in G for m in members):
            assert all(set(G[m]) == set(G[members[0]]) for m in members), 'not the same persons: ' + name
            G[name] = {p: [sum(G[m][p][i] for m in members) for i in (0, 1)] for p in G[members[0]]}
    return G


def pair(G, a, b):
    """a against b on the same persons: points, their 95 % interval, how many persons each was better for, exact p. ``a`` may have more runs a person than ``b`` (three trainings against one script), the same number of times for everybody."""
    assert set(G[a]) == set(G[b]) and len({G[a][p][1] / G[b][p][1] for p in G[a]}) <= 1, 'not the same persons: %s, %s' % (a, b)
    d, runs, x = [], [], []
    for p in G[a]:
        (good, n), (other, k) = G[a][p], G[b][p]
        shared = math.gcd(n, k)
        d.append((good * k - other * n) // shared)                      # whole numbers: with as many runs on both sides the difference of the good ones
        runs.append(n * k // shared)
        x.append(100 * (good / n - other / k))
    m = 100 * sum(d) / sum(runs)                                        # from whole numbers: a lead of exactly 5 points must not come out as 4.9999 (found by Codex)
    half = 1.96 * math.sqrt(sum((v - m) ** 2 for v in x) / (len(x) - 1) / len(x)) if len(x) > 1 else math.inf      # one person says nothing about the others
    return dict(points=m, low=m - half, high=m + half, better=sum(v > 0 for v in d), worse=sum(v < 0 for v in d), p=signs(d))


def word(p10, at10, at15):
    """What the paper may say, fixed on card 414."""
    if at10['low'] >= -5 and at10['high'] <= 5 and p10 >= 0.05:
        return 'as good as'
    if p10 >= 0.05:
        return 'not shown'
    lead, there = (at10['points'], at15['points']) if at10['points'] > 0 else (-at10['points'], -at15['points'])
    if lead < 5:
        return 'under 5 points, not claimed'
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


def pressed(r, most):
    n = float(r['peak_n'] or 0)
    return n > most and not (r['error'] and n == 99)


def table(rows, methods, groups={}):
    lines = ['| Method | 10 N | 15 N | over 10 N | over 15 N | no start or crash |', '|---|---|---|---|---|---|']
    for m in [*methods, *groups]:
        S = [r for r in rows if r['method'] in groups.get(m, [m])]
        if not S or not {*groups.get(m, [m])} <= {r['method'] for r in S}:
            lines.append('| %s | not made | | | | |' % m.replace('|', ', '))
            continue
        rate = ['%.0f %% (%d of %d)' % (100 * n / len(S), n, len(S)) for n in (sum(int(r[c]) for r in S) for c, _ in LIMITS)]
        lines.append('| %s | %s | %s | %d | %d | %d |' % (m.replace('|', ', '), *rate, *(sum(pressed(r, most) for r in S) for _, most in LIMITS), sum(bool(r['error']) for r in S)))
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
        groups = part.get('together', {})
        out += table(R, part['methods'], groups)
        if left:
            out += ['', 'The sleeve of %d people was not on at the start; they count for no method.' % left]
        if part['task'] == 'bib':
            out += ['', 'The magnet behind the neck:', *clasp(R, part['methods'])]
        at = {c: join(persons(R, c), groups) for c, _ in LIMITS}
        if part.get('against') in at['good']:
            out += ['', 'Against %s, in points, with the 95 %% interval; no verdict:' % part['against'].replace('|', ', ')]
            for m in [*part['methods'], *groups]:
                if m != part['against'] and m in at['good']:
                    x, y = (pair(at[c], m, part['against']) for c, _ in LIMITS)
                    out.append('- %s: 10 N %+.1f [%+.1f, %+.1f], 15 N %+.1f [%+.1f, %+.1f]' % (m.replace('|', ', '), x['points'], x['low'], x['high'], y['points'], y['low'], y['high']))
        for a, b in part.get('questions', []):
            asked[part.get('sizes', 'usual')][name, a, b] = [pair(at[c], a, b) for c, _ in LIMITS]
    for size, Q in asked.items():
        p = holm({k: v[0]['p'] for k, v in Q.items()})
        out += ['', '## The questions, body: %s (%d p values together, Holm)' % (size, len(p)), '', '| Part | Is this | against | points at 10 N | better / worse | p | p after Holm | points at 15 N | |', '|---|---|---|---|---|---|---|---|---|']
        for (name, a, b), (x, y) in Q.items():
            out.append('| %s | %s | %s | %+.1f [%+.1f, %+.1f] | %d / %d | %.2g | %.2g | %+.1f [%+.1f, %+.1f] | **%s** |' % (name, a.replace('|', ', '), b.replace('|', ', '), x['points'], x['low'], x['high'], x['better'], x['worse'], x['p'], p[name, a, b], y['points'], y['low'], y['high'], word(p[name, a, b], x, y)))
    return '\n'.join(out)


def load(path, files, practice=False):
    """(plan, {part: its rows}). Without ``practice`` anything that is not the whole test of the frozen plan is refused."""
    from tools.compare import plan as fixed
    from tools.compare.run import jobs_of, key_of
    with open(path) as f:
        plan = json.load(f)
    rows, first = {}, None
    for x in sorted(files):
        with open(x + '.txt') as f:
            notes = json.load(f)
        fixed.need(notes and all(n[k] == notes[0][k] for n in notes for k in fixed.SAME), x + ' was made in pieces that do not fit together')
        note = notes[0]
        fixed.need(note['plan'] == fixed.sha(path), x + ' was made with another plan')
        name = next(k for k, v in plan['parts'].items() if (v['task'], v.get('sizes', 'usual'), ';'.join(v['methods'])) == (note['task'], note['sizes'], note['methods']))
        fixed.need(name not in rows, 'two files of ' + name)
        first, R = first or note, fixed.rows_of(x)
        other = [k for k in ('commit', 'machine', 'mujoco', 'friction', 'people') if note[k] != first[k]]
        fixed.need(not other, '%s was made with another %s than the first file' % (x, ', '.join(other)))
        if not practice:
            fixed.need(note['people'] == plan['people'] and not any(n['not_as_the_comparison'] for n in notes), x + ' is a practice, not the test')
        lo, hi = map(int, note['people'].split('-'))
        jobs = [j for some in jobs_of(note['task'], plan['parts'][name]['methods'], range(lo, hi + 1)) for j in some]
        on = note['task'] == 'sleeve on'
        expected = {key_of(note['task'], j[2 if on else 3], '' if on else j[2], j[-1]): j[:2] if on else (j[1], j[2]) for j in jobs}
        fixed.whole(R, note, expected, lambda r: key_of(r['task'], r['method'], r['cond'], r['person']), not practice)
        rows[name] = R
    if not practice:
        fixed.need(plan.get('frozen'), 'the plan is a draft')
        fixed.need(set(rows) == set(plan['parts']), 'parts missing: ' + ', '.join(sorted(set(plan['parts']) - set(rows))))
    return plan, rows


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('--plan', required=True)
    a.add_argument('--rows', required=True, help='files made with --plan; their notes say which part they are')
    a.add_argument('--practice', action='store_true', help='used people, or not all parts yet')
    a = a.parse_args()
    plan, rows = load(a.plan, glob.glob(a.rows), a.practice)
    if a.practice:
        print('**Practice, not the test.**')
    print(report(plan, rows))


if __name__ == '__main__':
    main()
