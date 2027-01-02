"""The analysis of the next experiments of the first paper (wiki page Paper-1-Next-Experiments, section 5). Written before anybody has run them. Nothing is simulated.

    python -m tools.paper1.join --stage final --out JOINED FOLDER1 FOLDER2 ...
    python -m tools.paper1.analysis --stage final --commit <the approved commit> --joined JOINED --out RESULT.md

The four questions stand in ``table.QUESTIONS``. The interval of a difference, the exact test, Holm's rule (over the four) and the words are those of ``tools/compare/analysis.py``, unchanged, as in the final test. Beside them, without a verdict:
the same differences on the other body, every training, every robot, sleeve off at each method's own end, why runs were no success, and what the bib pressed on head and neck.
It refuses (exit code 3): a part that nobody could take part in, a part or a row missing or twice, a row that is not planned or carries another method's letter, robot or place, another stage, people, commit, table, MuJoCo, network, body, step or switch, a row without its own
settings record, a force, a posture or a person that the row's raw measurements give otherwise, somebody left out without the reason that the plan has for it, a verdict that does not come out again from the raw measurements, and a note of
the 30th second that cannot belong to the run's end.
"""
import argparse
import collections
import contextlib
import csv
import json
import math
import os
import re
import statistics

from tools.compare import analysis, plan as fixed
from tools.paper1 import beside, check, run, table

NAMES = {'S': 'our script', 'C': 'simple controller', 'P': 'PPO', 'M': 'PPO without the force number', 'Y': 'controller that gives way'}
TASK_ENDS = ('stopped: ', 'RuntimeError: stopped: ')                        # the scene ends a run in which a robot is stuck or presses on something: a miss of the method


def plan_of():
    """The plan in the form that ``tools/compare/analysis.py`` reads. Its questions are asked by ``questions`` below."""
    parts = {}
    for part in table.PARTS:
        (task, body), all_ = table.split(part), table.METHODS[table.split(part)]
        s, groups = all_['S'][0], {'%s, %d trainings' % (NAMES[k], len(m)): list(m) for k, m in all_.items() if len(m) > 1}
        parts[part] = dict(task=task, sizes=body, methods=[m for some in all_.values() for m in some], together=groups, against=s, questions=[])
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


def name_of(part, letter):
    """What a letter is called in the joined counts: the method, or all its trainings together."""
    some = table.METHODS[table.split(part)][letter]
    return some[0] if len(some) == 1 else '%s, %d trainings' % (NAMES[letter], len(some))


def both(at):
    """The columns for 10 and for 15 N: 'good' or 'good_30'."""
    return at, at.replace('good', 'good15')


def differences(rows, part, a, b, at, pick=lambda r: True):
    """a minus b at 10 and at 15 N, on the same people. ``rows``: of this part, without who was left out."""
    groups = plan_of()['parts'][part]['together']
    return [analysis.pair(analysis.join(analysis.persons([r for r in rows if pick(r)], c), groups), name_of(part, a), name_of(part, b)) for c in both(at)]


def questions(kept):
    """{name: (at 10 N, at 15 N, p after Holm, the word)} of the plan's four."""
    at = {name: differences(kept[part], part, a, b, c) for name, part, a, b, c in table.QUESTIONS}
    p = analysis.holm({k: x['p'] for k, (x, _) in at.items()})
    return {k: (x, y, p[k], analysis.word(p[k], x, y)) for k, (x, y) in at.items()}


WHY = ('good', 'error', 'through the arm', 'never held', 'done, but over the limit', 'not done, over the limit', 'not done, within the limit')


