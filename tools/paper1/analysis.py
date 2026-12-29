"""The first paper's analysis (hub card 531; section 4 of the wiki page Paper-1-Locked-Plan). Written on the rehearsal, before anybody has run the final test. Nothing is simulated.

    python -m tools.paper1.join --stage final --out JOINED FOLDER1 FOLDER2 ...
    python -m tools.paper1.analysis --stage final --commit <the approved commit> --joined JOINED --out RESULT.md

The seven questions, the interval of a difference, the exact test, Holm's rule and the words are those of ``tools/compare/analysis.py`` (cards 389, 414), unchanged. This file gives them the plan of ``table.py`` instead of the old
draft, and puts beside them what the plan asks for: every training by itself, how often the task was finished whatever the force, how often the force was too high, who was left out with the size of the arm, and, where a part was
shared between kinds of machines, the differences on each of them.
It refuses (exit code 3): a part or a row missing or twice, a row that is not planned or carries another method's letter, robot or place, another stage, people, commit, table, MuJoCo, network, body, step or switch, a row without its own
settings record, a force, a posture or a person that the row's raw measurements give otherwise, somebody left out without the reason that the plan has for it, and a verdict that does not come out again from the raw measurements.
"""
import argparse
import contextlib
import csv
import json
import math
import os

from tools.compare import analysis, plan as fixed
from tools.paper1 import check, run, table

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


BODY = {'usual': 'tubes', 'real': 'real, measured chest'}                   # as the runner writes it into every row; bib, blanket and towel have the body with real legs also in the usual size


def body_of(part):
    task, body = table.split(part)
    return 'real' if body == 'usual' and not task.startswith('sleeve') else BODY[body]


@contextlib.contextmanager
def switched(part):
    """The table's switches for a while: the plan's own rules for a start and a body ask for them."""
    before = {k: v for k, v in os.environ.items() if k.startswith('ASSISTIVE_')}
    for k in before:
        del os.environ[k]
    os.environ.update({k: v for k, v in table.switches(part).items() if v is not None})
    try:
        yield
    finally:
        for k in [k for k in os.environ if k.startswith('ASSISTIVE_')]:
            del os.environ[k]
        os.environ.update(before)


def odd(part, r):
    """What in this row contradicts the plan or the row's own raw measurements; empty if nothing does."""
    from tools.compare import sizes
    from tools.sleeve_off import room
    (task, body), sleeve = table.split(part), part.startswith('sleeve')
    x, num = json.loads(r['raw'] or '{}'), lambda v: None if v in ('', None) else float(v)
    out = ['%s is %s' % (k, r[k]) for k, want in (('body', body_of(part)), ('sizes', body), ('step', table.switches(part)['ASSISTIVE_STEP']), ('more', '')) if r[k] != want]
    if r['impairment'] not in (('none',) if sleeve and not r['error'] else ('none', '')):
        out.append('impairment is ' + r['impairment'])
    place = {'bib': 'posture', 'towel': 'target', 'sleeve off': 'arm'}.get(task) or ('pose' if 'pose' in x else 'posture')
    for k, raw in (('person', 'person'), ('gender', 'gender'), ('robot', 'robot'), ('cond', None if task == 'sleeve on' else place)):
        if raw in x and r[k] and str(x[raw]) != r[k]:
            out.append('%s is %s, measured with %s' % (k, r[k], x[raw]))
    if r['gender'] or not r['error']:                                      # the measured body of this person, once more from the tables; the arm that was simulated against it
        want = sizes.about(int(r['person']), r['gender']) if body == 'real' else {}
        out += ['%s is %s, the tables say %s' % (k, r[k], want.get(k, '')) for k in ('percentile', 'arm_cm', 'waist_cm') if num(r[k]) != num(want.get(k, ''))]
        if sleeve and (not r['arm_mm'] or body == 'real' and not sizes.fits(r)):
            out.append('the arm is %s mm thick' % r['arm_mm'])
    if task == 'sleeve off' and x and not r['error']:
        out += ['%s is %s, measured %s' % (k, r[k], x.get(k)) for k in ('prep_n', 'prep_last_n') if num(r[k]) != num(x.get(k))]
    if r['start']:
        rules = room.faults(x) if task == 'sleeve off' and x else None
        if not sleeve or int(r['good']) or int(r['good15']) or r['error'] or not set(r['start'].split(', ')) <= {'no room to the chair', 'no room to the trunk', *(rules or ())} or rules is not None and ', '.join(rules) != r['start'] or task == 'sleeve off' and rules is None:
            out.append('left out for %r, by the plan %s' % (r['start'], rules))
        return out
    if task == 'sleeve off' and not r['error'] and room.faults(x):
        out.append('not left out, but the start has: ' + ', '.join(room.faults(x)))
    if sleeve and r['room_mm'] and any(float(v) < 1000 * table.ROOM[k] for k, v in zip(('chair', 'trunk'), r['room_mm'].split())):
        out.append('not left out, with %s mm of room' % r['room_mm'])
    peak, cloth, robot = (num(r[k]) for k in ('peak_n', 'cloth_n', 'robot_n'))
    if None in (peak, cloth, robot):
        return out + ([] if r['error'] else ['no force'])
    if (not max(cloth, robot) - 1e-6 <= peak <= cloth + robot + 1e-6) if sleeve else peak != cloth:      # in the sleeve tasks both together; in the others the cloth alone, the robot may press more
        out.append('forces %s N in all, cloth %s N, robot %s N' % (peak, cloth, robot))
    for k, raw in (('peak_n', 'off_n'), ('cloth_n', 'off_cloth_n'), ('robot_n', 'off_robot_n')) if task == 'sleeve off' else (('cloth_n', 'cloth_n'), ('robot_n', 'robot_person_n')) if not sleeve else ():
        if raw in x and num(r[k]) != float(x[raw]) or raw not in x and not r['error']:
            out.append('%s is %s N, measured %s N' % (k, r[k], x.get(raw)))
    if sleeve and str(x.get('crossed', r['crossed'])) != r['crossed']:
        out.append('crossed is %s, measured %s' % (r['crossed'], x['crossed']))
    return out


