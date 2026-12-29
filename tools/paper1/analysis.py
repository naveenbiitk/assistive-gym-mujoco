"""The first paper's analysis (hub card 531; section 4 of the wiki page Paper-1-Locked-Plan). Written on the rehearsal, before anybody has run the final test. Nothing is simulated.

    python -m tools.paper1.join --stage final --out JOINED FOLDER1 FOLDER2 ...
    python -m tools.paper1.analysis --stage final --joined JOINED --out RESULT.md

The seven questions, the interval of a difference, the exact test, Holm's rule and the words are those of ``tools/compare/analysis.py`` (cards 389, 414), unchanged. This file gives them the plan of ``table.py`` instead of the old
draft, and puts beside them what the plan asks for: every training by itself, how often the task was finished whatever the force, and how often the force was too high.
It refuses (exit code 3): a part or a row missing or twice, a row that is not planned, another stage, people, commit or table, and a verdict that does not come out again from the raw measurements.
"""
import argparse
import csv
import json
import math
import os

from tools.compare import analysis, plan as fixed
from tools.paper1 import run, table

NAMES = {'S': 'our script', 'C': 'simple controller', 'P': 'PPO', 'B': 'copying', 'D': 'Diffusion Policy'}
TASK_ENDS = ('stopped: ', 'RuntimeError: stopped: ')                        # the scene ends a run in which a robot is stuck or presses on something: a miss of the method


def plan_of():
    """The plan in the form that ``tools/compare/analysis.py`` reads. The questions: S against C in every task, P against S in both sleeves, on the usual body."""
    parts = {}
    for part in table.PARTS:
        (task, body), all_ = table.split(part), table.METHODS[table.split(part)]
        s, groups = all_['S'][0], {'%s, %d trainings' % (NAMES[k], len(m)): list(m) for k, m in all_.items() if len(m) > 1}
        ask = [] if body != 'usual' else [(s, all_['C'][0])] + [(g, s) for g in groups if g.startswith(NAMES['P'])]
        parts[part] = dict(task=task, sizes=body, methods=[m for some in all_.values() for m in some], together=groups, against=s, questions=ask)
    return dict(parts=parts)


def finished(r):
    """(was the task finished, whatever the cloth pressed; its peak force), from the raw measurements. The other limits of a task (face, neck, robot on the person, on the bed or the chair) belong to finishing it."""
    if r['error']:
        return False, float(r['peak_n'] or 0)
    x, task = json.loads(r['raw']), table.split(r['part'])[0]
    v = lambda k: float(x[k])                                               # noqa: E731
    if task == 'sleeve off':
        return v('rings_left') == 0 and int(r['grips'] or 0) > 0 and int(r['crossed'] or 0) == 0, v('off_n')
    if task == 'sleeve on':
        return float(r['up']) >= table.SCORE[task]['up'] and int(r['crossed'] or 0) == 0, float(r['peak_n'])
    away = max(v('robot_person_n'), v('robots_n')) <= 1
    if task == 'bib':
        return v('cover_min') >= 0.9 and v('face_max') <= 0.02 and v('neck_n') <= 2 and v('robot_chair_n') <= 5 and away, v('cloth_n')
    return v('cover_min' if task == 'blanket' else 'target_min') >= 0.9 and v('head_max') <= 0.1 and v('head_after') <= 0.02 and v('robot_bed_n') <= 5 and away, v('cloth_n')


def share(rows, good):
    """(share of good runs, its 95 % interval) in percent. One person counts once: several runs of a person (trainings, places) are not several people. Wilson's interval, with as many runs as would spread as much as the people do."""
    by = {}
    for r in rows:
        by.setdefault(r['person'], []).append(int(good(r)))
    n, m = len(by), [sum(x) / len(x) for x in by.values()]
    p = sum(m) / n
    spread = sum((x - p) ** 2 for x in m) / (n - 1) / n if n > 1 else 0
    k = min(len(rows), max(n, p * (1 - p) / spread)) if spread else n       # nobody differs: as if every person had one run
    z, half = 1.96, 1.96 * math.sqrt(p * (1 - p) / k + 1.96 ** 2 / (4 * k * k))
    return 100 * p, 100 * max(0, (p + z * z / (2 * k) - half) / (1 + z * z / k)), 100 * min(1, (p + z * z / (2 * k) + half) / (1 + z * z / k))


def cell(rows, good):
    p, lo, hi = share(rows, good)
    return '%.0f %% (%d of %d; %.0f to %.0f)' % (p, sum(int(good(r)) for r in rows), len(rows), lo, hi)