def why(r, at='good', most=10.0):
    """The one reason why a run is no success at this limit (N); at its end, or (``at='good_30'``) after 300 steps."""
    if int(r[dict(zip(table.LIMITS, both(at)))[most]]):
        return WHY[0]
    sleeve = r['part'].startswith('sleeve')
    if at == 'good_30' and r['steps_30']:                                  # what came later does not count, a crash neither
        done, peak, crossed, grips = int(r['rings_30']) == 0, float(r['peak_30']), int(r['crossed_30']), int(r['grips_30'])
    elif r['error']:
        return WHY[1]
    else:
        peak, crossed, grips = finished(r)[1], int(r['crossed'] or 0), int(r['grips'] or 0)
        done = json.loads(r['raw'])['rings_left'] == 0 if sleeve else finished(r)[0]
    if sleeve and crossed:
        return WHY[2]
    if sleeve and not grips:
        return WHY[3]
    return WHY[4] if done else WHY[5] if peak > most else WHY[6]


def second_30(r):
    """What is wrong with a row's note of the 300th step, from the row itself."""
    went = int(r['steps_done'] or 0)
    if r['start'] or not r['steps_30']:
        out = [] if (r['start'] or r['error']) and r['good_30'] == r['good15_30'] == '0' and not any(r[k] for k in beside.NOTE) else ['no note of step %d' % table.DEADLINE]
        return out + (['the removal made %d steps' % went] if went and (r['start'] or went >= table.DEADLINE) else [])      # an error before step 300 has no note and is no success; nobody who was left out has made a step
    num = {k: float(r[k]) for k in beside.NOTE}
    out = ['%s is %s, which cannot be' % (k, r[k]) for k in beside.impossible(num)]
    out += ['after %d steps there is a note of step %d' % (went, num['steps_30'])] if num['steps_30'] != min(went, table.DEADLINE) else []
    out += ['%s passages in the note, %s before the removal began' % (r['crossed_30'], r['crossed_start'])] if num['crossed_30'] < float(r['crossed_start'] or 0) else []
    out += ['%s is %s, by the note %d' % (k, r[k], v) for k, v in ((k, beside.good(num['rings_30'], num['peak_30'], num['grips_30'], num['crossed_30'], most)) for k, most in zip(both('good_30'), table.LIMITS)) if r[k] != str(v)]
    if num['steps_30'] > table.DEADLINE or r['error'] and num['steps_30'] != table.DEADLINE:
        out.append('a note of step %d' % num['steps_30'])
    if r['error']:                                                          # what the run had counted when it crashed holds what the note has counted
        return out + ['the note has %s %s, the run %r' % (r[k + '_30'], k, r[k]) for k in ('grips', 'crossed') if not float(r[k] or -1) >= num[k + '_30']]
    x = json.loads(r['raw'])
    end = dict(steps_30=float(x['off_steps']), rings_30=float(x['rings_left']), peak_30=float(x['off_n']), grips_30=float(r['grips'] or 0), crossed_30=float(r['crossed']))
    if end['steps_30'] != went or end['steps_30'] <= table.DEADLINE and num != end or end['steps_30'] > table.DEADLINE and num['steps_30'] != table.DEADLINE or any(num[k] > end[k] for k in ('steps_30', 'peak_30', 'grips_30', 'crossed_30')):
        out.append('the note %s does not belong to the end %s' % (num, end))
    return out


def force_read(r):
    """What is wrong with what a policy read at the place of the cloth's force."""
    if r['letter'] not in 'PM':
        return ['a method that is no network has looked'] if any(r[k] for k in ('force_looks', 'force_read', 'force_there', 'force_other')) else []
    if r['start'] or r['error'] and not r['force_looks']:
        return ['a network has looked for somebody who was left out'] if r['force_looks'] else []
    looks, went = int(r['force_looks'] or 0), int(r['steps_done'] or 0)
    read, there = float(r['force_read'] or 'nan'), float(r['force_there'] or 'nan')
    bad = not 1 <= looks <= went + bool(r['error']) or int(r['force_other']) or not (math.isfinite(read) and math.isfinite(there)) or there < 0 or read < 0 or r['letter'] == 'M' and read or r['letter'] == 'P' and read > there + 1e-5
    return ['it read %s N at most, there were %s N, %s looks, %s of them wrong' % (r['force_read'], r['force_there'], r['force_looks'], r['force_other'])] if bad else []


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