def load(stage, folder, commit):
    """{part: its rows}, or a refusal. ``commit``: the one that Codex and Naveen have approved."""
    rows, sums = {}, check.sha(table.__file__)
    for part in table.PARTS:
        path = os.path.join(folder, run.file_of(stage, part))
        run.need(os.path.exists(path) and os.path.exists(path + '.txt'), 'no joined file of ' + part)
        with open(path + '.txt') as f:
            notes = json.load(f)
        letters = run.methods_for(part)
        nets = {k: table.FILES.get(k) for k in filter(None, map(check.network, letters))}
        run.need(notes, 'an empty note: ' + part)
        switches = {k: v for k, v in table.switches(part).items() if v is not None}
        for n in notes:
            run.need(n['switches'] == switches and n['body'] == body_of(part), part + ' was made with other switches or bodies')
            run.need(n['stage'] == stage and n['part'] == part, '%s: made for %s, %s' % (path, n['stage'], n['part']))
            run.need(n['commit'] == commit and n['table'] == sums, part + ' was made with another commit or table.py')
            run.need(n['mujoco'] == table.MUJOCO and list(n['methods']) == list(letters) and n['files'] == nets, part + ' was made with another MuJoCo, other methods or other networks')
        R, jobs = fixed.rows_of(path), run.planned(part, letters, run.people_for(stage, None))
        keys = [run.key_of(r) for r in R]
        run.need(len(keys) == len(set(keys)), part + ': rows twice')
        run.need(set(keys) == set(jobs), '%s: %d rows missing, %d not planned' % (part, len(set(jobs) - set(keys)), len(set(keys) - set(jobs))))
        run.need({r['commit'] for r in R} == {commit}, part + ': rows of another commit')
        run.records(path, R)
        run.need(not run.other_starts(R), part + ': methods that did not begin from the same state, or were not all left out')
        with switched(part):
            for r in R:
                job, on = jobs[run.key_of(r)], part.startswith('sleeve on')
                asked = (table.split(part)[0], letters[r['method']], *(job[:2] if on else job[1:3] if part.startswith('sleeve') else ('', job[2] or r['cond'])))
                run.need(r['part'] == part and (r['task'], r['letter'], r['robot'], r['cond']) == asked, '%s: the row %s says it is %s' % (part, run.key_of(r), (r['task'], r['letter'], r['robot'], r['cond'])))
                wrong = odd(part, r)
                run.need(not wrong, '%s: the row %s does not agree with itself: %s' % (part, run.key_of(r), '; '.join(wrong)))
                done, peak = finished(r) if not r['start'] else (False, 0)
                again = tuple(int(done and peak <= most) for most in table.LIMITS)
                run.need(again == (int(r['good']), int(r['good15'])), '%s: the verdict of %s does not come out again: %s' % (part, run.key_of(r), again))
        rows[part] = R
    return rows


def around(r):
    """The upper arm, cm round: measured where the body has a US size, else from the thickness of the simulated one."""
    return float(r['arm_cm']) if r.get('arm_cm') else 0.2 * math.pi * float(r['arm_mm']) if r['arm_mm'] else None


def counts(rows, sleeve):
    """The cells of the second kind of table: finished, too much force, how runs ended early, grips and crossings."""
    ends = sum(r['error'].startswith(TASK_ENDS) for r in rows)
    more = ([sum(bool(r['never_held']) for r in rows)] if sleeve == 'off' else ['–']) + ([sum(int(r['crossed'] or 0) > 0 for r in rows)] if sleeve else ['–'])
    return [cell(rows, lambda r: finished(r)[0]), *(sum(analysis.pressed(r, most) for r in rows) for most in table.LIMITS), ends, sum(bool(r['error']) for r in rows) - ends, *more]