def load(stage, folder):
    """{part: its rows}, or a refusal."""
    rows, first = {}, None
    for part in table.PARTS:
        path = os.path.join(folder, run.file_of(stage, part))
        run.need(os.path.exists(path) and os.path.exists(path + '.txt'), 'no joined file of ' + part)
        with open(path + '.txt') as f:
            notes = json.load(f)
        first = first or notes[0]
        for n in notes:
            run.need(n['stage'] == stage and n['part'] == part, '%s: made for %s, %s' % (path, n['stage'], n['part']))
            run.need((n['commit'], n['table']) == (first['commit'], first['table']), part + ' was made with another commit or table')
        R, jobs = fixed.rows_of(path), run.planned(part, run.methods_for(part), run.people_for(stage, None))
        keys = [run.key_of(r) for r in R]
        run.need(len(keys) == len(set(keys)), part + ': rows twice')
        run.need(set(keys) == set(jobs), '%s: %d rows missing, %d not planned' % (part, len(set(jobs) - set(keys)), len(set(keys) - set(jobs))))
        run.need({r['commit'] for r in R} == {first['commit']}, part + ': rows of another commit')
        for r in R:
            done, peak = finished(r) if not r['start'] else (False, 0)
            again = tuple(int(done and peak <= most) for most in table.LIMITS)
            run.need(again == (int(r['good']), int(r['good15'])), '%s: the verdict of %s does not come out again: %s' % (part, run.key_of(r), again))
        rows[part] = R
    return rows


def report(stage, rows, commit):
    P, out = plan_of(), []
    n = sum(map(len, rows.values()))
    out += ['# The first paper: %s' % ('the final test' if stage == 'final' else 'the rehearsal. It shows that the analysis works; it decides nothing'), '',
            '%d runs, people %d to %d, commit `%s`. In brackets: runs, and the 95 %% interval over people.' % (n, *table.BLOCKS[stage], commit), '', '## Good runs, 10 N, then 15 N', '',
            '| Task, body | %s |' % ' | '.join(NAMES.values()), '|---' * (1 + len(NAMES)) + '|']
    kept = {part: analysis.started(R) for part, R in rows.items()}
    for part, (R, left) in kept.items():
        at = []
        for k in NAMES:
            S = [r for r in R if r['letter'] == k]
            at.append('–' if not S else '%s<br>%s' % (cell(S, lambda r: r['good']), cell(S, lambda r: r['good15'])))
        out.append('| %s | %s |' % (part, ' | '.join(at)))
    out += ['', '## Finished, whatever the force, and why runs were missed', '', '| Task, body | Method | finished | cloth over 10 N | over 15 N | ended by the task | crashed | never held the sleeve | sleeve through the arm |', '|---' * 9 + '|']
    for part, (R, _) in kept.items():
        for k, name in NAMES.items():
            S = [r for r in R if r['letter'] == k]
            if S:
                ends = sum(r['error'].startswith(TASK_ENDS) for r in S)
                out.append('| %s | %s | %s | %d | %d | %d | %d | %s | %s |' % (part, name, cell(S, lambda r: finished(r)[0]), *(sum(analysis.pressed(r, most) for r in S) for most in table.LIMITS), ends, sum(bool(r['error']) for r in S) - ends,
                                                                               sum(bool(r['never_held']) for r in S) if part.startswith('sleeve off') else '–', sum(int(r['crossed'] or 0) > 0 for r in S) if part.startswith('sleeve') else '–'))
    out += ['', '## Left out for every method, and the machines', '']
    for part, R in rows.items():
        why, on = {r['person']: r['start'] for r in R if r['start']}, {}
        for r in R:
            on.setdefault(r['machine'], set()).add(r['person'])
        out.append('- %s: %s. %s' % (part, 'nobody left out' if not why else '%d left out: %s' % (len(why), '; '.join('%s %s' % x for x in sorted(why.items()))), '; '.join('%d people on %s' % (len(p), m) for m, p in sorted(on.items()))))
    return '\n'.join(out) + '\n\n# Every method by itself, and the questions\n' + analysis.report(P, rows) + '\n'


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('--stage', choices=tuple(table.BLOCKS), required=True)
    a.add_argument('--joined', required=True)
    a.add_argument('--out', required=True)
    a = a.parse_args()
    try:
        rows = load(a.stage, a.joined)
    except (run.Refused, fixed.NotThePlan, KeyError, ValueError) as x:
        print('REFUSED: %r' % x)
        return 3
    text = report(a.stage, rows, next(iter(rows.values()))[0]['commit'])
    with open(a.out, 'w') as f:
        f.write(text)
    print('%d runs, written to %s' % (sum(map(len, rows.values())), a.out))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