OF_A_RUN = (*beside.NOTE, 'steps_done', 'force_looks', 'force_read', 'force_there', 'force_other', 'grips_how', 'never_held')      # only a method that has begun can have these
EMPTY = (*OF_A_RUN, 'steps', 'peak_n', 'cloth_n', 'robot_n', 'up', 'crossed', 'crossed_start')      # of somebody who was left out: no method has run


def hold(r):
    """What the columns about the hand's grips say against each other (sleeve off)."""
    n, how = int(r['grips'] or 0), [x for x in r['grips_how'].split('; ') if x]
    out = ['%d grips, %d records of a grip' % (n, len(how))] if len(how) != n else []
    return out + (['the hand %s, but never_held is %r' % ('never held the sleeve' if not n else 'held the sleeve', r['never_held'])] if not r['error'] and not r['start'] and bool(r['never_held']) != (n == 0) else [])


def begun(r):
    """Every run that reached its start has the checksums of it and its settings; only an error may come before."""
    have = [bool(r['start_sum']), bool(r['model_sum']), int(r['checked'] or 0) > 0]
    early = [k for k in OF_A_RUN if r[k]] + ['grips'] * bool(int(r['grips'] or 0))
    return [] if all(have) or not any(have) and r['error'] and not early else ['start checksum, model checksum, settings read: %s, and of the run itself: %s' % (have, early)]


def whole_number(v):
    return str(v).isdecimal()


def passages(r, x):
    """What is wrong with the counts of the sleeve's passages through the arm (sleeve off): before the last placing, until the method began, and in all."""
    out = [] if whole_number(r['crossed_before']) else ['%r passages in earlier placings' % r['crossed_before']]
    if r['start'] or not r['start_sum']:
        return out                                                         # nobody has begun; ``EMPTY`` asks for the rest
    if not (whole_number(r['crossed']) and whole_number(r['crossed_start']) and int(r['crossed_start']) <= int(r['crossed'])):
        out.append('%r passages, %r of them before the method began' % (r['crossed'], r['crossed_start']))
    return out + ['%s is %s, measured %s' % (k, r[k], x.get(k)) for k in ('crossed', 'crossed_start') if (k in x or not r['error']) and str(x.get(k)) != r[k]]


def rooms(r, x):
    """Were both postures measured: two distances where the arm is held, three where it is?"""
    def numbers(text, n):
        v = [float(z) for z in str(text or '').split()]
        return len(v) == n and all(map(math.isfinite, v))
    return ['the room is %r mm where the arm is held, %r where it is' % (r['room_mm'], x.get('start_mm'))] if r['start_sum'] and not (numbers(r['room_mm'], 2) and (not x or numbers(x.get('start_mm'), 3))) else []


BIB = ('cloth_n', 'neck_n', 'robot_person_n', 'robot_chair_n', 'robots_n', 'grip_n', 'cloth_rest_n', 'magnet_n')      # the forces that a run of the bib measures, N


def of_the_bib(r, x):
    """What no run of the bib can have measured: a force that is no number or below 0, a part of the chest or the face that is none, a magnet that neither never caught (0) nor gave way (1) nor holds (2). A run that reached its end has all of them,
    one that stopped with an error those until then."""
    have = [k for k in BIB if k in x or not r['error']]
    out = ['%s is %s N' % (k, x.get(k)) for k in have if not (a_number(x.get(k)) and x[k] >= 0)]
    out += ['%s is %s' % (k, x.get(k)) for k in ('cover_min', 'cover_end', 'face_max') if (k in x or not r['error']) and not (a_number(x.get(k)) and 0 <= x[k] <= 1)]
    return out + (['the magnet is %s' % x.get('magnet')] if ('magnet' in x or not r['error']) and x.get('magnet') not in (0, 1, 2) else [])