def report(stage, rows, commit):
    P, kept, out = plan_of(), {}, []
    for part, R in rows.items():
        kept[part] = analysis.started(R)[0]
    out += ['# The first paper: %s' % ('the final test' if stage == 'final' else 'the rehearsal. It shows that the analysis works; it decides nothing'), '',
            '%d runs, people %d to %d, commit `%s`. In brackets: runs, and the 95 %% interval over people.' % (sum(map(len, rows.values())), *table.BLOCKS[stage], commit), '', '## Good runs, 10 N, then 15 N', '',
            '| Task, body | %s |' % ' | '.join(NAMES.values()), '|---' * (1 + len(NAMES)) + '|']
    for part, R in kept.items():
        at = []
        for k in NAMES:
            S = [r for r in R if r['letter'] == k]
            at.append('–' if not S else '%s<br>%s' % (cell(S, lambda r: r['good']), cell(S, lambda r: r['good15'])))
        out.append('| %s | %s |' % (part, ' | '.join(at)))
    out += ['', '## Every method and every training by itself', '',
            'Force: in the two sleeve tasks what the sleeve and the robot press on the person together; for bib, blanket and towel what the cloth presses (the robot has its own limit there). "Finished": whatever that force was. '
            '"Ended by the task": a robot was stuck or pressed on something, a miss. "Crashed": the program failed, a miss too.']
    for part, R in kept.items():
        S = P['parts'][part]
        out += ['', '### ' + part, '', '| Method | good at 10 N | good at 15 N | finished | force over 10 N | over 15 N | ended by the task | crashed | never held the sleeve | sleeve through the arm |', '|---' * 10 + '|']
        for m, members in [*((m, [m]) for m in S['methods']), *S['together'].items()]:
            some = [r for r in R if r['method'] in members]
            sleeve = part.split()[1].strip(',') if part.startswith('sleeve') else ''
            out.append('| %s | %s |' % (m.replace('|', ', '), ' | '.join(map(str, [cell(some, lambda r: r['good']), cell(some, lambda r: r['good15']), *counts(some, sleeve)]))))
        if S['task'] == 'bib':
            out += ['', 'The magnet behind the neck:', *analysis.clasp(R, S['methods'])]
        at = {c: analysis.join(analysis.persons(R, c), S['together']) for c, _ in analysis.LIMITS}
        out += ['', 'Against our script, in points, with the 95 % interval; no verdict:']
        out += ['- %s: 10 N %s, 15 N %s' % (m.replace('|', ', '), *(points(at[c], m, S['against']) for c, _ in analysis.LIMITS)) for m in [*S['methods'], *S['together']] if m != S['against']]
    out += ['', '## Left out for every method', '']
    for part, R in rows.items():
        why, arm = {r['person']: r for r in R if r['start']}, [x for x in map(around, R) if x]
        out.append('- %s: %s%s' % (part, 'nobody' if not why else '%d of %d: ' % (len(why), len({r['person'] for r in R})) + '; '.join('%s, %s, arm %s cm round, %s N while dressing' % (p, r['start'], '%.1f' % around(r) if around(r) else '?', '%.1f' % float(r['prep_n']) if r['prep_n'] else '?')
                   for p, r in sorted(why.items())), '. The arms of all people: %.1f to %.1f cm round' % (min(arm), max(arm)) if arm else ''))
    out += ['', '## The machines', '']
    for part, R in kept.items():
        on, S = {}, P['parts'][part]
        for r in rows[part]:
            on.setdefault(r['machine'].split(', ', 1)[-1], set()).add(r['person'])
        out.append('- %s: %s' % (part, '; '.join('%d people on %s' % (len(p), m) for m, p in sorted(on.items()))))
        for m, people in sorted(on.items()) if len(on) > 1 else ():
            G = analysis.join(analysis.persons([r for r in R if r['person'] in people], 'good'), S['together'])
            out += ['  - only %s, 10 N, against our script: %s' % (m, '; '.join('%s %s' % (NAMES[k], points(G, next(x for x in (*S['together'], *S['methods']) if x.startswith(NAMES[k] + ', ') or x == table.METHODS[table.split(part)][k][0]), S['against'])) for k in table.METHODS[table.split(part)] if k != 'S'))]
    asked = analysis.report(P, rows)
    return '\n'.join(out) + '\n' + asked[asked.index('\n## The questions'):] + '\n\nThe intervals of the differences are those of the plan (normal, over people); near 100 points they can reach beyond 100.\n'


def points(G, a, b):
    x = analysis.pair(G, a, b)
    return '%+.1f [%+.1f, %+.1f]' % (x['points'], x['low'], x['high'])


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('--stage', choices=tuple(table.BLOCKS), required=True)
    a.add_argument('--commit', required=True, help='the approved one, 40 letters')
    a.add_argument('--joined', required=True)
    a.add_argument('--out', required=True)
    a = a.parse_args()
    try:
        rows = load(a.stage, a.joined, a.commit)
    except (run.Refused, fixed.NotThePlan, KeyError, ValueError) as x:
        print('REFUSED: %r' % x)
        return 3
    text = report(a.stage, rows, a.commit)
    with open(a.out, 'w') as f:
        f.write(text)
    print('%d runs, written to %s' % (sum(map(len, rows.values())), a.out))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
