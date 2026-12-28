"""One table of all methods in one scene, and the same people in the scene before it (cards 513, 517, 518, 522).

    python -m tools.new_scene.table --before coarse.csv --after fine_a.csv fine_b.csv

Reads rows of tools/fair/through_arm.py. Every file group must be one scene: one contact label, one step, every run once, no errors; otherwise it stops. A person whose sleeve was not on at the start
(``start``) in either scene counts in neither. The trainings of one kind of method are taken together (a person's share of good runs). Differences are points with a 95 % interval over the people.
"""
import argparse
import csv
import statistics
from collections import Counter

from tools.compare.analysis import join, pair, persons

KINDS = (('Our script', ('way',)), ('Gentler script', ('softly',)), ('Simple controller', ('follows',)), ('PPO', ('rl=',)), ('Copies', ('copy',)), ('Diffusion Policy', ('diffusion',)))


def kind(method):
    for name, starts in KINDS:
        if method.startswith(starts):
            return name
    return method


def read(files):
    rows = [r for f in files for r in csv.DictReader(open(f))]
    scenes = {(r['contact'], r['step']) for r in rows}
    if len(scenes) != 1:
        raise SystemExit('not one scene: %s' % sorted(scenes))
    twice = [k for k, n in Counter((r['person'], r['method']) for r in rows).items() if n > 1]
    if twice:
        raise SystemExit('runs that are there twice: %s' % twice[:3])
    bad = [r for r in rows if r['error']]
    if bad:
        raise SystemExit('%d runs with an error, the first: %s' % (len(bad), bad[0]['error'][:200]))
    return rows


def shares(rows, column):
    G = persons([dict(r, **{column: r[column] or 0}) for r in rows], column)
    groups = {}
    for m in G:
        groups.setdefault(kind(m), []).append(m)
    return join(G, groups), groups


def said(g):
    good, runs = (sum(v[i] for v in g.values()) for i in (0, 1))
    return '%.0f %% (%d of %d)' % (100 * good / runs, good, runs)


def change(G, a, b):
    d = pair(G, a, b)
    return '%+.0f (%.0f to %.0f)' % (d['points'], d['low'], d['high'])


def table(after, before=None, script='Our script'):
    """The lines of the table, for people that have the sleeve on in both scenes."""
    both = [after] + ([before] if before else [])
    off = {r['person'] for rows in both for r in rows if r['start']}
    people = set.intersection(*({r['person'] for r in rows} for rows in both)) - off
    both = [[r for r in rows if r['person'] in people] for rows in both]
    out = ['%d people%s, scene: %s, %s s' % (len(people), ' (%d without the sleeve on at the start left out)' % len(off) if off else '', after[0]['contact'], after[0]['step'])]
    if before:
        out.append('before: %s, %s s' % (before[0]['contact'], before[0]['step']))
    out += ['', '| Method | limit | before | now | change | against %s |' % script.lower(), '|---|---|---:|---:|---:|---:|']
    for column, limit in (('good', '10 N'), ('good15', '15 N')):
        G = [shares(rows, column) for rows in both]
        now, groups = G[0]
        for name in [k for k, _ in KINDS if k in groups]:
            was = G[1][0].get(name) if before else None
            out.append('| %s | %s | %s | %s | %s | %s |' % (name, limit, said(was) if was else '', said(now[name]), change({'now': now[name], 'was': was}, 'now', 'was') if was else '',
                                                           change(now, name, script) if name != script and script in now else ''))
    out += ['', '| Method | sleeve done, but over 10 N | not done | middle hardest press | hardest | each training at 10 N |', '|---|---:|---:|---:|---:|---|']
    rows = both[0]
    for name in [k for k, _ in KINDS if any(kind(r['method']) == k for r in rows)]:
        R = [r for r in rows if kind(r['method']) == name]
        press = [float(r['peak_n']) for r in R]
        over = sum(not int(r['good']) and float(r['peak_n']) > 10 and int(done(r)) for r in R)
        out.append('| %s | %d | %d of %d | %.1f N | %.0f N | %s |' % (name, over, sum(not done(r) for r in R), len(R), statistics.median(press), max(press),
                                                                     ', '.join(str(sum(int(r['good']) for r in R if r['method'] == m)) for m in sorted({r['method'] for r in R}))))
    return out


def done(r):
    """Sleeve on: at least 0.6 of the arm covered."""
    return float(r['up'] or 0) >= .6


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--after', nargs='+', required=True)
    p.add_argument('--before', nargs='+')
    p.add_argument('--script', default='Our script')
    a = p.parse_args()
    print('\n'.join(table(read(a.after), read(a.before) if a.before else None, a.script)))