def a_number(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def reasons(r, x):
    """Why this start is not the plan's (sleeve off), from the raw measurements: by where the arm is, then by where it is held. As the runner has it (check.py, Guard)."""
    from tools.sleeve_off import room
    held = ['no room to the ' + k for k, v in zip(('chair', 'trunk'), r['room_mm'].split()) if not float(v) >= 1000 * table.ROOM[k]]
    return list(dict.fromkeys([*room.faults(x), *held]))


def odd(part, r):
    """What in this row contradicts the plan or the row's own raw measurements; empty if nothing does."""
    from tools.compare import sizes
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
    out += begun(r) + (of_the_bib(r, x) if task == 'bib' else [])
    if task == 'sleeve off':
        out += passages(r, x) + rooms(r, x)
        if out:
            return out                                                     # the rest reckons with these numbers
        out += second_30(r) + force_read(r) + hold(r)
    if r['start']:
        rules = reasons(r, x) if task == 'sleeve off' and x and r['room_mm'] else None
        if not rules or int(r['good']) or int(r['good15']) or r['error'] or ', '.join(rules) != r['start']:
            out.append('left out for %r, by the plan %s' % (r['start'], rules))
        return out + ['left out, but %s is %s' % (k, r[k]) for k in EMPTY if r[k]] + ['left out, and the hand took the sleeve %s times' % r['grips']] * bool(int(r['grips'] or 0))
    if task == 'sleeve off' and r['start_sum'] and x and not r['error'] and reasons(r, x):
        out.append('not left out, but the start has: ' + ', '.join(reasons(r, x)))
    if sleeve and not r['error'] and not r['room_mm']:
        out.append('nobody has measured the room')
    peak, cloth, robot = (num(r[k]) for k in ('peak_n', 'cloth_n', 'robot_n'))
    if any(v is not None and not (math.isfinite(v) and v >= 0) for v in (peak, cloth, robot)):
        return [*out, 'forces %s, %s, %s N' % (peak, cloth, robot)]
    if None in (peak, cloth, robot):
        return out + ([] if r['error'] else ['no force'])
    if (not max(cloth, robot) - 1e-6 <= peak <= cloth + robot + 1e-6) if sleeve else peak != cloth:      # in the sleeve tasks both together; in the others the cloth alone, the robot may press more
        out.append('forces %s N in all, cloth %s N, robot %s N' % (peak, cloth, robot))
    for k, raw in (('peak_n', 'off_n'), ('cloth_n', 'off_cloth_n'), ('robot_n', 'off_robot_n')) if task == 'sleeve off' else (('cloth_n', 'cloth_n'), ('robot_n', 'robot_person_n')) if not sleeve else ():
        if raw in x and num(r[k]) != float(x[raw]) or raw not in x and not r['error']:
            out.append('%s is %s N, measured %s N' % (k, r[k], x.get(raw)))
    return out


def against_itself(part, r):
    """``odd``, and a verdict that does not come out again from the raw measurements. For one row as it stands in the file; under the part's switches."""
    wrong = odd(part, r)
    if wrong:
        return wrong                                                       # a measurement can be missing, and the verdict needs them all
    done, peak = finished(r) if not r['start'] else (False, 0)
    again = tuple(int(done and peak <= most) for most in table.LIMITS)
    return ['the verdict does not come out again: %s' % (again,)] if again != (int(r['good']), int(r['good15'])) else []


def reach(r, items):
    """What is wrong with how far the hand was from the cloth that it took (sleeve off). The settings record is of the last grip: it has to name the limit of the run's own version at that end. No grip may be farther away than that version could
    have let pass: the last one by its record (0.1 mm), the others by the row's whole mm. The first commit of the final runs let S take the shoulder end from 131 mm, the hand's own geometry gives 120 (table.REACH): those grips are looked at once more,
    and one that is 120 as it is written down can be a little more: somebody has to look at it."""
    said = [i for i in items if i[0].startswith(('grip: points that', 'grip: how far'))]
    if not said:
        return []                                                          # no grip: check.listed sees whether one is missing
    end, (_, limit, far, _), grips = said[0][0].split()[-1], said[1], [re.fullmatch(r'(top|cuff), .*, (\d+) mm', x) for x in r['grips_how'].split('; ')]
    most = {e: 1000 * check.reach_most(r['letter'], e, r['commit']) for e in ('top', 'cuff')}
    if limit != check.reach_said(r, end) or not 1000 * far <= round(most[end], 1) + 1e-6:
        return ['its record allows the hand %r at the %s, or the hand was beyond it' % (limit, end)]
    if not all(grips) or grips[-1][1] != end or abs(int(grips[-1][2]) - 1000 * far) > 0.56:
        return ['a grip that cannot be read, or the settings record is not of the last one']
    if any(int(x[2]) > round(most[x[1]]) for x in grips):
        return ['a grip from farther away than its version lets pass']
    whole, top = [int(x[2]) for x in grips[:-1] if x[1] == 'top'] + [1000 * far] * (end == 'top'), 1000 * check.reach_most(r['letter'], 'top')
    again = [round(x - top, 1) for x in whole] if most['top'] > top + 1e-6 else []
    return ['the shoulder end was taken from too far away'] * (max(again, default=-1) > 0) + ['a grip at the shoulder end from 120 mm, rounded: somebody has to look at it'] * (0 in again)


def load(stage, folder, commit):
    """{part: its rows}, or a refusal. ``commit``: the one that Codex and Naveen have approved; in the final runs also people of the one that they began with (run.versions, join.allotted)."""
    rows = {}
    for part in table.PARTS:
        made = run.versions(stage, part, commit)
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
            run.need((n['commit'], n['table']) in made, part + ' was made with another commit or table.py')
            theirs = run.share_of(run.people_for(stage, None), n.get('share'))
            run.need(n['people'] == '%d-%d' % (theirs[0], theirs[-1]), '%s: share %s is not %s' % (path, n.get('share'), n['people']))
            run.need(n['mujoco'] == table.MUJOCO and list(n['methods']) == list(letters) and n['files'] == nets, part + ' was made with another MuJoCo, other methods or other networks')
        R, jobs = fixed.rows_of(path), run.planned(part, letters, run.people_for(stage, None))
        keys = [run.key_of(r) for r in R]
        run.need(len(keys) == len(set(keys)), part + ': rows twice')
        run.need(set(keys) == set(jobs), '%s: %d rows missing, %d not planned' % (part, len(set(jobs) - set(keys)), len(set(keys) - set(jobs))))
        run.need({r['commit'] for r in R} <= {c for c, _ in made}, part + ': rows of another commit')
        of = {}
        for n in notes:
            for p in n['counts'] if stage == 'final' else run.share_of(run.people_for(stage, None), n.get('share')):      # join.py has written down who counts from there
                of.setdefault(str(p), set()).add((n['machine'], n['commit'], n.get('share')))
        run.need(all(len(of.get(r['person'], ())) == 1 and next(iter(of[r['person']]))[:2] == (r['machine'], r['commit']) for r in R), part + ': a row of another machine or commit than its note says, or a person on two')
        records = run.records(path, R)                                      # every run has read the whole list of settings (check.listed), and every value was the plan's
        run.need(not run.other_starts(R), part + ': methods that did not begin from the same state, or were not all left out')
        with switched(part):
            for r, record in zip(R, records):
                job, on = jobs[run.key_of(r)], part.startswith('sleeve on')
                asked = (table.split(part)[0], letters[r['method']], *(job[:2] if on else job[1:3] if part.startswith('sleeve') else ('', job[2] or r['cond'])))
                run.need(r['part'] == part and (r['task'], r['letter'], r['robot'], r['cond']) == asked, '%s: the row %s says it is %s' % (part, run.key_of(r), (r['task'], r['letter'], r['robot'], r['cond'])))
                wrong = against_itself(part, r) + (reach(r, json.loads(record)['items']) if part.startswith('sleeve off') else [])
                run.need(not wrong, '%s: the row %s does not agree with itself: %s' % (part, run.key_of(r), '; '.join(wrong)))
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
    P, kept, out, made = plan_of(), {}, [], collections.Counter(r['commit'] for R in rows.values() for r in R)
    for part, R in rows.items():
        kept[part] = analysis.started(R)[0]
        run.need(kept[part], part + ': nobody could take part, so nothing can be said')
    out += ['# The first paper: %s' % ('the final test' if stage == 'final' else 'the rehearsal. It shows that the analysis works; it decides nothing'), '',
            '%d runs, people %d to %d, %s. In brackets: runs, and the 95 %% interval over people.' % (sum(map(len, rows.values())), *table.BLOCKS[stage], 'commit `%s`' % commit if set(made) == {commit} else 'commits ' + ' and '.join('`%s` (%d runs)' % x for x in made.items())), '', '## Good runs, 10 N, then 15 N', '',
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
            if not any(r['person'] in people for r in R):
                out.append('  - only %s: all of these people were left out' % m)
                continue
            G = analysis.join(analysis.persons([r for r in R if r['person'] in people], 'good'), S['together'])
            out += ['  - only %s, 10 N, against our script: %s' % (m, '; '.join('%s %s' % (NAMES[k], points(G, next(x for x in (*S['together'], *S['methods']) if x.startswith(NAMES[k] + ', ') or x == table.METHODS[table.split(part)][k][0]), S['against'])) for k in table.METHODS[table.split(part)] if k != 'S'))]
    return '\n'.join(out + asked(kept, stage == 'final')) + '\n\nThe intervals of the differences are those of the plan (normal, over people); near 100 points they can reach beyond 100.\n'


# Section 5 of the plan: which word is the expected one, and what the paper then says, what it says the other way round, and what it says otherwise.
SAYS = {
    'N1': ('better', 'For the bib on US sizes the simpler path is better.', 'The script is better. The original ordering reversed.', 'We say it is open.'),
    'N2': ('worse', 'The script\'s lead holds at equal time.', 'The ranking depends on the time allowed.', 'The first test\'s verdict holds for unequal times only.'),
    'N3': ('better', 'These frozen networks scored lower when this reading was zeroed.', 'These frozen networks scored higher without it.', 'We give the interval.'),
    'N4': ('better', 'The script beats a simple controller that can do the task.', 'A simple controller that gives way is better.', 'We say so and drop the claim that our script wins.'),
}


def sentence(name, word, full=None, has=None):
    """What the plan lets the paper say. ``full``: N2, PPO minus script at each method's own end, points; ``has``: N4, how often the controller that gives way is good, %. Without that number their sentences cannot be said."""
    want, yes, other_way, else_ = SAYS[name]
    if name == 'N2' and full is None or name == 'N4' and has is None:
        raise ValueError('%s needs the number that its sentence depends on' % name)
    if word == want:
        return yes if name != 'N4' or has >= table.CREDIBLE else 'The baseline is still weak: no claim that the script beats a controller that can do the task.'
    if word == dict(better='worse', worse='better')[want]:
        return other_way if name != 'N2' or full < 0 else 'PPO is ahead at step 300 and the script is not ahead at the end: the sentence about the time allowed may not be used.'
    return else_


def line(x):
    return '%+.1f [%+.1f, %+.1f]' % (x['points'], x['low'], x['high'])


def middle(values):
    """The median, or a word if nothing was measured."""
    return '%.2f' % statistics.median(values) if values else 'not measured'


def asked(kept, tells=True):
    """The four questions with their words, and what the plan puts beside them. ``tells``: with the words and sentences; a rehearsal works them out and keeps them to itself."""
    Q = questions(kept)
    other = {'usual': 'real', 'real': 'usual'}
    out = ['', '## The four questions', '', 'Points at 10 N decide; p by Holm for four. "At step 300": after the first 30 s of the removal.', '', '| | Part | Difference | scored | points at 10 N | people better / worse | p | p after Holm | points at 15 N | |', '|---' * 10 + '|']
    for name, part, a, b, at in table.QUESTIONS:
        x, y, p, word = Q[name]
        out.append('| %s | %s | %s minus %s | %s | %s | %d / %d | %.2g | %.2g | %s | **%s** |' % (name, part, NAMES[a], NAMES[b], 'at step 300' if at == 'good_30' else 'at its own end', line(x), x['better'], x['worse'], x['p'], p, line(y), word if tells else 'not shown'))
    out += ['', '### What the paper then says (section 5 of the plan)', ''] + ([] if tells else ['The words and the sentences were worked out and are not shown: a rehearsal decides nothing.'])
    for name, part, a, b, at in table.QUESTIONS:
        word, full, has = Q[name][3], None, None
        if at == 'good_30':
            full = differences(kept[part], part, a, b, 'good')
        if b == 'Y':
            some = [int(r['good']) for r in kept[part] if r['letter'] == 'Y']
            has = 100 * sum(some) / len(some)
        said = sentence(name, word, full and full[0]['points'], has)
        if not tells:
            continue
        out.append('- %s, **%s**, %s at 10 N, %s at 15 N: %s%s%s%s' % (name, word, line(Q[name][0]), line(Q[name][1]), said,
                                            ' At each method\'s own end: %s at 10 N, %s at 15 N.' % (line(full[0]), line(full[1])) if full else '',
                                            '' if has is None else ' The controller that gives way is good in %.2f %% at 10 N, %d of %d (the plan asks for at least %d %%).' % (has, sum(some), len(some), table.CREDIBLE),
                                            ' Which limit the failed runs broke, head and neck among them, stands under "The bib" below.' if name == 'N1' else ''))
    out += ['', '### The same on the other body, no verdict', '']
    for name, part, a, b, at in table.QUESTIONS:
        task, body = table.split(part)
        there = '%s, %s' % (task, other[body])
        x, y = differences(kept[there], there, a, b, at)
        out.append('- %s, %s, %s minus %s: 10 N %s, 15 N %s' % (name, there, NAMES[a], NAMES[b], line(x), line(y)))
    off = [p for p in table.PARTS if p.startswith('sleeve off')]
    out += ['', '### Sleeve off after 30 s and at the end, no verdict', '', '| Body, method | after 30 s: 10 N | 15 N | at its own end: 10 N | 15 N |', '|---' * 5 + '|']
    for part in off:
        for k, some in table.METHODS[table.split(part)].items():
            for m in (*some, None) if len(some) > 1 else some:
                R = [r for r in kept[part] if r['letter'] == k and m in (None, r['method'])]
                out.append('| %s, %s | %s |' % (part, name_of(part, k) if m is None else m.replace('|', ', '), ' | '.join(cell(R, lambda r, c=c: r[c]) for c in (*both('good_30'), *both('good')))))
    out += ['', '### Every training by itself, 10 N and 15 N, no verdict', '']
    for part in off:
        T = table.METHODS[table.split(part)]
        at = {c: analysis.persons(kept[part], c) for c in (*both('good_30'), *both('good'))}
        two = lambda c, p, m: '%s, %s' % tuple(line(analysis.pair(at[x], p, m)) for x in both(c))      # noqa: E731
        for p, m in zip(T['P'], T['M']):
            out.append('- %s, %s: minus our script after 30 s %s; minus itself without the force %s' % (part, p.replace('|', ', '), two('good_30', p, T['S'][0]), two('good', p, m)))
    out += ['', '### Every robot by itself, 10 N and 15 N, no verdict', '']
    for name, part, a, b, at in table.QUESTIONS:
        for there in off if part.startswith('sleeve off') else ():
            robots = sorted({r['robot'] for r in kept[there]})
            out.append('- %s, %s, %s minus %s: %s' % (name, there, NAMES[a], NAMES[b], '; '.join('%s (%d people) %s' % (o, len({r['person'] for r in kept[there] if r['robot'] == o}), '%s, %s' % tuple(map(line, differences(kept[there], there, a, b, at, lambda r, o=o: r['robot'] == o)))) for o in robots)))
    for most in table.LIMITS:
        out += ['', '### Why runs were no success at %.0f N' % most, '', '| Part, method | %s |' % ' | '.join(WHY), '|---' * (1 + len(WHY)) + '|']
        for part, at in [(p, c) for p in table.PARTS for c in (('good_30', 'good') if p in off else ('good',))]:
            for k in table.METHODS[table.split(part)]:
                found = [why(r, at, most) for r in kept[part] if r['letter'] == k]
                out.append('| %s%s, %s | %s |' % (part, ', after 30 s' if at == 'good_30' else '', NAMES[k], ' | '.join(str(found.count(w)) for w in WHY)))
    out += ['', '### The bib: which limit a failed run broke, and the force on head and neck together (with the tabs)', '']
    for part in (p for p in table.PARTS if p.startswith('bib')):
        for k in table.METHODS[table.split(part)]:
            R = [r for r in kept[part] if r['letter'] == k]
            X = [json.loads(r['raw']) for r in R if not r['error']]
            v = lambda x, c: float(x[c])                                    # noqa: E731
            broke = (('head and neck over 2 N', lambda x: v(x, 'neck_n') > 2), ('cloth over the limit', lambda x: v(x, 'cloth_n') > most), ('chest covered less than 90 %', lambda x: v(x, 'cover_min') < 0.9), ('face', lambda x: v(x, 'face_max') > 0.02),
                     ('a robot on the person, the chair or the other robot', lambda x: max(v(x, 'robot_person_n'), v(x, 'robots_n')) > 1 or v(x, 'robot_chair_n') > 5))
            for most, at in zip(table.LIMITS, both('good')):
                bad = [json.loads(r['raw']) for r in R if not r['error'] and not int(r[at])]
                out.append('- %s, %s, %.0f N: %d failed of %d; %s; ended with an error %d' % (part, NAMES[k], most, len(R) - sum(int(r[at]) for r in R), len(R), ', '.join('%s %d' % (w, sum(map(f, bad))) for w, f in broke), sum(bool(r['error']) for r in R)))
            neck = [v(x, 'neck_n') for x in X]
            part_of = [float(json.loads(r['raw']).get('neck_n', 'nan')) for r in R if r['error']]      # the largest until the error
            part_of = [n for n in part_of if math.isfinite(n)]
            out.append('- %s, %s, head and neck: median %s N, most %s N, of the %d runs that reached their end. %sMagnet shut at the end: %d of %d (it does not count for "good")' % (part, NAMES[k], middle(neck), '%.2f' % max(neck) if neck else 'not measured', len(neck),
                       'Measured until an error, not in the median: %d runs, most %.2f N. ' % (len(part_of), max(part_of)) if part_of else '', sum(v(x, 'magnet') == 2 for x in X), len(X)))
    return out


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
        text = report(a.stage, rows, a.commit)
    except (run.Refused, fixed.NotThePlan, KeyError, ValueError) as x:
        print('REFUSED: %r' % x)
        return 3
    with open(a.out, 'w') as f:
        f.write(text)
    print('%d runs, written to %s' % (sum(map(len, rows.values())), a.out))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
